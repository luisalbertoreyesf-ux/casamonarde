"""Historial de accesos: quién ingresó, cuándo y los intentos fallidos."""

from axes.signals import user_locked_out
from django.contrib.auth.signals import (
    user_logged_in,
    user_logged_out,
    user_login_failed,
)
from django.dispatch import receiver

from .ip import ip_cliente
from .models import RegistroAcceso

Evento = RegistroAcceso.Evento


def registrar(evento, usuario, request=None):
    RegistroAcceso.objects.create(
        evento=evento,
        usuario=str(usuario or "")[:150],
        ip=ip_cliente(request) if request else None,
    )


@receiver(user_logged_in)
def al_ingresar(request, user, **kwargs):
    registrar(Evento.CONTRASENA_OK, user.username, request)


@receiver(user_login_failed)
def al_fallar(credentials, request=None, **kwargs):
    registrar(Evento.CONTRASENA_ERROR, credentials.get("username"), request)


@receiver(user_locked_out)
def al_bloquear(request, username, **kwargs):
    registrar(Evento.BLOQUEO, username, request)


@receiver(user_logged_out)
def al_salir(request, user, **kwargs):
    if user:
        registrar(Evento.SALIDA, user.username, request)
