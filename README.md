# Casa Monarde

Sitio web y panel de administración para el arriendo de vajilla. Django 5.2, PostgreSQL 18 y Docker.

- [Inventario funcional](docs/inventario-funcional.md): qué debe hacer el sistema.
- [Arquitectura y despliegue](docs/arquitectura-y-despliegue.md): cómo se construye y se publica, por fases.

**Estado:** fase 0, base local. Funcionan la portada provisoria, el ingreso con segundo factor, los permisos por módulo y el historial de accesos. Los módulos de negocio aún no existen.

## Partir

Requiere Docker y `make`.

```bash
make iniciar   # crea el .env con claves aleatorias, construye y levanta
make admin     # crea tu cuenta de administración
```

- Sitio: http://localhost:8010/
- Panel: http://localhost:8010/panel/

En el primer ingreso, el panel pide activar el segundo factor con una aplicación de códigos.

## Comandos

| Comando | Para qué |
|---|---|
| `make probar` | Estilo, migraciones pendientes y pruebas |
| `make preview` | Imagen final con HTTPS y subruta, como en la EC2 |
| `make preview-admin` | Cuenta de administración para preview |
| `make migraciones` | Genera y aplica cambios de base de datos |
| `make registros` | Registros de desarrollo |
| `make detener` y `make preview-detener` | Detienen, conservando los datos |

Preview queda en https://localhost:8443/sistemas/casamonarde/ y tiene su propia base de datos. El navegador advierte que el certificado es local; es lo esperado.

## Problemas de acceso

```bash
# Quedé bloqueado por intentos fallidos
docker compose exec app python manage.py axes_reset_username USUARIO

# Perdí el teléfono y los códigos de recuperación
docker compose exec app python manage.py restablecer_segundo_factor USUARIO

# Olvidé la contraseña
docker compose exec app python manage.py changepassword USUARIO
```

## Reglas del proyecto

- **No escribir rutas a mano.** Usar `{% url %}`, `{% static %}` y `reverse()`: el sistema se publica bajo una subruta.
- **Todo lo que esté bajo `panel/` queda protegido** por `PanelProtegidoMiddleware`. Cada módulo agrega además `@requiere_modulo`.
- **Un módulo aparece en el menú** al indicar su ruta en `src/cuentas/modulos.py`.
- **Probar en preview antes de publicar.**
- Sin datos reales de clientes ni claves en el repositorio.
