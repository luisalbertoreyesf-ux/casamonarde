import django_otp
import segno
from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.core.paginator import Paginator
from django.shortcuts import redirect, render, resolve_url
from django.urls import reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from . import segundo_factor
from .forms import CambioClaveForm, CodigoForm, IngresoForm
from .models import RegistroAcceso
from .permisos import requiere_modulo
from .registro import registrar

Evento = RegistroAcceso.Evento
ERROR_CODIGO = (
    "El código no es válido. Si ya fallaste antes, espera unos segundos y prueba "
    "con un código nuevo."
)


def destino_seguro(request):
    destino = request.POST.get("next") or request.GET.get("next", "")
    if url_has_allowed_host_and_scheme(
        destino, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return destino
    return resolve_url("panel:inicio")


def completar_ingreso(request, dispositivo):
    django_otp.login(request, dispositivo)
    request.session.cycle_key()


class Ingresar(auth_views.LoginView):
    template_name = "cuentas/ingresar.html"
    authentication_form = IngresoForm
    redirect_authenticated_user = True


ingresar = Ingresar.as_view()
salir = auth_views.LogoutView.as_view()


def pedir_segundo_factor(request):
    if request.user.is_verified():
        return redirect("panel:inicio")
    if not segundo_factor.tiene_segundo_factor(request.user):
        return redirect("panel:activar_segundo_factor")

    form = CodigoForm(request.POST or None)
    if form.is_valid():
        dispositivo = segundo_factor.verificar_codigo(
            request.user, form.cleaned_data["codigo"]
        )
        if dispositivo:
            completar_ingreso(request, dispositivo)
            registrar(Evento.CODIGO_OK, request.user.username, request)
            return redirect(destino_seguro(request))
        registrar(Evento.CODIGO_ERROR, request.user.username, request)
        form.add_error("codigo", ERROR_CODIGO)
    return render(
        request,
        "cuentas/segundo_factor.html",
        {"form": form, "next": destino_seguro(request)},
    )


def activar_segundo_factor(request):
    if segundo_factor.tiene_segundo_factor(request.user):
        return redirect("panel:segundo_factor")

    dispositivo = segundo_factor.dispositivo_por_activar(request.user)
    form = CodigoForm(request.POST or None)
    if form.is_valid():
        codigo = "".join(form.cleaned_data["codigo"].split())
        if dispositivo.verify_is_allowed()[0] and dispositivo.verify_token(codigo):
            dispositivo.confirmed = True
            dispositivo.save(update_fields=["confirmed"])
            completar_ingreso(request, dispositivo)
            registrar(Evento.FACTOR_ACTIVADO, request.user.username, request)
            return mostrar_codigos(request, destino_seguro(request))
        registrar(Evento.CODIGO_ERROR, request.user.username, request)
        form.add_error("codigo", ERROR_CODIGO)
    return render(
        request,
        "cuentas/activar_segundo_factor.html",
        {
            "form": form,
            "next": destino_seguro(request),
            "qr": segno.make(dispositivo.config_url, error="m").svg_data_uri(scale=5),
            "clave": segundo_factor.clave_manual(dispositivo),
        },
    )


def mostrar_codigos(request, continuar):
    """Los códigos se muestran solo en esta respuesta."""
    codigos = segundo_factor.crear_codigos_recuperacion(request.user)
    return render(
        request, "cuentas/codigos.html", {"codigos": codigos, "continuar": continuar}
    )


def cuenta(request):
    return render(
        request,
        "cuentas/cuenta.html",
        {"codigos_disponibles": segundo_factor.codigos_disponibles(request.user)},
    )


@require_POST
def renovar_codigos(request):
    registrar(Evento.CODIGOS_NUEVOS, request.user.username, request)
    return mostrar_codigos(request, resolve_url("panel:cuenta"))


class CambiarClave(auth_views.PasswordChangeView):
    template_name = "cuentas/cambiar_clave.html"
    form_class = CambioClaveForm
    success_url = reverse_lazy("panel:cuenta")

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        registrar(Evento.CLAVE_CAMBIADA, self.request.user.username, self.request)
        messages.success(self.request, "Tu contraseña quedó cambiada.")
        return respuesta


cambiar_clave = CambiarClave.as_view()


@requiere_modulo("administradores")
def accesos(request):
    pagina = Paginator(RegistroAcceso.objects.all(), 50).get_page(
        request.GET.get("pagina")
    )
    return render(request, "cuentas/accesos.html", {"pagina": pagina})
