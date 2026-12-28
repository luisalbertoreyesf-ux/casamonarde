# Casa Monarde: arquitectura y plan de despliegue por fases

**Fecha:** 28-12-2026.
**Avance:** fase 0 construida y probada en local el 28-12-2026.
**Decisión:** sitio web y panel en un solo proyecto Django, con PostgreSQL y Docker, en una EC2 t3.small con Ubuntu que podrá alojar a otros clientes.
**Documento relacionado:** [inventario-funcional.md](inventario-funcional.md). Los códigos `RF-`, `RN-` y `D-` se definen ahí.

La IP `99.99.99.99` es un ejemplo. Los fragmentos de configuración son la base para implementar, no archivos definitivos.

## Contenido

1. [Resumen](#1-resumen)
2. [Stack](#2-stack)
3. [Arquitectura en la EC2](#3-arquitectura-en-la-ec2)
4. [De la IP al dominio sin reprogramar](#4-de-la-ip-al-dominio-sin-reprogramar)
5. [HTTPS sobre la IP](#5-https-sobre-la-ip)
6. [Acceso restringido al panel](#6-acceso-restringido-al-panel)
7. [Estructura del proyecto](#7-estructura-del-proyecto)
8. [Desarrollo local en WSL](#8-desarrollo-local-en-wsl)
9. [Preparación de la EC2](#9-preparación-de-la-ec2)
10. [Procedimiento de despliegue](#10-procedimiento-de-despliegue)
11. [Fases](#11-fases)
12. [Migración de datos y salida a producción](#12-migración-de-datos-y-salida-a-producción)
13. [Respaldos y monitoreo](#13-respaldos-y-monitoreo)
14. [Riesgos y puntos por validar](#14-riesgos-y-puntos-por-validar)
15. [Lo que se necesita para partir](#15-lo-que-se-necesita-para-partir)

---

## 1. Resumen

| Etapa | Sitio web | Panel |
|---|---|---|
| Local | `http://localhost:8010/` | `http://localhost:8010/panel/` |
| EC2 por IP | `https://99.99.99.99/sistemas/casamonarde/` | `https://99.99.99.99/sistemas/casamonarde/panel/` |
| Producción | `https://www.casamonarde.cl/` | `https://www.casamonarde.cl/panel/` |

- **El mismo código sirve para las tres etapas.** Solo cambian variables de entorno.
- **El primer entregable en la EC2 es el acceso:** una portada provisoria y el panel con ingreso restringido a una sola persona administradora.
- **Sentora sigue operando sin cambios** hasta la última fase. El sistema nuevo no toca el actual.
- En la etapa por IP, **el acceso se limita a tu dirección de internet** desde el firewall de AWS, además del usuario y contraseña.

---

## 2. Stack

| Capa | Elección | Notas |
|---|---|---|
| Servidor | Ubuntu 26.04 LTS | Docker lo soporta oficialmente |
| Contenedores | Docker Engine y Docker Compose | Sin Kubernetes ni paneles de hosting |
| Proxy y HTTPS | Caddy 2.11 o superior | Certificados automáticos, para dominio e IP |
| Aplicación | Python 3.13 y Django 5.2 LTS | Soporte hasta abril de 2028. La 6.2 LTS se espera para abril de 2027 |
| Servidor de aplicación | Gunicorn | 2 procesos con 2 hilos |
| Interfaz | Plantillas de Django, HTMX y Bootstrap | Sin proyecto de frontend separado |
| Calendario | FullCalendar | Es la misma librería que usa el panel actual |
| Base de datos | PostgreSQL 18 | Soporte hasta noviembre de 2030 |
| PDF | WeasyPrint | Cotización y guía a partir de plantillas HTML |
| Archivos estáticos | WhiteNoise | Dentro de la aplicación |
| Imágenes del catálogo | Volumen en disco, servido por Caddy | Hoy son unos 43 MB |
| Correo | Amazon SES por el puerto 587 | EC2 bloquea la salida por el puerto 25 |
| Tareas programadas | Comandos de Django con temporizadores del sistema | No se justifica una cola de tareas |

No se incluyen Redis, Celery ni una API pública. Se agregan solo si aparece una necesidad concreta.

---

## 3. Arquitectura en la EC2

```mermaid
flowchart LR
    U[Navegador] -->|443| C[Caddy]
    C -->|red casamonarde| A[App Django]
    A --> P[(PostgreSQL)]
    C -->|red cliente 2| B[App de otro cliente]
    B --> P
    C --> M[Imágenes en disco]
    P --> R[Respaldo diario en S3]
```

### Separación en el servidor

```
/srv/
├── plataforma/          Compartido: Caddy y PostgreSQL
│   ├── compose.yaml
│   ├── Caddyfile
│   └── .env
└── apps/
    ├── casamonarde/     compose.yaml, .env, media/
    └── otro-cliente/
```

### Reglas para compartir la instancia

1. **Una red Docker por cliente.** Caddy y PostgreSQL se conectan a cada red, pero las aplicaciones no se ven entre sí.
2. **Una base y un usuario de PostgreSQL por cliente**, sin permisos de superusuario.
3. **Solo Caddy publica puertos** (80 y 443). Los puertos publicados por Docker pasan por encima de `ufw`, así que PostgreSQL nunca se publica.
4. **Límite de memoria por contenedor.**
5. **Cada cliente en su propio dominio al salir a producción.** Las subrutas bajo la IP son solo para pruebas: comparten origen en el navegador y no quedan realmente aisladas entre sí.

### Presupuesto de memoria (estimado)

| Componente | Uso esperado | Límite |
|---|---|---|
| Ubuntu y Docker | 450 MB | No aplica |
| PostgreSQL | 200 MB | 384 MB |
| Casa Monarde | 250 MB | 512 MB |
| Caddy | 40 MB | 128 MB |
| **Disponible** | **cerca de 1 GB** | Más 2 GB de swap como resguardo |

Estas cifras se deben medir en la fase 1 y repetir en cada fase. **Si la memoria disponible baja de 400 MB en uso normal, conviene pasar a t3.medium** antes de sumar clientes.

---

## 4. De la IP al dominio sin reprogramar

### Cómo funciona

1. Caddy recibe `/sistemas/casamonarde/panel/`, **quita el prefijo** y entrega `/panel/` a Django.
2. Django conoce el prefijo por una variable y lo agrega a todos los enlaces que genera.
3. Al pasar al dominio, el prefijo queda vacío.

### Variables que cambian

| Variable | Local | EC2 por IP | Dominio |
|---|---|---|---|
| `APP_PREFIX` | vacío | `/sistemas/casamonarde` | vacío |
| `ALLOWED_HOSTS` | `localhost` | `99.99.99.99` | `www.casamonarde.cl` |
| `CSRF_TRUSTED_ORIGINS` | `http://localhost:8010` | `https://99.99.99.99` | `https://www.casamonarde.cl` |
| `PUBLIC_BASE_URL` | `http://localhost:8010` | `https://99.99.99.99/sistemas/casamonarde` | `https://www.casamonarde.cl` |
| `HTTPS_ONLY` | `0` | `1` | `1` |
| `INDEXABLE` | `0` | `0` | `1` |

### Configuración de Django

```python
APP_PREFIX = env("APP_PREFIX", default="").rstrip("/")

FORCE_SCRIPT_NAME = APP_PREFIX or None
STATIC_URL = f"{APP_PREFIX}/static/"
MEDIA_URL = f"{APP_PREFIX}/media/"

LOGIN_URL = "panel:ingresar"
LOGIN_REDIRECT_URL = "panel:inicio"

# Con HTTPS llevan otro nombre: el navegador no separa las cookies por puerto.
COOKIE_PREFIX = "__Secure-" if HTTPS_ONLY else ""
SESSION_COOKIE_NAME = f"{COOKIE_PREFIX}casamonarde_sessionid"
CSRF_COOKIE_NAME = f"{COOKIE_PREFIX}casamonarde_csrftoken"
SESSION_COOKIE_PATH = CSRF_COOKIE_PATH = f"{APP_PREFIX}/"

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = HTTPS_ONLY
```

**Esta configuración ya se probó** con Django 5.2 en un contenedor local, emulando el proxy. Funcionaron en ambos modos los enlaces, los archivos estáticos, el ingreso, la redirección a HTTPS, las cookies y el rechazo de formularios de otro origen. En la fase 0 se confirmó también con Caddy, HTTPS local y subruta (`make preview`).

### Reglas para todo el desarrollo

- **Nunca escribir rutas a mano.** Usar siempre `{% url %}`, `{% static %}` y `reverse()`, también en los atributos de HTMX.
- El JavaScript recibe sus direcciones desde la plantilla.
- Los correos y PDF usan `PUBLIC_BASE_URL`.
- Los enlaces internos de los banners se guardan sin dominio ni prefijo.

---

## 5. HTTPS sobre la IP

Es posible tener un certificado válido, sin advertencias, para una IP. Let's Encrypt los ofrece desde enero de 2026, con estas condiciones:

- **Duran poco más de 6 días** y dependen de la renovación automática.
- Exigen el perfil `shortlived`, disponible en Caddy desde la versión 2.10.
- La IP debe ser **pública y fija** (Elastic IP).
- El **puerto 80 debe quedar abierto a todo internet** para la validación. Ahí solo hay validaciones y redirecciones a HTTPS.

### Caddyfile para la etapa por IP

```
{
    email {$ACME_EMAIL}
    default_sni {$PUBLIC_IP}
}

https://{$PUBLIC_IP} {
    tls {
        issuer acme {
            profile shortlived
            disable_tlsalpn_challenge
        }
    }

    header X-Robots-Tag "noindex, nofollow"

    redir /sistemas/casamonarde /sistemas/casamonarde/ 308

    handle_path /sistemas/casamonarde/media/* {
        root * /srv/media/casamonarde
        file_server
    }
    handle_path /sistemas/casamonarde/* {
        reverse_proxy casamonarde-app:8000
    }
    handle {
        respond 404
    }
}
```

- `default_sni` es necesario porque el navegador no envía un nombre de servidor cuando se entra por IP.
- `disable_tlsalpn_challenge` hace que la validación use el puerto 80, ya que el 443 estará restringido.
- La primera emisión se prueba contra el ambiente de *staging* de Let's Encrypt, para no agotar sus límites.

**Alternativa si falla:** reemplazar el bloque `tls` por `tls internal`. La conexión queda cifrada, pero el navegador muestra una advertencia. Solo sirve para tus pruebas.

### Caddyfile para producción

```
casamonarde.cl {
    redir https://www.casamonarde.cl{uri} permanent
}

www.casamonarde.cl {
    handle_path /media/* {
        root * /srv/media/casamonarde
        file_server
    }
    handle {
        reverse_proxy casamonarde-app:8000
    }
}
```

---

## 6. Acceso restringido al panel

Es el primer entregable en la EC2. Se aplican varias barreras, de afuera hacia adentro:

| Barrera | Qué hace |
|---|---|
| 1. Firewall de AWS | El puerto 443 acepta **solo tu IP**. Nadie más llega siquiera al formulario |
| 2. HTTPS | Obligatorio, con cookies seguras |
| 3. Usuario y contraseña | Mínimo 12 caracteres, con rechazo de contraseñas comunes |
| 4. Segundo factor | Código de una aplicación como Google Authenticator, con códigos de recuperación |
| 5. Bloqueo por intentos | 5 intentos fallidos bloquean por 30 minutos |
| 6. Rol | Solo el rol Administrador ve los módulos y la gestión de usuarios |

Si tu proveedor de internet cambia tu IP, hay que actualizar la regla del firewall desde la consola de AWS.

### La cuenta de administración

- El campo **local** del ingreso (RF-SEG-01) queda pendiente hasta resolver D-08.
- Se crea **directamente en el servidor**, con un comando interactivo que pide la contraseña. Nunca queda en el código, en el `.env` ni en el historial:

```bash
docker compose exec app python manage.py createsuperuser
```

- **No se copian usuarios ni contraseñas del sistema actual.**
- No hay registro público. Las cuentas siguientes las crea quien administra, desde el panel (RF-SEG-07).
- Mientras no haya correo configurado, la contraseña se restablece por comando en el servidor.
- El modelo de usuario será propio **desde el primer día**, porque cambiarlo más adelante en Django es costoso.

### Permisos

Se usan los grupos de Django, con un permiso por módulo equivalente a los actuales. Se parte con el rol **Administrador**. Los demás perfiles dependen de D-09.

El administrador interno de Django (`/admin/`) **no se publica**. El panel se construye con pantallas propias.

### Criterios de aceptación

- [ ] Desde tu conexión se puede ingresar con contraseña y segundo factor.
- [ ] Desde otra conexión, por ejemplo datos móviles, la página no responde.
- [ ] Sin sesión, cualquier dirección del panel lleva al ingreso.
- [ ] Al quinto intento fallido la cuenta queda bloqueada, incluso con la contraseña correcta.
- [ ] Un usuario sin rol Administrador no accede a la gestión de usuarios.
- [ ] Queda registrado quién ingresó, cuándo y los intentos fallidos.

---

## 7. Estructura del proyecto

Se recomienda un **repositorio nuevo**, separado del sistema actual. El actual contiene datos reales de clientes y credenciales que no deben llegar al nuevo.

```
casamonarde/
├── compose.yaml            Desarrollo local
├── compose.preview.yaml    Local con Caddy y subruta, igual que en la EC2
├── Dockerfile
├── requirements.txt        Versiones exactas
├── Makefile                Comandos del proyecto
├── .env.example            Nombres de variables, sin valores reales
├── deploy/                 Caddy, chequeo de salud y, en la fase 1, el servidor
├── scripts/                Creación del .env y revisión de una publicación
├── docs/
└── src/
    ├── config/             Configuración y rutas
    ├── cuentas/            Usuarios, roles, ingreso, segundo factor
    ├── panel/              Estructura, menú e inicio del panel
    ├── catalogo/           Productos y categorías
    ├── bodega/             Artículos, inventarios, mermas
    ├── clientes/
    ├── cotizaciones/
    ├── reservas/           Agenda, disponibilidad, devoluciones
    ├── caja/               Turnos, pagos, arqueo
    ├── ventas/
    ├── egresos/
    ├── contenido/          Banners, textos, datos de la empresa
    └── web/                Páginas públicas
```

Cada módulo se agrega en su fase. Hoy existen `config`, `cuentas`, `panel` y `web`.

### Criterios de diseño

- **Las reglas RN-01 a RN-12 viven en funciones de negocio**, no en las pantallas, y cada una tiene pruebas automáticas.
- **Montos en pesos enteros**, sin decimales.
- **Zona horaria** `America/Santiago` e idioma español de Chile.
- **Stock, pagos y correlativos se guardan en transacciones**, para que dos personas trabajando a la vez no generen números repetidos ni descuadres.
- **Cotizaciones y reservas guardan copia** de los datos del cliente y de los precios.
- **Anular antes que borrar** en documentos con pagos, para no perder historia.
- **Registro de auditoría** en caja, pagos y cambios de estado.

---

## 8. Desarrollo local en WSL

### Situación actual de tu equipo

| Elemento | Estado |
|---|---|
| Ubuntu en WSL 2 | 24.04 LTS |
| Docker | 29.10, con Compose 5.8 |
| Memoria asignada a WSL | 5,8 GB, con 3,2 GB disponibles al revisar |
| Puertos ocupados | 5173, 8000 y 15173, por tus otros proyectos |

No hace falta igualar la versión de Ubuntu con la EC2, porque la aplicación corre dentro del contenedor.

### Recomendaciones

- **Guardar el proyecto dentro de WSL**, por ejemplo en `~/proyectos/casamonarde`, y no en `/mnt/c`. Es bastante más rápido.
- **Usar el puerto 8010**, publicado solo en `127.0.0.1`, para no chocar con `areac-commerce`.
- Usar la **misma versión de PostgreSQL** que en la EC2.
- Trabajar con **datos ficticios**. No copiar la base real al equipo salvo para ensayar la migración.

### Dos modos de trabajo

| Modo | Para qué | Dirección |
|---|---|---|
| **Desarrollo** | Programar, con recarga automática | `http://localhost:8010/` |
| **Preview** | Probar la imagen final con Caddy y subruta antes de publicar | `https://localhost:8443/sistemas/casamonarde/` |

**Nada se publica en la EC2 sin pasar antes por preview.** Es donde aparecen los enlaces escritos a mano y los estáticos faltantes. En preview, los orígenes permitidos deben incluir el puerto 8443.

### Compose de desarrollo

```yaml
name: casamonarde

services:
  app:
    build: .
    command: python manage.py runserver 0.0.0.0:8000
    env_file: .env
    ports: ["127.0.0.1:8010:8000"]
    volumes: ["./src:/app"]
    depends_on:
      db: { condition: service_healthy }

  db:
    image: postgres:18
    environment:
      POSTGRES_DB: casamonarde
      POSTGRES_USER: casamonarde
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes: ["pgdata:/var/lib/postgresql"]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U casamonarde"]
      interval: 5s
      retries: 10

volumes:
  pgdata:
```

Desde PostgreSQL 18, la imagen oficial usa `/var/lib/postgresql` como punto de montaje, y no `/var/lib/postgresql/data`.

---

## 9. Preparación de la EC2

Se hace una vez, en la fase 1.

### En AWS

- [ ] Elegir región. Chile (`sa-west-1`) abrió en diciembre de 2026; confirmar que ofrezca t3.small. La alternativa es São Paulo.
- [ ] Crear la t3.small con Ubuntu 26.04 LTS y disco gp3 cifrado de 30 GB.
- [ ] Asociar una **Elastic IP antes de pedir el certificado**.
- [ ] Exigir IMDSv2 y activar la protección contra eliminación.
- [ ] Asignar un rol IAM con lo mínimo: Session Manager y escritura en el bucket de respaldos.
- [ ] Crear una alarma de presupuesto.

### Firewall (Security Group)

| Puerto | Etapa por IP | Producción |
|---|---|---|
| 80 | Todo internet | Todo internet |
| 443 | **Solo tu IP** | Todo internet |
| 22 (SSH) | Cerrado. Se entra con Session Manager | Cerrado |
| 5432 | Cerrado | Cerrado |

Si prefieres SSH, ábrelo solo a tu IP y con llave.

### En el servidor

- [ ] Instalar Docker desde su repositorio oficial.
- [ ] Crear 2 GB de swap.
- [ ] Activar las actualizaciones de seguridad automáticas.
- [ ] Limitar el tamaño de los registros de Docker (10 MB y 3 archivos por contenedor).
- [ ] Crear `/srv/plataforma` y `/srv/apps/casamonarde`, con los `.env` en permisos `600`.
- [ ] Generar claves nuevas y distintas a las locales.

---

## 10. Procedimiento de despliegue

La imagen **se construye fuera de la EC2**, porque compilar ahí puede agotar la memoria.

```mermaid
flowchart LR
    A[Cambio en local] --> B[Pruebas y preview]
    B --> C[GitHub Actions: pruebas e imagen]
    C --> D[Registro privado de imágenes]
    D --> E[Despliegue manual en la EC2]
    E --> F[Verificación]
```

Se propone GitHub Actions con su registro privado (GHCR). **La publicación en la EC2 se lanza a mano**, que es lo que permite avanzar de forma controlada.

### Pasos de cada publicación

1. Etiquetar la versión, por ejemplo `v0.1.0`.
2. Respaldar la base.
3. Descargar la imagen de esa versión.
4. Aplicar las migraciones de base de datos.
5. Reiniciar la aplicación y esperar el chequeo de salud.
6. Revisar portada, ingreso y la función publicada.
7. Anotar versión, fecha y resultado.

### Volver atrás

- **Aplicación:** levantar la etiqueta anterior.
- **Base de datos:** las migraciones deben ser compatibles con la versión anterior. Para eliminar una columna se usan dos publicaciones: primero se deja de usar y luego se borra.
- **Último recurso:** restaurar el respaldo del paso 2, asumiendo la pérdida de lo ingresado después.

El chequeo de salud (`/salud/`) responde dentro del contenedor sin pasar por la redirección a HTTPS. Después de publicar, `scripts/revisar_publicacion.py` revisa desde afuera la portada, el ingreso, los enlaces y las cookies.

---

## 11. Fases

Cada fase termina publicada en la EC2 y aprobada por ti antes de seguir.

| Fase | Resultado visible | Requerimientos |
|---|---|---|
| **0. Base local** | Proyecto funcionando en desarrollo y preview | Ninguno del inventario |
| **1. EC2 y acceso** | Portada provisoria y panel con tu ingreso | RF-SEG-01 a 05, RF-PAN-04 |
| **2. Datos maestros** | Usuarios, catálogo, artículos, clientes y contenido | RF-SEG-06 a 08, RF-PAN-05 a 07, RF-CAT-01 a 05, RF-BOD-01 a 04, RF-CLI-01 a 02, RF-CON-01 a 05 |
| **3. Sitio y cotizaciones** | Web completa y cotizaciones con PDF, sin pagos | RF-WEB-01 a 07, RF-WEB-10 a 14, RF-WEB-20 a 30, RF-WEB-40 a 41, RF-COT-01 a 03, RF-COT-05 a 09, RF-COT-12 a 13, RF-COT-15 a 16, RF-PAN-03, RF-CLI-04 |
| **4. Caja y reservas** | Turnos, pagos, agenda, disponibilidad y guía de despacho | RF-CAJ-01 a 06, RF-COT-04, RF-COT-10 a 11, RF-COT-14, RF-RES-01 a 06, RF-RES-10 a 18, RF-PAN-01 a 02, RF-CLI-03 |
| **5. Devoluciones y bodega** | Mermas, reposición, cierre e inventarios | RF-RES-20 a 25, RF-BOD-10 a 14, RF-BOD-20 a 22 |
| **6. Ventas, egresos y arqueo** | Ciclo de dinero completo | RF-VEN-01 a 09, RF-EGR-01 a 08, RF-CAJ-07 a 10 |
| **7. Producción** | Datos migrados y dominio propio | Sección 12 |

La caja entra en la fase 4 porque ningún pago de reserva se puede registrar sin un turno abierto (RN-10).

### Decisiones de negocio que condicionan cada fase

| Antes de la fase | Resolver |
|---|---|
| 2 | D-02 (servicios), D-08 (sucursales), D-09 (perfiles) |
| 3 | D-03 (duración), D-04 (descuentos), D-10 (disponibilidad en la web), D-11 (datos obligatorios), D-12 (envío del PDF) |
| 4 | D-07 (reservar sin stock), D-14 (garantías) |
| 5 | D-01 (recargo por atraso) |
| 6 | D-05 y D-06 (ventas), D-13 (documentos electrónicos), D-16 (tipos de gasto) |
| 7 | D-15 (reportes necesarios para partir) |

**Las fases 0 y 1 no dependen de ninguna decisión pendiente.** Se pueden iniciar de inmediato.

### Detalle de la fase 0

- [x] Repositorio, Dockerfile y los dos modos de Compose.
- [x] Configuración por variables, según la sección 4.
- [x] Modelo de usuario propio, ingreso, segundo factor y bloqueo por intentos.
- [x] Portada provisoria y panel vacío con menú.
- [x] Pruebas automáticas del ingreso y de los permisos.
- [x] Mismo resultado en desarrollo y en preview con subruta.

### Detalle de la fase 1

- [ ] EC2 preparada según la sección 9.
- [ ] Certificado válido sobre la IP **y al menos una renovación automática comprobada**.
- [ ] Cuenta de administración creada en el servidor.
- [ ] Criterios de aceptación de la sección 6 cumplidos.
- [ ] Respaldo automático y una restauración de prueba.
- [ ] Un ensayo de vuelta a la versión anterior.
- [ ] Consumo real de memoria anotado.

---

## 12. Migración de datos y salida a producción

### Migración

El traspaso de MySQL a PostgreSQL se hace con **comandos propios y repetibles**, que leen la base antigua y validan cada registro. No conviene una conversión automática, porque el modelo cambia.

- Catálogo, artículos y clientes se cargan primero, en la fase 2.
- Los movimientos se ensayan en las fases 4 a 6 y se cargan completos en la fase 7.
- **Los usuarios y contraseñas no se migran.**
- Cada carga termina con una comparación: cantidad de registros, totales por año, stock por artículo y saldos pendientes.
- Los pagos antiguos sin reserva asociada se conservan como históricos.

**Datos personales:** no se cargan clientes reales en la EC2 hasta que la fase 1 esté aprobada, con el firewall restringido, cifrado y respaldos funcionando. Chile tiene una nueva ley de protección de datos (Ley 21.719) y conviene confirmar con asesoría legal su vigencia y qué exige a la empresa.

### Marcha blanca

1. Ensayar la migración completa y medir cuánto demora.
2. Usar el sistema nuevo en paralelo durante algunos días, comparando arqueos y disponibilidad.
3. Corregir y repetir el ensayo.

### Cambio de dominio

- [ ] **Confirmar dónde están el DNS y las casillas de correo de `casamonarde.cl`.** Si dependen de Sentora, hay que trasladarlos antes de apagarlo.
- [ ] Verificar el dominio en Amazon SES y salir de su modo de pruebas, que limita los destinatarios.
- [ ] Bajar el TTL del DNS a 5 minutos, al menos un día antes.
- [ ] Elegir una fecha sin despachos ni devoluciones, con la caja cerrada.
- [ ] Dejar el sistema antiguo **sin ingreso de datos** y hacer la carga final.
- [ ] Cambiar las variables de la sección 4 y el Caddyfile.
- [ ] Abrir el puerto 443 y apuntar el DNS a la Elastic IP.
- [ ] Verificar certificado, cotización web, correo, ingreso y PDF.
- [ ] Redirigir las direcciones antiguas, como `/publico/producto/{id}`, a las nuevas.

Al abrir el 443 a todos, el panel deja de estar protegido por el firewall. **Ese día conviene decidir** si el panel queda limitado a las IP del local o si basta con el segundo factor.

**Vuelta atrás:** mientras no se ingresen operaciones reales, basta con devolver el DNS. Después hay que traspasar lo nuevo, por lo que conviene decidir el mismo día. Mantener Sentora apagado pero disponible durante 30 días.

---

## 13. Respaldos y monitoreo

| Qué | Cómo | Frecuencia |
|---|---|---|
| Base de cada cliente | `pg_dump` cifrado a S3 | Diario y antes de cada publicación |
| Imágenes del catálogo | Copia a S3 | Diario |
| Disco completo | Snapshot de EBS | Semanal |
| Prueba de restauración | En el equipo local | Mensual y al cerrar cada fase |

Retención sugerida: 14 diarios, 8 semanales y 12 mensuales. El rol del servidor puede escribir respaldos, pero no borrarlos.

**Alertas mínimas:** sitio caído, disco sobre 80 %, memoria baja, créditos de CPU agotándose, respaldo fallido y certificado con menos de 3 días de vigencia.

---

## 14. Riesgos y puntos por validar

| Riesgo | Mitigación |
|---|---|
| El certificado de la IP dura 6 días y puede fallar la renovación | Alerta de vencimiento y alternativa `tls internal` |
| Memoria insuficiente | Límites, medición por fase y paso a t3.medium |
| Todos los clientes caen si cae la instancia | Respaldos probados, y sistemas críticos de terceros en otra instancia |
| Uso sostenido de CPU con costo adicional | Alerta de créditos. La base es 20 % por vCPU |
| Tu IP cambia y pierdes el acceso | Actualizar la regla en AWS. Session Manager no depende de ella |
| Decisiones de negocio sin resolver | Tabla de la sección 11 |

### Aún no probado

- El certificado real sobre IP. La subruta con Caddy 2.11.9 sí está probada en local. Hay un caso reportado de fallas con Caddy 2.10.0, por eso se pide 2.11 o superior.
- La disponibilidad de t3.small en la región de Chile.
- El consumo de memoria con uso real. En reposo, en local, se midieron 112 MB para la aplicación, 45 MB para PostgreSQL y 61 MB para Caddy.
- Que el historial de accesos registre la IP de cada visita. En local aparece la IP interna de Docker.

---

## 15. Lo que se necesita para partir

**Para la fase 0:** nada adicional. Basta con tu equipo.

**Para la fase 1:**

1. Cuenta de AWS con permisos para crear la instancia, la Elastic IP, el rol y el bucket.
2. Región elegida.
3. Cuenta de GitHub para el repositorio privado y las imágenes.
4. Tu IP pública, para la regla del firewall.
5. Un correo de contacto para los certificados.
6. Una aplicación de códigos en tu teléfono, para el segundo factor.

### Referencias

- [Certificados para IP de Let's Encrypt](https://letsencrypt.org/2026/01/15/6day-and-ip-general-availability)
- [Opciones TLS de Caddy](https://caddyserver.com/docs/caddyfile/directives/tls) y [`handle_path`](https://caddyserver.com/docs/caddyfile/directives/handle_path)
- [Falla reportada con certificados de IP en Caddy](https://github.com/caddyserver/caddy/issues/7399)
- [Versiones de Django](https://www.djangoproject.com/download/) y [de PostgreSQL](https://www.postgresql.org/support/versioning)
- [Docker en Ubuntu](https://docs.docker.com/engine/install/ubuntu/) y [Docker con firewalls](https://docs.docker.com/engine/network/packet-filtering-firewalls/)
- [Puerto 25 en EC2](https://repost.aws/knowledge-center/ec2-port-25-throttle)
- [Región de AWS en Chile](https://aws.amazon.com/blogs/infrastructure-sustainability/now-open-aws-south-america-chile-region/)
- [Ley 21.719, ficha de la BCN](https://www.bcn.cl/balance-legislativo/detalle/ficha_LEY_21719_2024-12-13)
