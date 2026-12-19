from django.conf import settings
from django.urls import reverse

from .models import Person


def person_count(request):
    return {'person_count': Person.objects.count()}


def service_urls(request):
    return {
        'service_home_url': settings.SERVICE_HOME_URL
        or reverse('persons:home'),
        'service_create_url': settings.SERVICE_CREATE_URL
        or reverse('persons:person-create'),
        'service_modify_url': settings.SERVICE_MODIFY_URL
        or reverse('persons:person-modify'),
        'service_consult_url': settings.SERVICE_CONSULT_URL
        or reverse('persons:person-consult'),
        'service_delete_url': settings.SERVICE_DELETE_URL
        or reverse('persons:person-delete-list'),
        'service_log_url': settings.SERVICE_LOG_URL
        or reverse('persons:activity-log'),
        'service_rag_url': settings.SERVICE_RAG_URL
        or reverse('persons:natural-query'),
    }
