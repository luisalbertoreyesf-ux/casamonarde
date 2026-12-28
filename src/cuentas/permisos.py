from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect

from .modulos import MODULOS


def requiere_modulo(clave):
    """Sin permiso para el módulo, avisa y vuelve al inicio (RF-SEG-04)."""
    modulo = next(m for m in MODULOS if m.clave == clave)

    def decorador(vista):
        @wraps(vista)
        def protegida(request, *args, **kwargs):
            if request.user.has_perm(modulo.permiso):
                return vista(request, *args, **kwargs)
            messages.error(request, f"No tienes permiso para entrar a {modulo.nombre}.")
            return redirect("panel:inicio")

        return protegida

    return decorador
