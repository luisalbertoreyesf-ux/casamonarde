from django.contrib.auth.models import AbstractUser
from django.db import models

from .modulos import MODULOS, ROL_ADMINISTRADOR


class Usuario(AbstractUser):
    first_name = None
    last_name = None
    nombre = models.CharField("nombre", max_length=150)
    email = models.EmailField("correo", blank=True)

    REQUIRED_FIELDS = ["nombre"]

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"
        permissions = [
            (f"modulo_{m.clave}", f"Puede usar el módulo {m.nombre}") for m in MODULOS
        ]

    def __str__(self):
        return self.nombre or self.username

    def get_full_name(self):
        return self.nombre

    def get_short_name(self):
        return self.nombre

    @property
    def rol(self):
        if self.is_superuser:
            return ROL_ADMINISTRADOR
        return ", ".join(self.groups.values_list("name", flat=True)) or "Sin rol"


class RegistroAcceso(models.Model):
    class Evento(models.TextChoices):
        CONTRASENA_OK = "contrasena_ok", "Contraseña correcta"
        CONTRASENA_ERROR = "contrasena_error", "Ingreso rechazado"
        BLOQUEO = "bloqueo", "Cuenta bloqueada por intentos"
        CODIGO_OK = "codigo_ok", "Ingreso completo con segundo factor"
        CODIGO_ERROR = "codigo_error", "Segundo factor incorrecto"
        FACTOR_ACTIVADO = "factor_activado", "Segundo factor activado"
        FACTOR_RESTABLECIDO = "factor_restablecido", "Segundo factor restablecido"
        CODIGOS_NUEVOS = "codigos_nuevos", "Códigos de recuperación renovados"
        CLAVE_CAMBIADA = "clave_cambiada", "Contraseña cambiada"
        SALIDA = "salida", "Cierre de sesión"

    fecha = models.DateTimeField(auto_now_add=True, db_index=True)
    # Texto y no relación: también se registran nombres de usuario inexistentes.
    usuario = models.CharField(max_length=150)
    evento = models.CharField(max_length=30, choices=Evento.choices)
    ip = models.GenericIPAddressField("IP", null=True)

    class Meta:
        ordering = ["-fecha", "-id"]
        verbose_name = "registro de acceso"
        verbose_name_plural = "registros de acceso"

    def __str__(self):
        return f"{self.usuario}: {self.get_evento_display()}"
