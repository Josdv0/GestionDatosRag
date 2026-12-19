from django.conf import settings
from django.http import HttpResponseForbidden


class ServiceRouteMiddleware:
    COMMON_PREFIXES = (
        '/accounts/',
        '/admin/',
        '/static/',
        '/media/',
    )
    SERVICE_PREFIXES = {
        'create': ('/crear/',),
        'modify': ('/modificar/',),
        'consult': ('/consultar/',),
        'delete': ('/borrar/',),
        'log': ('/log/',),
        'rag': (
            '/lenguaje-natural/',
            '/api/n8n/personas/',
        ),
    }

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        service_mode = settings.SERVICE_MODE
        if service_mode != 'main':
            allowed_prefixes = self.COMMON_PREFIXES + self.SERVICE_PREFIXES.get(
                service_mode,
                (),
            )
            if not any(
                request.path.startswith(prefix)
                for prefix in allowed_prefixes
            ):
                return HttpResponseForbidden(
                    'Esta ruta no pertenece al microservicio activo.'
                )

        return self.get_response(request)
