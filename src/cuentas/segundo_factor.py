import base64

import django_otp
from django.db import transaction
from django_otp.plugins.otp_static.models import StaticDevice, StaticToken
from django_otp.plugins.otp_totp.models import TOTPDevice

CANTIDAD_CODIGOS = 10


def tiene_segundo_factor(usuario):
    return TOTPDevice.objects.devices_for_user(usuario, confirmed=True).exists()


def dispositivo_por_activar(usuario):
    dispositivo, _ = TOTPDevice.objects.get_or_create(
        user=usuario, confirmed=False, defaults={"name": "Aplicación de códigos"}
    )
    return dispositivo


def clave_manual(dispositivo):
    clave = base64.b32encode(dispositivo.bin_key).decode().rstrip("=")
    return " ".join(clave[i : i + 4] for i in range(0, len(clave), 4))


def verificar_codigo(usuario, codigo):
    """Devuelve el dispositivo si el código es válido.

    La espera creciente tras cada error la aplica django-otp. Se consulta un solo
    tipo de dispositivo para que un error no penalice también al otro.
    """
    codigo = "".join(codigo.split()).lower()
    es_de_aplicacion = codigo.isdigit() and len(codigo) == 6
    modelo = TOTPDevice if es_de_aplicacion else StaticDevice
    for dispositivo in modelo.objects.devices_for_user(usuario, confirmed=True):
        valido = django_otp.verify_token(usuario, dispositivo.persistent_id, codigo)
        if valido:
            return valido
    return None


@transaction.atomic
def crear_codigos_recuperacion(usuario):
    """Reemplaza los códigos anteriores. Cada uno sirve una sola vez."""
    StaticDevice.objects.filter(user=usuario).delete()
    dispositivo = StaticDevice.objects.create(
        user=usuario, name="Códigos de recuperación"
    )
    codigos = [StaticToken.random_token() for _ in range(CANTIDAD_CODIGOS)]
    StaticToken.objects.bulk_create(
        StaticToken(device=dispositivo, token=codigo) for codigo in codigos
    )
    return codigos


def codigos_disponibles(usuario):
    return StaticToken.objects.filter(device__user=usuario).count()


@transaction.atomic
def restablecer(usuario):
    TOTPDevice.objects.filter(user=usuario).delete()
    StaticDevice.objects.filter(user=usuario).delete()
