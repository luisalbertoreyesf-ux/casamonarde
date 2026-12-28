from django.core.management.base import BaseCommand, CommandError

from cuentas import segundo_factor
from cuentas.models import RegistroAcceso, Usuario
from cuentas.registro import registrar


class Command(BaseCommand):
    help = "Quita el segundo factor de una cuenta. Se activa de nuevo al ingresar."

    def add_arguments(self, parser):
        parser.add_argument("usuario")

    def handle(self, usuario, **opciones):
        try:
            cuenta = Usuario.objects.get(username=usuario)
        except Usuario.DoesNotExist:
            raise CommandError(f"No existe el usuario {usuario}.") from None
        segundo_factor.restablecer(cuenta)
        registrar(RegistroAcceso.Evento.FACTOR_RESTABLECIDO, cuenta.username)
        self.stdout.write(self.style.SUCCESS("Segundo factor restablecido."))
