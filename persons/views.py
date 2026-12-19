import hmac

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.conf import settings
from django.db import transaction
from django.http import JsonResponse
from django.urls import reverse_lazy
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_GET
from django.views.generic import (
    CreateView,
    DeleteView,
    ListView,
    TemplateView,
    UpdateView,
)

from .forms import PersonForm
from .models import ActivityLog, Person
from .services import (
    N8nIntegrationError,
    N8nRagService,
)


class PersonListView(LoginRequiredMixin, ListView):
    model = Person
    context_object_name = 'persons'
    paginate_by = 25
    template_name = 'persons/person_list.html'
    mode = 'consult'
    page_title = 'Consultar datos personales'

    def get_queryset(self):
        queryset = super().get_queryset()
        query = self.request.GET.get('q', '').strip()
        if query:
            normalized_query = self._normalize(query)
            queryset = [
                person
                for person in queryset
                if any(
                    normalized_query in self._normalize(str(value))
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
        return queryset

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

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                'mode': self.mode,
                'page_title': self.page_title,
                'query': self.request.GET.get('q', '').strip(),
            }
        )
        return context


class HomeView(LoginRequiredMixin, TemplateView):
    template_name = 'persons/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                'page_title': 'Página principal',
                'person_total': Person.objects.count(),
                'log_total': ActivityLog.objects.count(),
                'recent_persons': Person.objects.order_by('-created_at')[:5],
                'recent_logs': ActivityLog.objects.order_by('-created_at')[:5],
            }
        )
        return context


class PersonConsultView(PersonListView):
    mode = 'consult'
    page_title = 'Consultar datos personales'


class PersonModifyView(PersonListView):
    mode = 'modify'
    page_title = 'Modificar datos personales'


class PersonDeleteListView(PersonListView):
    mode = 'delete'
    page_title = 'Eliminar personas'


class PersonCreateView(LoginRequiredMixin, CreateView):
    model = Person
    form_class = PersonForm
    template_name = 'persons/person_form.html'
    success_url = reverse_lazy('persons:person-create')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                'page_title': 'Crear persona',
                'form_title': 'Nueva persona',
                'submit_label': 'Guardar persona',
            }
        )
        return context

    @transaction.atomic
    def form_valid(self, form):
        response = super().form_valid(form)
        ActivityLog.objects.create(
            action=ActivityLog.Action.CREATE,
            details=f'Se creó a {self.object.full_name} ({self.object.document_number}).',
            document_type=self.object.document_type,
            document_number=self.object.document_number,
        )
        messages.success(self.request, 'Persona creada correctamente.')
        return response


class PersonUpdateView(LoginRequiredMixin, UpdateView):
    model = Person
    form_class = PersonForm
    template_name = 'persons/person_form.html'
    success_url = reverse_lazy('persons:person-modify')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                'page_title': 'Modificar datos personales',
                'form_title': f'Modificar a {self.object.full_name}',
                'submit_label': 'Guardar cambios',
                'cancel_url': reverse_lazy('persons:person-modify'),
            }
        )
        return context

    @transaction.atomic
    def form_valid(self, form):
        response = super().form_valid(form)
        ActivityLog.objects.create(
            action=ActivityLog.Action.UPDATE,
            details=f'Se modificó a {self.object.full_name} ({self.object.document_number}).',
            document_type=self.object.document_type,
            document_number=self.object.document_number,
        )
        messages.success(self.request, 'Datos modificados correctamente.')
        return response


class PersonDeleteView(LoginRequiredMixin, DeleteView):
    model = Person
    template_name = 'persons/person_confirm_delete.html'
    success_url = reverse_lazy('persons:person-delete-list')

    @transaction.atomic
    def form_valid(self, form):
        person = self.get_object()
        details = f'Se borró a {person.full_name} ({person.document_number}).'
        response = super().form_valid(form)
        ActivityLog.objects.create(
            action=ActivityLog.Action.DELETE,
            details=details,
            document_type=person.document_type,
            document_number=person.document_number,
        )
        messages.success(self.request, f'{person.full_name} fue borrada.')
        return response


