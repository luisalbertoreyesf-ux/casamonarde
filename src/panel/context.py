from cuentas.modulos import modulos_de


def menu(request):
    usuario = getattr(request, "user", None)
    if usuario is None or not usuario.is_authenticated:
        return {}
    return {"menu_modulos": modulos_de(usuario)}
