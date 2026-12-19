import json
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings
from django.db import transaction

from .forms import PersonForm
from .models import ActivityLog, Person


class NaturalQueryError(ValueError):
    pass


class N8nIntegrationError(RuntimeError):
    pass


class N8nRagService:
    RESPONSE_KEYS = (
        'answer',
        'response',
        'output',
        'text',
        'result',
        'message',
        'content',
        'body',
        'data',
        'json',
    )

    def __init__(
        self,
        webhook_url=None,
        secret=None,
        timeout=None,
    ):
        self.webhook_url = webhook_url or settings.N8N_WEBHOOK_URL
        self.secret = secret or settings.N8N_WEBHOOK_SECRET
        self.timeout = timeout or settings.N8N_TIMEOUT

    def execute(self, question):
        question = question.strip()
        if not question:
            raise N8nIntegrationError('Escribe una pregunta.')
        if not self.webhook_url:
            raise N8nIntegrationError(
                'La integración n8n no está configurada.'
            )

        payload = {
            'question': question,
            'source': 'django-crud',
        }
        headers = {
            'Accept': 'application/json',
            'Content-Type': 'application/json',
            'User-Agent': 'Django-CRUD/1.0',
            'X-Django-Source': 'crud-personal-data',
        }
        if self.secret:
            headers['X-N8N-Secret'] = self.secret

        request = Request(
            self.webhook_url,
            data=json.dumps(payload, ensure_ascii=False).encode('utf-8'),
            headers=headers,
            method='POST',
        )

        try:
            with urlopen(request, timeout=self.timeout) as response:
                body = response.read().decode('utf-8')
        except HTTPError as error:
            raise N8nIntegrationError(
                f'n8n respondió con estado HTTP {error.code}.'
            ) from error
        except (URLError, TimeoutError, OSError) as error:
            raise N8nIntegrationError(
                'No se pudo conectar con n8n. Revisa que el webhook esté activo.'
            ) from error

        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            data = body.strip()

        answer = self._extract_answer(data)
        if not answer:
            raise N8nIntegrationError(
                'n8n no devolvió una respuesta válida.'
            )
        return answer

    def _extract_answer(self, data):
        if isinstance(data, str):
            return data.strip()
        if isinstance(data, list):
            answers = [
                answer
                for item in data
                if (answer := self._extract_answer(item))
            ]
            return '\n'.join(answers)
        if not isinstance(data, dict):
            return ''

        if 'json' in data and isinstance(data['json'], list):
            answer = self._extract_answer(data['json'])
            if answer:
                return answer

        for key in self.RESPONSE_KEYS:
            if key in data:
                answer = self._extract_answer(data[key])
                if answer:
                    return answer
        return ''


class NaturalQueryService:
    DOCUMENT_TYPE_CODES = {
        'cc': 'CC',
        'cedula de ciudadania': 'CC',
        'ce': 'CE',
        'cedula de extranjeria': 'CE',
        'ti': 'TI',
        'tarjeta de identidad': 'TI',
        'pasaporte': 'PASSPORT',
    }
    GENDER_CODES = {
        'femenino': 'FEMALE',
        'masculino': 'MALE',
        'otro': 'OTHER',
        'prefiero no decir': 'NOT_SPECIFIED',
    }
    FIELD_PATTERNS = {
        'document_type': r'tipo\s*(?:de)?\s*documento',
        'document_number': r'(?:nro\.?|numero|número)\s*(?:de)?\s*documento',
        'first_name': r'primer\s+nombre',
        'second_name': r'segundo\s+nombre',
        'last_names': r'apellidos',
        'birth_date': r'fecha\s*(?:de)?\s*nacimiento',
        'gender': r'genero|género',
        'email': r'correo|email',
        'mobile': r'celular|telefono|teléfono',
    }

    def execute(self, command):
        command = command.strip()
        if not command:
            raise NaturalQueryError('Escribe una consulta.')

        normalized = self._normalize(command)
        if normalized.startswith('crear '):
            return self._create(command)
        if re.match(r'^(buscar|consultar|mostrar|encuentra)\s+', normalized):
            return self._search(normalized)
        if re.match(r'^(borrar|eliminar)\s+', normalized):
            return self._delete(normalized)

        raise NaturalQueryError(
            'No entendí la instrucción. Prueba con crear, buscar o borrar.',
        )

    @transaction.atomic
    def _create(self, command):
        data = {
            field: self._extract_field(command, pattern)
            for field, pattern in self.FIELD_PATTERNS.items()
        }
        data['document_type'] = self._document_type_code(
            data['document_type']
        )
        data['gender'] = self._gender_code(data['gender'])
        form = PersonForm(data=data)
        if not form.is_valid():
            errors = ' '.join(
                error
                for field_errors in form.errors.values()
                for error in field_errors
            )
            raise NaturalQueryError(errors)

        person = form.save()
        ActivityLog.objects.create(
            action=ActivityLog.Action.CREATE,
            details=(
                f'Se creó a {person.full_name} '
                f'({person.document_number}) mediante lenguaje natural.'
            ),
        )
        return (
            f'Se creó a {person.full_name} '
            f'con documento {person.document_number}.'
        )

    def _search(self, normalized):
        term = re.sub(
            r'^(buscar|consultar|mostrar|encuentra)\s+',
            '',
            normalized,
        ).strip()
        if not term:
            raise NaturalQueryError('Indica qué dato quieres buscar.')

        normalized_term = self._normalize(term)
        matches = [
            person
            for person in Person.objects.all()
            if any(
                normalized_term in self._normalize(str(value))
                for value in (
                    person.full_name,
                    person.document_type,
                    person.document_number,
                    person.birth_date,
                    person.get_gender_display(),
                    person.email,
                    person.mobile,
                )
            )
        ]
        if not matches:
            return f'No encontré personas para “{term}”.'

        names = ', '.join(
            f'{person.full_name} ({person.document_number})'
            for person in matches[:10]
        )
        return f'Encontré {len(matches)} persona(s): {names}'

    @transaction.atomic
    def _delete(self, normalized):
        target = re.sub(r'^(borrar|eliminar)\s+', '', normalized).strip()
        person = Person.objects.filter(document_number__iexact=target).first()
        if person is None:
            person = Person.objects.filter(first_name__icontains=target).first()
        if person is None:
            raise NaturalQueryError('No encontré la persona indicada.')

        name = person.full_name
        person.delete()
        ActivityLog.objects.create(
            action=ActivityLog.Action.DELETE,
            details=f'Se borró a {name} mediante lenguaje natural.',
        )
        return f'Se borró a {name}.'

    def _extract_field(self, command, pattern):
        match = re.search(
            rf'(?:^|;|crear)\s*(?:{pattern})\s*(?:[:=]|es)?\s*([^;]+)',
            command,
            flags=re.IGNORECASE,
        )
        return match.group(1).strip() if match else ''

    def _document_type_code(self, value):
        normalized = self._normalize(value)
        return self.DOCUMENT_TYPE_CODES.get(normalized, value.strip().upper())

    def _gender_code(self, value):
        normalized = self._normalize(value)
        return self.GENDER_CODES.get(normalized, value.strip().upper())

    @staticmethod
    def _normalize(value):
        return (
            value.lower()
            .replace('á', 'a')
            .replace('é', 'e')
            .replace('í', 'i')
            .replace('ó', 'o')
            .replace('ú', 'u')
            .replace('ü', 'u')
            .strip()
        )
