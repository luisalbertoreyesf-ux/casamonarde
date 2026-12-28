from urllib.parse import urlencode

from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect, resolve_url
from django.urls import reverse

from .segundo_factor import tiene_segundo_factor

SIN_SESION = {"ingresar"}
SIN_SEGUNDO_FACTOR = {"segundo_factor", "activar_segundo_factor", "salir"}


class PanelProtegidoMiddleware:
    """Todo el panel exige sesión y segundo factor, salvo lo listado arriba.

    Una pantalla nueva queda protegida sin tener que acordarse de marcarla.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        ruta = request.resolver_match
        if "panel" not in ruta.namespaces or ruta.url_name in SIN_SESION:
            return None

        # Tras ingresar solo se vuelve a páginas, nunca a un formulario enviado.
        destino = (
            request.get_full_path()
            if request.method == "GET"
            else resolve_url("panel:inicio")
        )
        if not request.user.is_authenticated:
            return redirect_to_login(destino)
        if ruta.url_name in SIN_SEGUNDO_FACTOR or request.user.is_verified():
            return None

        paso = (
            "panel:segundo_factor"
            if tiene_segundo_factor(request.user)
            else "panel:activar_segundo_factor"
        )
        return redirect(f"{reverse(paso)}?{urlencode({'next': destino})}")
