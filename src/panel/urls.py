from django.urls import path

from cuentas import views as cuentas

from . import views

app_name = "panel"
urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("ingresar/", cuentas.ingresar, name="ingresar"),
    path("salir/", cuentas.salir, name="salir"),
    path("segundo-factor/", cuentas.pedir_segundo_factor, name="segundo_factor"),
    path(
        "segundo-factor/activar/",
        cuentas.activar_segundo_factor,
        name="activar_segundo_factor",
    ),
    path("cuenta/", cuentas.cuenta, name="cuenta"),
    path("cuenta/clave/", cuentas.cambiar_clave, name="cambiar_clave"),
    path("cuenta/codigos/", cuentas.renovar_codigos, name="renovar_codigos"),
    path("accesos/", cuentas.accesos, name="accesos"),
]
