.DEFAULT_GOAL := ayuda
DEV := docker compose
PRE := docker compose -f compose.preview.yaml

ayuda: ## Muestra esta lista
	@grep -E '^[a-z-]+:.*##' Makefile | sed -E 's/:.*## /|/' | awk -F'|' '{printf "  make %-18s %s\n", $$1, $$2}'

iniciar: ## Construye y levanta desarrollo en http://localhost:8010/
	@sh scripts/crear_env.sh
	$(DEV) build app
	$(DEV) run --rm app python manage.py migrate
	$(DEV) up -d

detener: ## Detiene desarrollo y conserva los datos
	$(DEV) down

registros: ## Muestra los registros de desarrollo
	$(DEV) logs -f app

admin: ## Crea tu cuenta de administración
	$(DEV) exec app python manage.py createsuperuser

migraciones: ## Genera y aplica cambios de base de datos
	$(DEV) exec app python manage.py makemigrations
	$(DEV) exec app python manage.py migrate

probar: ## Revisa el código y ejecuta las pruebas
	$(DEV) run --rm app sh -c "ruff check . && ruff format --check . && python manage.py makemigrations --check --dry-run && python manage.py test --settings=config.settings_test"

preview: ## Levanta la imagen final en https://localhost:8443/sistemas/casamonarde/
	@sh scripts/crear_env.sh
	$(PRE) build app
	$(PRE) run --rm app python manage.py migrate
	$(PRE) up -d --wait
	python3 scripts/revisar_publicacion.py https://localhost:8443/sistemas/casamonarde/ --certificado-local

preview-admin: ## Crea una cuenta de administración en preview
	$(PRE) exec app python manage.py createsuperuser

preview-detener: ## Detiene preview y conserva los datos
	$(PRE) down

.PHONY: ayuda iniciar detener registros admin migraciones probar preview preview-admin preview-detener
