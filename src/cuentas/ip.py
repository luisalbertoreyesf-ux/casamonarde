import ipaddress

from django.conf import settings


def ip_cliente(request):
    """IP de quien visita.

    Solo detrás de Caddy se lee X-Forwarded-For, y se usa el último valor, que es
    el que agrega el propio Caddy. Los anteriores los puede inventar el visitante.
    """
    ip = request.META.get("REMOTE_ADDR", "")
    if settings.HTTPS_ONLY:
        reenviada = request.META.get("HTTP_X_FORWARDED_FOR", "")
        ip = reenviada.split(",")[-1].strip() or ip
    try:
        return str(ipaddress.ip_address(ip))
    except ValueError:
        return None
