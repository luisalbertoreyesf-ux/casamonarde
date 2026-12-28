from django.apps import AppConfig
from django.db.models.signals import post_migrate


class CuentasConfig(AppConfig):
    name = "cuentas"

    def ready(self):
        from . import registro  # noqa: F401
        from .modulos import asegurar_rol_administrador

        post_migrate.connect(asegurar_rol_administrador, sender=self)
