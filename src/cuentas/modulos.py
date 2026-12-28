"""Módulos del panel. Cada uno tiene un permiso propio (inventario, sección 3)."""

from dataclasses import dataclass

ROL_ADMINISTRADOR = "Administrador"


@dataclass(frozen=True)
class Modulo:
    clave: str
    nombre: str
    # Nombre de la ruta. Vacío mientras el módulo no esté construido.
    ruta: str = ""

    @property
    def permiso(self):
        return f"cuentas.modulo_{self.clave}"


MODULOS = (
    Modulo("caja", "Caja"),
    Modulo("cotizacion", "Cotizaciones"),
    Modulo("reservas", "Agenda y reservas"),
    Modulo("catalogo", "Catálogo"),
    Modulo("ventas", "Ventas"),
    Modulo("egresos", "Egresos"),
    Modulo("bodega", "Bodega"),
    Modulo("clientes", "Clientes"),
    Modulo("empresa", "Datos de la empresa"),
    Modulo("banner", "Banner web"),
    Modulo("administradores", "Usuarios y accesos", "panel:accesos"),
)


def modulos_de(usuario):
    return [m for m in MODULOS if usuario.has_perm(m.permiso)]


def asegurar_rol_administrador(using, **kwargs):
    """Tras cada migración, el rol Administrador queda con todos los módulos."""
    from django.contrib.auth.models import Group, Permission

    rol, _ = Group.objects.using(using).get_or_create(name=ROL_ADMINISTRADOR)
    rol.permissions.add(
        *Permission.objects.using(using).filter(
            content_type__app_label="cuentas", codename__startswith="modulo_"
        )
    )
