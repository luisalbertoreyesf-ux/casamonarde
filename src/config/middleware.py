from django.conf import settings

POLITICA_CONTENIDO = "; ".join(
    (
        "default-src 'self'",
        "img-src 'self' data:",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "frame-ancestors 'none'",
    )
)


class CabecerasMiddleware:
    """Cabeceras comunes: qué puede cargar la página, buscadores y caché."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        respuesta = self.get_response(request)
        respuesta.headers.setdefault("Content-Security-Policy", POLITICA_CONTENIDO)
        en_panel = request.path_info.startswith("/panel/")
        if en_panel:
            respuesta.headers["Cache-Control"] = "no-store"
        if en_panel or not settings.INDEXABLE:
            respuesta.headers["X-Robots-Tag"] = "noindex, nofollow"
        return respuesta
