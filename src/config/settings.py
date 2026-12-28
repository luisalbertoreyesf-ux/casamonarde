"""Configuración única para local, preview y EC2. Solo cambian las variables."""

import os
import re
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def activo(nombre):
    return os.environ.get(nombre, "0") == "1"


def lista(nombre):
    return [v.strip() for v in os.environ.get(nombre, "").split(",") if v.strip()]


# --- Entorno ---------------------------------------------------------------

SECRET_KEY = os.environ["SECRET_KEY"]
DEBUG = activo("DEBUG")
HTTPS_ONLY = activo("HTTPS_ONLY")
INDEXABLE = activo("INDEXABLE")
ALLOWED_HOSTS = lista("ALLOWED_HOSTS")
CSRF_TRUSTED_ORIGINS = lista("CSRF_TRUSTED_ORIGINS")
# Dirección completa para correos y PDF, que se generan fuera de una visita.
PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")

# --- Subruta ---------------------------------------------------------------
# Caddy quita el prefijo antes de entregar la petición y Django lo agrega a
# todos los enlaces. Por eso ninguna ruta se escribe a mano.

APP_PREFIX = os.environ.get("APP_PREFIX", "").rstrip("/")
FORCE_SCRIPT_NAME = APP_PREFIX or None
STATIC_URL = f"{APP_PREFIX}/static/"

# --- Aplicación ------------------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django_otp",
    "django_otp.plugins.otp_totp",
    "django_otp.plugins.otp_static",
    "axes",
    "cuentas",
    "panel",
    "web",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "config.middleware.CabecerasMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django_otp.middleware.OTPMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "cuentas.middleware.PanelProtegidoMiddleware",
    # Debe ir al final: convierte el bloqueo por intentos en una respuesta.
    "axes.middleware.AxesMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "panel.context.menu",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "HOST": os.environ.get("DB_HOST", "db"),
        "NAME": os.environ.get("DB_NAME", "casamonarde"),
        "USER": os.environ.get("DB_USER", "casamonarde"),
        "PASSWORD": os.environ["DB_PASSWORD"],
        "CONN_MAX_AGE": 60,
        "CONN_HEALTH_CHECKS": True,
    }
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Idioma y hora ---------------------------------------------------------

LANGUAGE_CODE = "es-cl"
TIME_ZONE = "America/Santiago"
USE_TZ = True

# --- Archivos estáticos ----------------------------------------------------

STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        if DEBUG
        else "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}

# --- Ingreso ---------------------------------------------------------------

AUTH_USER_MODEL = "cuentas.Usuario"
AUTHENTICATION_BACKENDS = [
    # Primero: rechaza las cuentas bloqueadas antes de mirar la contraseña.
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{nombre}", "OPTIONS": opciones}
    for nombre, opciones in (
        (
            "UserAttributeSimilarityValidator",
            {"user_attributes": ("username", "nombre", "email")},
        ),
        ("MinimumLengthValidator", {"min_length": 12}),
        ("CommonPasswordValidator", {}),
        ("NumericPasswordValidator", {}),
    )
]
LOGIN_URL = "panel:ingresar"
LOGIN_REDIRECT_URL = "panel:inicio"
LOGOUT_REDIRECT_URL = "panel:ingresar"

OTP_TOTP_ISSUER = "Casa Monarde"

AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = timedelta(minutes=30)
AXES_LOCKOUT_PARAMETERS = ["username"]
# El bloqueo es por cuenta: cambiar de IP o de navegador no permite evitarlo.
SILENCED_SYSTEM_CHECKS = ["axes.W006"]
AXES_RESET_ON_SUCCESS = True
# Insistir durante el bloqueo no lo alarga; así nadie deja fuera a otra persona
# de forma indefinida con solo seguir intentando.
AXES_RESET_COOL_OFF_ON_FAILURE_DURING_LOCKOUT = False
AXES_LOCKOUT_TEMPLATE = "cuentas/bloqueado.html"
AXES_CLIENT_IP_CALLABLE = "cuentas.ip.ip_cliente"
# El historial lo lleva cuentas.RegistroAcceso.
AXES_DISABLE_ACCESS_LOG = True

# --- Cookies y HTTPS -------------------------------------------------------
# Nombre y ruta propios: bajo la IP puede haber otros sistemas.
# El navegador no separa las cookies por puerto. Con HTTPS llevan otro nombre
# para que las de desarrollo (8010) no tapen a las de preview (8443).

COOKIE_PREFIX = "__Secure-" if HTTPS_ONLY else ""
SESSION_COOKIE_NAME = f"{COOKIE_PREFIX}casamonarde_sessionid"
CSRF_COOKIE_NAME = f"{COOKIE_PREFIX}casamonarde_csrftoken"
SESSION_COOKIE_PATH = CSRF_COOKIE_PATH = f"{APP_PREFIX}/"
SESSION_COOKIE_AGE = 60 * 60 * 12
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = HTTPS_ONLY
SECURE_SSL_REDIRECT = HTTPS_ONLY
# Django compara la ruta completa, con la subruta incluida.
SECURE_REDIRECT_EXEMPT = [f"^{re.escape(APP_PREFIX.lstrip('/'))}/?salud/$"]
if HTTPS_ONLY:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
X_FRAME_OPTIONS = "DENY"

# --- Registros -------------------------------------------------------------

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"consola": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["consola"], "level": "WARNING"},
}