class NaturalQueryView(LoginRequiredMixin, TemplateView):
    template_name = 'persons/natural_query.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                'page_title': 'Consulta con inteligencia artificial',
                'n8n_configured': bool(settings.N8N_WEBHOOK_URL),
                'n8n_api_configured': bool(settings.N8N_API_TOKEN),
                'n8n_editor_url': settings.N8N_EDITOR_URL,
            }
        )
        return context

    def post(self, request, *args, **kwargs):
        command = request.POST.get('command', '')
        try:
            result = N8nRagService().execute(command)
            ActivityLog.objects.create(
                action=ActivityLog.Action.NATURAL_QUERY,
                details=f'Consulta RAG: {command}',
                question=command,
                response=result,
            )
            context = self.get_context_data()
            context.update({'result': result, 'command': command})
        except N8nIntegrationError as error:
            ActivityLog.objects.create(
                action=ActivityLog.Action.NATURAL_QUERY,
                details=f'Consulta RAG fallida: {command} — {error}',
                question=command,
                response=str(error),
            )
            context = self.get_context_data()
            context.update(
                {
                    'error': str(error),
                    'command': command,
                }
            )
        return self.render_to_response(context)


class ActivityLogListView(LoginRequiredMixin, ListView):
    model = ActivityLog
    context_object_name = 'logs'
    paginate_by = 50
    template_name = 'persons/activity_log.html'

    def get_queryset(self):
        queryset = super().get_queryset()
        document_type = self.request.GET.get('document_type', '').strip()
        document_number = self.request.GET.get('document_number', '').strip()
        transaction_date = self.request.GET.get('transaction_date', '').strip()

        if document_type:
            queryset = queryset.filter(document_type=document_type)
        if document_number:
            queryset = queryset.filter(document_number__icontains=document_number)
        if transaction_date:
            parsed_date = parse_date(transaction_date)
            if parsed_date:
                queryset = queryset.filter(created_at__date=parsed_date)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                'page_title': 'Historial de actividad',
                'document_type': self.request.GET.get('document_type', ''),
                'document_number': self.request.GET.get(
                    'document_number',
                    '',
                ),
                'transaction_date': self.request.GET.get(
                    'transaction_date',
                    '',
                ),
                'document_types': Person.DocumentType.choices,
            }
        )
        return context


@require_GET
def n8n_persons_api(request):
    expected_token = settings.N8N_API_TOKEN
    supplied_token = request.headers.get('X-N8N-Token', '')

    if not expected_token:
        return JsonResponse(
            {'error': 'El token de API n8n no está configurado.'},
            status=503,
        )
    if not hmac.compare_digest(supplied_token, expected_token):
        return JsonResponse({'error': 'Token inválido.'}, status=401)

    query = request.GET.get('q', '').strip()
    try:
        limit = min(max(int(request.GET.get('limit', '100')), 1), 100)
    except (TypeError, ValueError):
        limit = 100

    persons = Person.objects.all()
    if query:
        normalized = query.lower()
        persons = [
            person
            for person in persons
            if normalized in ' '.join(
                (
                    person.full_name,
                    person.document_type,
                    person.document_number,
                    person.get_gender_display(),
                    person.email,
                    person.mobile,
                )
            ).lower()
        ]
    else:
        persons = list(persons)

    persons = persons[:limit]
    serialized_persons = [
        {
            'id': person.id,
            'document_type': person.document_type,
            'document_type_label': person.get_document_type_display(),
            'document_number': person.document_number,
            'first_name': person.first_name,
            'second_name': person.second_name,
            'last_names': person.last_names,
            'full_name': person.full_name,
            'birth_date': person.birth_date,
            'gender': person.gender,
            'gender_label': person.get_gender_display(),
            'email': person.email,
            'mobile': person.mobile,
        }
        for person in persons
    ]
    return JsonResponse(
        {
            'source': 'django-crud',
            'count': len(serialized_persons),
            'persons': serialized_persons,
        },
        json_dumps_params={'ensure_ascii': False},
    )
