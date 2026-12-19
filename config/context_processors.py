from django.conf import settings


def microsoft_sso(request):
    return {
        'debug': settings.DEBUG,
        'microsoft_configured': bool(
            settings.MICROSOFT_CLIENT_ID
            and settings.MICROSOFT_CLIENT_SECRET
        ),
        'microsoft_tenant_id': settings.MICROSOFT_TENANT_ID,
    }
