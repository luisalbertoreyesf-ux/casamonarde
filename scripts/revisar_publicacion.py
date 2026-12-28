#!/usr/bin/env python3
"""Revisa una publicación desde afuera, sin ingresar ni modificar nada.

Uso: revisar_publicacion.py https://99.99.99.99/sistemas/casamonarde/
"""

import argparse
import re
import ssl
import sys
import urllib.error
import urllib.request
from urllib.parse import urljoin, urlsplit


class SinRedirigir(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("base")
    p.add_argument(
        "--certificado-local",
        action="store_true",
        help="acepta el certificado propio de Caddy; solo para preview",
    )
    args = p.parse_args()
    base = args.base.rstrip("/") + "/"
    prefijo = urlsplit(base).path

    contexto = ssl.create_default_context()
    if args.certificado_local:
        if urlsplit(base).hostname != "localhost":
            p.error("--certificado-local solo se permite con localhost")
        contexto.check_hostname = False
        contexto.verify_mode = ssl.CERT_NONE
    abrir = urllib.request.build_opener(
        SinRedirigir, urllib.request.HTTPSHandler(context=contexto)
    ).open

    def pedir(url):
        try:
            r = abrir(url, timeout=15)
        except urllib.error.HTTPError as e:
            r = e
        return r.status, r.headers, r.read()

    fallas = 0

    def revisar(nombre, bien, detalle=""):
        nonlocal fallas
        fallas += not bien
        print(f"  {'bien ' if bien else 'FALLA'}  {nombre} {detalle}".rstrip())

    print(base)
    estado, _, cuerpo = pedir(base)
    revisar("La portada responde", estado == 200, f"({estado})")
    ingreso = urljoin(base, "panel/ingresar/")
    estado, cabeceras, cuerpo_ingreso = pedir(ingreso)
    revisar("El ingreso responde", estado == 200, f"({estado})")

    enlaces = set()
    for html in (cuerpo, cuerpo_ingreso):
        enlaces |= set(re.findall(r'(?:href|src|action)="(/[^"]*)"', html.decode()))
    fuera = sorted(e for e in enlaces if not e.startswith(prefijo))
    revisar("Los enlaces respetan la subruta", not fuera, " ".join(fuera))
    estaticos = sorted(e for e in enlaces if "/static/" in e)
    rotos = [e for e in estaticos if pedir(urljoin(base, e))[0] != 200]
    revisar(
        "Los archivos estáticos cargan",
        bool(estaticos) and not rotos,
        f"({len(estaticos)}) " + " ".join(rotos),
    )

    estado, cab, _ = pedir(urljoin(base, "panel/"))
    lleva = cab.get("Location", "").startswith(f"{prefijo}panel/ingresar/")
    revisar("El panel exige ingreso", estado == 302 and lleva, f"({estado})")

    if base.startswith("https"):
        cookies = cabeceras.get_all("Set-Cookie") or []
        seguras = bool(cookies) and all(
            c.startswith("__Secure-")
            and "; Secure" in c
            and f"Path={prefijo};" in c + ";"
            for c in cookies
        )
        revisar("Las cookies son seguras y propias de la ruta", seguras)
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())
