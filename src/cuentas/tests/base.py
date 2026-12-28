from django.test import TestCase
from django.urls import reverse
from django_otp.oath import totp
from django_otp.plugins.otp_totp.models import TOTPDevice

from cuentas.models import Usuario

CLAVE = "vajilla-de-prueba-9"


class PanelTestCase(TestCase):
    def crear_usuario(self, username="persona", **extra):
        return Usuario.objects.create_user(
            username, password=CLAVE, nombre="Persona de Prueba", **extra
        )

    def crear_administrador(self, username="jefatura"):
        return Usuario.objects.create_superuser(
            username, password=CLAVE, nombre="Jefatura"
        )

    def activar_factor(self, usuario):
        return TOTPDevice.objects.create(user=usuario, name="prueba", confirmed=True)

    def codigo(self, dispositivo):
        return f"{totp(dispositivo.bin_key):06d}"

    def codigo_malo(self, dispositivo):
        validos = {totp(dispositivo.bin_key, drift=d) for d in range(-2, 3)}
        return next(f"{n:06d}" for n in range(1000) if n not in validos)

    def poner_clave(self, username="persona", clave=CLAVE, **extra):
        return self.client.post(
            reverse("panel:ingresar"),
            {"username": username, "password": clave, **extra},
        )

    def ingresar(self, usuario):
        """Ingreso completo, pasando por ambas pantallas."""
        dispositivo = self.activar_factor(usuario)
        self.poner_clave(usuario.username)
        self.client.post(
            reverse("panel:segundo_factor"), {"codigo": self.codigo(dispositivo)}
        )
        return dispositivo
