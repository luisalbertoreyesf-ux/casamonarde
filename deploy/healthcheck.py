"""Chequeo de salud dentro del contenedor, sin pasar por el proxy."""

import os
import urllib.request

servidor = os.environ["ALLOWED_HOSTS"].split(",")[0].strip()
urllib.request.urlopen(
    urllib.request.Request("http://127.0.0.1:8000/salud/", headers={"Host": servidor}),
    timeout=4,
)
