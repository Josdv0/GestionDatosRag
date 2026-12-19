import json
from datetime import date
from io import BytesIO
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .forms import PersonForm
from .models import ActivityLog, Person
from .services import NaturalQueryError, NaturalQueryService


class PersonCrudTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='test-user',
            password='test-password',
        )
        self.client.force_login(self.user)

    def person_data(self):
        return {
            'document_type': 'CC',
            'document_number': '123456789',
            'first_name': 'Ana',
            'second_name': 'María',
            'last_names': 'Torres',
            'birth_date': '2000-01-15',
            'gender': 'FEMALE',
            'email': 'ANA@example.com',
            'mobile': '3001234567',
        }

    def test_home_page_is_root(self):
        response = self.client.get(reverse('persons:home'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Gestiona la información personal')
        self.assertContains(response, 'Acciones rápidas')

    def test_create_form_requests_image_fields(self):
        response = self.client.get(reverse('persons:person-create'))
        expected_fields = [
            'document_type',
            'document_number',
            'first_name',
            'second_name',
            'last_names',
            'birth_date',
            'gender',
            'email',
            'mobile',
            'photo',
        ]

        self.assertEqual(list(response.context['form'].fields), expected_fields)
        self.assertContains(response, 'Tipo de documento')
        self.assertContains(response, 'Nro. documento')
        self.assertContains(response, 'Primer nombre')
        self.assertContains(response, 'Segundo nombre')
        self.assertContains(response, 'Apellidos')
        self.assertContains(response, 'Fecha de nacimiento')
        self.assertContains(response, 'Género')
        self.assertContains(response, 'Correo electrónico')
        self.assertContains(response, 'Celular')
        self.assertContains(response, 'Foto')

    def test_login_is_required(self):
        self.client.logout()

        response = self.client.get(reverse('persons:home'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('account_login'), response.url)

    @override_settings(SERVICE_MODE='create')
    def test_create_service_only_allows_create_route(self):
        create_response = self.client.get(reverse('persons:person-create'))
        consult_response = self.client.get(
            reverse('persons:person-consult')
        )

        self.assertEqual(create_response.status_code, 200)
        self.assertEqual(consult_response.status_code, 403)

    @override_settings(
        MICROSOFT_CLIENT_ID='test-client-id',
        MICROSOFT_CLIENT_SECRET='test-client-secret',
    )
    def test_microsoft_login_page_is_rendered(self):
        self.client.logout()

        response = self.client.get(reverse('account_login'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Continuar con Microsoft')

    def test_microsoft_login_warns_when_not_configured(self):
        self.client.logout()

        response = self.client.get(reverse('account_login'))

        self.assertContains(response, 'Configuración pendiente')
        self.assertContains(response, 'configurar-entra.cmd')

    def test_login_uses_shared_design_system(self):
        self.client.logout()

        response = self.client.get(reverse('account_login'))

        self.assertContains(response, 'design-system.css')
        self.assertContains(response, 'favicon.svg')

    def test_local_development_login(self):
        self.client.logout()
        user = User.objects.create_user(
            username='local-admin',
            password='local-password',
        )

        response = self.client.post(
            reverse('account_login'),
            {
                'login': user.username,
                'password': 'local-password',
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            '_auth_user_id' in self.client.session
        )

    def test_form_validates_required_rules(self):
        data = self.person_data()
        data.update(
            {
                'document_number': '12345678901',
                'first_name': 'Ana2',
                'second_name': 'María2',
                'last_names': 'Torres2',
                'mobile': '300ABC',
                'email': 'correo-invalido',
            }
        )

        form = PersonForm(data=data)

        self.assertFalse(form.is_valid())
        for field in (
            'document_number',
            'first_name',
            'second_name',
            'last_names',
            'mobile',
            'email',
        ):
            self.assertIn(field, form.errors)

    def test_document_and_gender_choices_are_exact(self):
        form = PersonForm()

        document_choices = dict(form.fields['document_type'].choices)
        document_choices.pop('', None)
        self.assertEqual(
            document_choices,
            {
                'CC': 'Cédula',
                'TI': 'Tarjeta de identidad',
            },
        )
        gender_choices = dict(form.fields['gender'].choices)
        gender_choices.pop('', None)
        self.assertEqual(
            gender_choices,
            {
                'FEMALE': 'Femenino',
                'MALE': 'Masculino',
                'NO_BINARY': 'No binario',
                'PREFER_NOT': 'Prefiero no reportar',
            },
        )

    def test_birth_date_accepts_dd_mm_yyyy(self):
        data = self.person_data()
        data['birth_date'] = '15-01-2000'

        form = PersonForm(data=data)

        self.assertTrue(form.is_valid(), form.errors)

    def test_photo_must_not_exceed_two_megabytes(self):
        image = Image.effect_noise((2500, 2500), 100)
        image_bytes = BytesIO()
        image.save(image_bytes, format='PNG')
        photo = SimpleUploadedFile(
            'large-photo.png',
            image_bytes.getvalue(),
            content_type='image/png',
        )
        data = self.person_data()

        form = PersonForm(data=data, files={'photo': photo})

        self.assertFalse(form.is_valid())
        self.assertIn('photo', form.errors)

    def test_create_person_and_log(self):
        response = self.client.post(
            reverse('persons:person-create'),
            self.person_data(),
        )

        self.assertEqual(response.status_code, 302)
        person = Person.objects.get(document_number='123456789')
        self.assertEqual(person.email, 'ana@example.com')
        self.assertTrue(
            ActivityLog.objects.filter(
                action=ActivityLog.Action.CREATE,
                details__contains=person.full_name,
            ).exists()
        )

    def test_document_must_be_unique(self):
        Person.objects.create(**self.person_data())

        response = self.client.post(
            reverse('persons:person-create'),
            self.person_data(),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Ya existe')
        self.assertEqual(Person.objects.count(), 1)

    def test_update_person(self):
        person = Person.objects.create(**self.person_data())
        data = self.person_data()
        data['last_names'] = 'Gómez'

        response = self.client.post(
            reverse('persons:person-update', args=[person.pk]),
            data,
        )

        self.assertEqual(response.status_code, 302)
        person.refresh_from_db()
        self.assertEqual(person.last_names, 'Gómez')

    def test_delete_person_and_log(self):
        person = Person.objects.create(**self.person_data())

        response = self.client.post(
            reverse('persons:person-delete', args=[person.pk]),
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(Person.objects.filter(pk=person.pk).exists())
        self.assertTrue(
            ActivityLog.objects.filter(action=ActivityLog.Action.DELETE).exists()
        )

    def test_consult_searches_all_person_fields(self):
        Person.objects.create(**self.person_data())

        response = self.client.get(
            reverse('persons:person-consult'),
            {'q': 'ana'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Ana')

    def test_activity_log_filters_by_document_and_date(self):
        ActivityLog.objects.create(
            action=ActivityLog.Action.CREATE,
            details='Registro de prueba',
            document_type='CC',
            document_number='123456789',
        )
        ActivityLog.objects.create(
            action=ActivityLog.Action.CREATE,
            details='Otro registro',
            document_type='TI',
            document_number='987654321',
        )

        response = self.client.get(
            reverse('persons:activity-log'),
            {
                'document_type': 'CC',
                'document_number': '123',
                'transaction_date': date.today().isoformat(),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Registro de prueba')
        self.assertNotContains(response, 'Otro registro')


class NaturalQueryServiceTests(TestCase):
    def test_create_command(self):
        command = (
            'crear tipo documento: CC; nro documento: 987; '
            'primer nombre: Ana; segundo nombre: María; apellidos: Torres; '
            'fecha nacimiento: 2000-01-15; género: Femenino; '
            'correo: ana@example.com; celular: 3001234567'
        )

        result = NaturalQueryService().execute(command)

        self.assertIn('Se creó', result)
        self.assertTrue(Person.objects.filter(document_number='987').exists())

    def test_invalid_command_raises_error(self):
        with self.assertRaises(NaturalQueryError):
            NaturalQueryService().execute('otra cosa')


class N8nIntegrationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='n8n-test-user',
            password='test-password',
        )
        self.client.force_login(self.user)

    @override_settings(N8N_EDITOR_URL='https://n8n.io/')
    def test_n8n_editor_link_is_rendered(self):
        response = self.client.get(reverse('persons:natural-query'))

        self.assertContains(response, 'Abrir n8n')
        self.assertContains(response, 'https://n8n.io')
        self.assertContains(response, 'target="_blank"')

    @override_settings(N8N_WEBHOOK_URL='')
    def test_n8n_is_required_for_query(self):
        response = self.client.post(
            reverse('persons:natural-query'),
            {'command': '¿Cuántas personas hay?'},
        )

        self.assertContains(
            response,
            'La integración n8n no está configurada.',
        )
        self.assertTrue(
            ActivityLog.objects.filter(
                action=ActivityLog.Action.NATURAL_QUERY,
                details__contains='Consulta RAG fallida',
            ).exists()
        )

    @override_settings(N8N_WEBHOOK_URL='http://n8n.test/webhook/rag')
    @patch('persons.services.urlopen')
    def test_n8n_response_is_extracted(self, mocked_urlopen):
        mocked_urlopen.return_value.__enter__.return_value.read.return_value = (
            json.dumps({'output': {'answer': 'Pedro Pérez'}}).encode()
        )

        response = self.client.post(
            reverse('persons:natural-query'),
            {'command': '¿Quién es el empleado más joven?'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Pedro Pérez')
        log = ActivityLog.objects.get(
            action=ActivityLog.Action.NATURAL_QUERY
        )
        self.assertEqual(
            log.question,
            '¿Quién es el empleado más joven?',
        )
        self.assertEqual(log.response, 'Pedro Pérez')

    @override_settings(
        N8N_WEBHOOK_URL='http://n8n.test/webhook/rag',
        N8N_WEBHOOK_SECRET='webhook-secret',
    )
    @patch('persons.services.urlopen')
    def test_n8n_secret_header_is_sent(self, mocked_urlopen):
        mocked_urlopen.return_value.__enter__.return_value.read.return_value = (
            b'Pedro Perez'
        )

        self.client.post(
            reverse('persons:natural-query'),
            {'command': '¿Quién es el empleado más joven?'},
        )

        request = mocked_urlopen.call_args.args[0]
        self.assertEqual(request.get_header('X-n8n-secret'), 'webhook-secret')

    @override_settings(N8N_WEBHOOK_URL='http://n8n.test/webhook/rag')
    @patch('persons.services.urlopen')
    def test_n8n_plain_text_response_is_accepted(self, mocked_urlopen):
        mocked_urlopen.return_value.__enter__.return_value.read.return_value = (
            b'Pedro Perez'
        )

        response = self.client.post(
            reverse('persons:natural-query'),
            {'command': '¿Quién es el empleado más joven?'},
        )

        self.assertContains(response, 'Pedro Perez')

    @override_settings(
        N8N_API_TOKEN='test-token',
    )
    def test_n8n_api_requires_valid_token(self):
        url = reverse('persons:n8n-persons-api')

        unauthorized = self.client.get(url)
        authorized = self.client.get(
            url,
            HTTP_X_N8N_TOKEN='test-token',
        )

        self.assertEqual(unauthorized.status_code, 401)
        self.assertEqual(authorized.status_code, 200)

    @override_settings(N8N_API_TOKEN='test-token')
    def test_n8n_api_returns_structured_person_data(self):
        Person.objects.create(
            document_type='CC',
            document_number='123',
            first_name='Ana',
            second_name='María',
            last_names='Torres',
            birth_date='2000-01-15',
            gender='FEMALE',
            email='ana@example.com',
            mobile='3001234567',
        )

        response = self.client.get(
            reverse('persons:n8n-persons-api'),
            {'q': 'ana', 'limit': '10'},
            HTTP_X_N8N_TOKEN='test-token',
        )
        data = response.json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['count'], 1)
        self.assertEqual(data['persons'][0]['full_name'], 'Ana María Torres')
        self.assertEqual(data['persons'][0]['gender_label'], 'Femenino')
