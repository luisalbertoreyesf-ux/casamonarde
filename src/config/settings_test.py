"""Ajustes para las pruebas: iguales en cualquier equipo y más rápidos."""

import logging

from .settings import *  # noqa: F403

DEBUG = False
ALLOWED_HOSTS = ["testserver"]
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
STATIC_ROOT = "/tmp"
# Los intentos fallidos de las pruebas no son avisos útiles.
logging.disable(logging.CRITICAL)
