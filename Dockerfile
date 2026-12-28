FROM python:3.13-slim-bookworm@sha256:e7eb637a371cde6969075753238611dfda78dc9eeea4b5790708ebf4f1addee7 AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_ROOT_USER_ACTION=ignore
WORKDIR /app
RUN useradd --create-home --uid 1000 app
COPY requirements.txt /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# Desarrollo: el código se monta desde el equipo.
FROM base AS dev
COPY requirements.txt requirements-dev.txt /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements-dev.txt
ENV RUFF_NO_CACHE=true
USER app
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

# Imagen que se publica: la misma en preview y en la EC2.
FROM base AS final
COPY deploy/healthcheck.py /usr/local/bin/healthcheck.py
COPY src/ ./
# Los valores de esta línea solo permiten reunir los estáticos; no quedan en la imagen.
RUN SECRET_KEY=solo-construccion DB_PASSWORD=x ALLOWED_HOSTS=x python manage.py collectstatic --noinput
USER app
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "/usr/local/bin/healthcheck.py"]
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", \
     "--workers", "2", "--threads", "2", "--worker-tmp-dir", "/dev/shm", \
     "--access-logfile", "-"]
