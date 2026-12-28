# Casa Monarde: inventario funcional del sistema actual

**Propósito:** servir de base de funcionalidades y requerimientos funcionales para el nuevo sistema.
**Alcance:** sitio web público y panel de administración.
**Fecha del análisis:** 27-12-2026.

Este documento describe **qué hace el sistema y con qué reglas**. No es un listado de errores ni de deuda técnica. Lo que está en el código pero no se usa aparece aparte, en la [sección 9](#9-funcionalidades-que-no-se-usan), para no migrarlo por inercia.

## Contenido

1. [Resumen](#1-resumen)
2. [Conceptos del negocio](#2-conceptos-del-negocio)
3. [Usuarios y permisos](#3-usuarios-y-permisos)
4. [Proceso principal: de la cotización a la devolución](#4-proceso-principal-de-la-cotización-a-la-devolución)
5. [Sitio web público](#5-sitio-web-público)
6. [Panel de administración](#6-panel-de-administración)
7. [Reglas de negocio y cálculos](#7-reglas-de-negocio-y-cálculos)
8. [Documentos, correos e información a conservar](#8-documentos-correos-e-información-a-conservar)
9. [Funcionalidades que no se usan](#9-funcionalidades-que-no-se-usan)
10. [Decisiones por confirmar con el negocio](#10-decisiones-por-confirmar-con-el-negocio)
11. [Anexos](#11-anexos)

### Fuentes y forma de leer los requerimientos

Se revisaron los controladores, librerías, modelos, vistas y JavaScript de la aplicación, la estructura de la base de datos (`monardetemp_db.sql`) y el manual de usuario enlazado desde el panel (`ayuda/manual_sistema_monarde.pdf`).

Para distinguir lo que se usa de lo que solo existe, también se hicieron **conteos agregados** sobre `monardetemp_db_datos.sql`, con datos hasta el 04-12-2026. No se incluye ningún dato personal.

Cada requerimiento tiene un código `RF-MÓDULO-nn`. Las reglas de cálculo se citan como `RN-nn` y están en la sección 7. Las decisiones pendientes se citan como `D-nn` y están en la sección 10.

---

## 1. Resumen

Casa Monarde **arrienda** vajilla, cristalería, cuchillería, mantelería, mobiliario y artículos para eventos. El sistema cubre:

- **Sitio web:** catálogo público donde el visitante arma una lista de productos y **solicita una cotización**. No hay pago ni compra en línea.
- **Panel:** cotizaciones, reservas con calendario, control de disponibilidad, despacho, devolución con cobro de mermas, caja por turnos, ventas directas, egresos, bodega, clientes y contenido del sitio.

### Uso real por módulo

| Módulo | Registros en la base | Lectura |
|---|---|---|
| Cotizaciones | 7.397 desde enero de 2023 | Uso intensivo, entre 1.550 y 2.060 al año. El 68 % terminó en reserva. |
| Reservas | 5.115 desde enero de 2023 | **Núcleo del sistema**. 13 líneas por reserva en promedio. |
| Pagos de reservas | 13.960 | El 54 % es depósito o transferencia. |
| Caja | 2.838 turnos desde 2016 | Uso diario. Casi siempre un turno por día. |
| Arqueo con desglose de billetes | 1.879 | Se usa en dos de cada tres turnos. |
| Ventas directas | 4.200 desde 2016 | Uso habitual, con 1.085 en 2026. |
| Egresos | 3.118 desde 2016 | Uso habitual, casi todo gastos generales y no mercadería. |
| Mermas | 15.524 | Uso intensivo. El 85 % nace de una reserva. |
| Inventarios | 1.917 tomas | Uso habitual, normalmente por grupos de artículos. |
| Clientes | 6.729 | El 86 % de las cotizaciones está asociado a un cliente registrado. |
| Catálogo y bodega | 398 productos y 368 artículos | 378 productos publicados en la web. |

### Hallazgos que conviene considerar en el diseño

1. **Los servicios se manejan como productos.** Traslados (50 productos, uno por comuna o zona), lavado y embalaje están en el catálogo como un producto más. El 59 % de las reservas incluye un traslado.
2. **Los descuentos se registran como líneas de precio negativo.** Hay 379 líneas así en las reservas. El campo "Descuento" solo se usó en 5 reservas.
3. **El recargo automático por atraso nunca ha quedado registrado.** Ninguna de las 5.115 reservas tiene un monto por atraso (ver D-01).
4. **Hay una sola sucursal.** El sistema admite varios locales, pero solo existe uno (ver D-08).

---

## 2. Conceptos del negocio

| Concepto | Significado |
|---|---|
| **Producto (catálogo)** | Lo que ve y arrienda el cliente, con nombre comercial. Tiene **precio de arriendo** y **precio de venta o reposición**. Ejemplo: "Copa Aperitivo". |
| **Artículo (bodega)** | El objeto físico, con el nombre con que se compró o se usa internamente. Tiene stock, merma y **costo**. Ejemplo: "Copa Aperitivo Modelo Liberty". |
| **Asociación** | Cada artículo de bodega se asocia a un producto del catálogo. Un producto puede tener varios artículos, y su stock es la suma de ellos. |
| **Cotización** | Propuesta con fechas, productos, precios y garantía. No compromete stock. |
| **Reserva** | Arriendo agendado. Siempre nace de una cotización y compromete stock en sus fechas. |
| **Adicional** | Producto agregado a una reserva después de creada. |
| **Merma** | Unidad perdida o rota, por un cliente o internamente. |
| **Reposición** | Cobro al cliente por las unidades mermadas. |
| **Pendiente de devolución** | Unidades que el cliente todavía no regresa. |
| **Garantía** | Respaldo que deja el cliente: efectivo, cheque o depósito. No es un pago del arriendo. |
| **Turno de caja** | Período entre la apertura y el cierre de la caja, a nombre de un usuario. |
| **Arqueo** | Cuadratura de ingresos, egresos y efectivo de un turno. |

---

## 3. Usuarios y permisos

### Actores

- **Visitante web:** consulta el catálogo, solicita cotizaciones y envía mensajes de contacto. No tiene cuenta.
- **Usuario del panel:** personal de la empresa, con acceso por módulos.

### Módulos con permiso propio

| Código | Módulo | Código | Módulo |
|---|---|---|---|
| 001 | Caja | 007 | Bodega |
| 002 | Cotización | 009 | Clientes |
| 003 | Agenda / Reservas | 010 | Datos Empresa |
| 004 | Catálogo | 011 | Administradores |
| 005 | Ventas | 012 | Banner Web |
| 006 | Egresos | Todos | Acceso completo |

El código 008 (Estadísticas) está reservado, pero el módulo no existe.

Los tres usuarios actuales tienen acceso "Todos", así que hoy los permisos por módulo no se aprovechan (ver D-09).

### Requerimientos

| Código | Requerimiento |
|---|---|
| RF-SEG-01 | Ingresar al panel con usuario, contraseña y local. |
| RF-SEG-02 | Registrar la fecha del último acceso de cada usuario. |
| RF-SEG-03 | Mostrar en el menú solo los módulos permitidos. |
| RF-SEG-04 | Impedir el acceso directo a un módulo sin permiso, avisando y volviendo al inicio. |
| RF-SEG-05 | Cerrar sesión manualmente y verificar que la sesión siga vigente. |
| RF-SEG-06 | Listar usuarios con nombre, usuario, correo, módulos y último acceso. |
| RF-SEG-07 | Crear y editar usuarios: nombre, usuario, contraseña, correo opcional y módulos. |
| RF-SEG-08 | Eliminar usuarios con confirmación previa. |

---

## 4. Proceso principal: de la cotización a la devolución

```mermaid
flowchart TD
    A[Solicitud desde la web] --> C[Cotización]
    B[Ingreso manual en el panel] --> C
    C --> D{¿Se reserva?}
    D -- No --> E[Queda en el historial]
    D -- Sí, con o sin abono --> F[Reserva Confirmada]
    F --> G[Despacho con guía: En Curso]
    G --> H[Devolución y revisión]
    H --> I{¿Mermas, pendientes o saldo?}
    I -- No --> J[Finalizada]
    I -- Sí --> K[Finalizada - Pagos Pendientes]
    K -- Regulariza y paga --> J
    F -- No se realiza --> L[Anulada]
```

### Estados de la cotización

| Estado | Significado | Cómo se asigna |
|---|---|---|
| Pendiente Web | Llegó desde el sitio y nadie la ha respondido | Automático |
| Por Entregar | En preparación | Manual |
| Entregada | Cotización emitida. Es el estado inicial de las creadas en el panel | Automático o manual |
| Reserva Generada | Tiene una reserva asociada | Automático |
| Anulada | Descartada | Manual |

### Estados de la reserva

| Estado | Significado | ¿Ocupa stock? | Color en calendario |
|---|---|---|---|
| Confirmada | Agendada, sin despachar | Sí | Verde |
| En Curso | Artículos despachados | Sí | Celeste |
| Finalizada - Pagos Pendientes | Terminó, con saldo o artículos por regularizar | No | Naranja oscuro |
| Finalizada | Terminada y pagada | No | Naranja |
| Anulada | No se realizó | No | No aplica |

### Estados de cada línea de la reserva

| Estado | Significado |
|---|---|
| Pendiente | Estado inicial, sin pago completo |
| Pagado | Línea pagada y sin observaciones |
| Adicional | Agregada después de crear la reserva |
| Pend. Devol. | Faltan unidades que el cliente devolverá más adelante |
| Merma | Hay unidades perdidas o rotas que se cobran |

---

## 5. Sitio web público

### 5.1 Navegación y contenido

| Código | Requerimiento |
|---|---|
| RF-WEB-01 | Portada con banner rotativo, menú de categorías y una selección aleatoria de 9 productos. |
| RF-WEB-02 | Cada banner puede tener un enlace y respeta el orden definido en el panel. |
| RF-WEB-03 | Menú con Inicio, Catálogo (desplegable por categorías) y Contacto. Queda visible al desplazarse. |
| RF-WEB-04 | Buscador de productos por nombre, disponible en todas las páginas. |
| RF-WEB-05 | Pie de página con enlaces informativos, datos de contacto y redes sociales, tomados del panel. |
| RF-WEB-06 | Páginas informativas: Condiciones de Uso y Privacidad, Acerca de, Mapa del sitio y Ubicación con mapa. |
| RF-WEB-07 | Diseño adaptable a celular y tablet. |

### 5.2 Catálogo

| Código | Requerimiento |
|---|---|
| RF-WEB-10 | Listar los productos publicados que tengan imagen, de 12 por página y con los más nuevos primero. |
| RF-WEB-11 | Filtrar por categoría, en orden alfabético y con paginación. |
| RF-WEB-12 | Mostrar la cantidad total de resultados encontrados. |
| RF-WEB-13 | Ficha de producto: nombre, imagen ampliable, precio de arriendo, descripción, categoría y 3 productos relacionados. |
| RF-WEB-14 | El precio se muestra **solo en la ficha**, no en los listados. |

### 5.3 Solicitud de cotización

| Código | Requerimiento |
|---|---|
| RF-WEB-20 | Agregar productos a la lista desde el listado o la ficha, indicando la cantidad. |
| RF-WEB-21 | Validar que la cantidad sea un número mayor que cero. |
| RF-WEB-22 | Mostrar en todo momento cuántos productos hay en la lista y un resumen desplegable. |
| RF-WEB-23 | Revisar la lista, cambiar cantidades y eliminar productos. |
| RF-WEB-24 | Indicar fecha de inicio y fecha de devolución. |
| RF-WEB-25 | Ingresar los datos del cliente: RUT, nombre, apellidos, dirección, teléfono, ciudad o comuna (lista) y correo. |
| RF-WEB-26 | Validar nombre, dirección, ciudad y correo (obligatorio y con formato válido). El teléfono debe ser numérico, de al menos 6 dígitos. |
| RF-WEB-27 | Crear la cotización en estado "Pendiente Web", con número correlativo y los precios vigentes del catálogo. |
| RF-WEB-28 | Asociar la cotización al cliente registrado si el RUT ya existe. |
| RF-WEB-29 | Enviar al cliente una copia por correo con número, fechas, productos y datos. |
| RF-WEB-30 | Avisar al personal en el panel (RF-PAN-03), vaciar la lista y mostrar un mensaje de confirmación. |

El formulario marca con asterisco también RUT, apellidos y teléfono, aunque el sistema no los exige (ver D-11). El visitante **no ve disponibilidad de stock**: se revisa internamente al responder (ver D-10).

### 5.4 Contacto

| Código | Requerimiento |
|---|---|
| RF-WEB-40 | Formulario con nombre, apellido, teléfono, ciudad, correo y mensaje. Son obligatorios nombre, correo y mensaje. |
| RF-WEB-41 | Enviar el mensaje a la empresa y una copia al visitante, con confirmación en pantalla. |

---

## 6. Panel de administración

### 6.1 Inicio y elementos comunes

| Código | Requerimiento |
|---|---|
| RF-PAN-01 | Tablero con la cantidad de reservas En Curso, Confirmadas, Finalizadas y Finalizadas con Pagos Pendientes, más el calendario. |
| RF-PAN-02 | Indicador permanente de caja: cerrada, abierta por mí (turno y usuario) o abierta por otra persona. |
| RF-PAN-03 | Aviso de nuevas solicitudes web con cantidad y lista rápida. Se actualiza cada 20 segundos y enlaza a cada cotización. |
| RF-PAN-04 | Acceso al sitio público y al manual de usuario. |
| RF-PAN-05 | Ayuda contextual dentro de cada pantalla. |
| RF-PAN-06 | Listados con búsqueda rápida, orden por columna y paginación. |
| RF-PAN-07 | Pedir confirmación antes de eliminar cualquier registro. |

### 6.2 Caja

| Código | Requerimiento |
|---|---|
| RF-CAJ-01 | Abrir la caja con un monto inicial, a nombre del usuario. |
| RF-CAJ-02 | Corregir el monto inicial mientras la caja siga abierta. |
| RF-CAJ-03 | Cerrar la caja, registrando la hora y quién la cerró. |
| RF-CAJ-04 | Permitir varios turnos por día, numerados en orden de apertura. |
| RF-CAJ-05 | Avisar si quedó abierta una caja de otro día o de otra persona. |
| RF-CAJ-06 | Bloquear movimientos de dinero si la caja está cerrada o es de otro día (RN-10). |
| RF-CAJ-07 | Arqueo por fecha y turno, con el detalle de cada ingreso y egreso: documento, origen y forma de pago, y enlace al registro. |
| RF-CAJ-08 | Resumen del turno (RN-11): efectivo, débito, crédito, transferencia, cheque, egresos y saldos. |
| RF-CAJ-09 | Desglose del efectivo por denominación, de $20.000 a $1. Se ingresa el **monto total** de cada una, no la cantidad de billetes. |
| RF-CAJ-10 | Calcular la diferencia entre el efectivo contado y el esperado, y guardarla por turno. |

### 6.3 Cotizaciones

| Código | Requerimiento |
|---|---|
| RF-COT-01 | Crear una cotización con número correlativo automático y fechas de inicio y término. |
| RF-COT-02 | Buscar productos por nombre mientras se escribe y agregarlos como líneas. |
| RF-COT-03 | En cada línea: categoría, producto, comentario, cantidad, precio unitario **editable** y total. |
| RF-COT-04 | Comprobar la disponibilidad de cada producto **por día** del período. Es informativo y no impide cotizar. |
| RF-COT-05 | Aplicar un descuento en monto sobre el total. |
| RF-COT-06 | Indicar si lleva IVA y mostrar neto, IVA y total (RN-02). |
| RF-COT-07 | Buscar un cliente registrado por RUT y completar sus datos, o ingresarlos a mano. |
| RF-COT-08 | Registrar al cliente nuevo desde la misma cotización, de forma opcional. |
| RF-COT-09 | Registrar la garantía: monto y tipo (efectivo, cheque con banco y serie, o depósito). |
| RF-COT-10 | Registrar un pago total o un abono, combinando formas de pago, con documento y vuelto (RN-08). |
| RF-COT-11 | Guardar solo la cotización, o cotizar y reservar en un paso. **Si hay pago, la reserva es obligatoria.** |
| RF-COT-12 | Historial con filtro por fecha o completo, y total de los montos listados. |
| RF-COT-13 | Editar una cotización y cambiar su estado. |
| RF-COT-14 | Al editar, elegir entre guardar solo la cotización, generar la reserva o **actualizar la reserva asociada**. |
| RF-COT-15 | Generar la cotización en PDF para imprimir o enviar (sección 8.1). |
| RF-COT-16 | Eliminar una cotización. |

### 6.4 Agenda y reservas

#### Consulta

| Código | Requerimiento |
|---|---|
| RF-RES-01 | Calendario mensual, semanal y diario, con color por estado. |
| RF-RES-02 | Si un día tiene muchas reservas, mostrar algunas y un acceso "Ver más" con el resto. |
| RF-RES-03 | Resumen al hacer clic: fechas, cliente, garantía, productos y acceso a la reserva. |
| RF-RES-04 | **Alertar en el calendario las reservas con falta de stock** e indicar qué productos faltan. |
| RF-RES-05 | Listado con filtro por fecha o completo, y acciones de editar, eliminar y ver la guía. |
| RF-RES-06 | Consultar un producto en un rango de fechas: qué reservas lo ocupan, a qué clientes, cuánto está arrendado y cuánto queda. |

#### Gestión

| Código | Requerimiento |
|---|---|
| RF-RES-10 | Crear reservas solo a partir de una cotización, con número correlativo. |
| RF-RES-11 | Permitir cambiar el número de reserva a mano. La siguiente continúa desde ese número. |
| RF-RES-12 | Editar datos del cliente y garantía en la reserva. |
| RF-RES-13 | Modificar fechas y productos iniciales a través de la cotización de origen. |
| RF-RES-14 | Agregar productos adicionales, comprobando su disponibilidad. |
| RF-RES-15 | Cambiar el estado de la reserva respetando las reglas RN-09. |
| RF-RES-16 | Emitir la guía de despacho en PDF cuando la reserva está En Curso (sección 8.1). |
| RF-RES-17 | Mostrar los totales: arriendo inicial, adicional, reposición, atraso, IVA, total, pagado y por pagar (RN-06). |
| RF-RES-18 | Eliminar una reserva con sus líneas y pagos. La cotización vuelve a "Entregada". Las mermas se conservan y se eliminan aparte, en Bodega. |

#### Devolución y cierre

| Código | Requerimiento |
|---|---|
| RF-RES-20 | Registrar por línea las unidades mermadas y el estado. |
| RF-RES-21 | Al registrar una merma, elegir **qué artículo de bodega** la sufrió, entre los asociados al producto. |
| RF-RES-22 | Calcular la reposición (RN-04) y descontar las unidades de bodega, dejando la reserva como motivo. |
| RF-RES-23 | Marcar unidades pendientes de devolución y calcular el recargo por atraso (RN-05). |
| RF-RES-24 | Registrar el pago del saldo al finalizar, con forma de pago, documento y vuelto. |
| RF-RES-25 | Mantener la reserva en "Finalizada - Pagos Pendientes" hasta que se regularice por completo. |

### 6.5 Catálogo de productos

| Código | Requerimiento |
|---|---|
| RF-CAT-01 | Listar productos con imagen, código, nombre, stock calculado, precio de venta y precio de arriendo. |
| RF-CAT-02 | Crear y editar productos: categoría, nombre único, descripción, código interno, precio de arriendo, precio de venta y publicación. |
| RF-CAT-03 | Publicar o despublicar en la web. Un producto no publicado **sigue disponible para cotizar** en el panel. |
| RF-CAT-04 | Subir, cambiar y eliminar la imagen (JPG, PNG o GIF, hasta 10 MB). Se generan versiones grande y miniatura. |
| RF-CAT-05 | Eliminar productos. |

Se usa una sola imagen por producto. La base admite tres, pero ningún producto tiene más de una.

### 6.6 Bodega

#### Artículos y categorías

| Código | Requerimiento |
|---|---|
| RF-BOD-01 | Ver el stock actual: código, categoría, artículo, producto asociado, cantidad, merma, costo y valorización, con totales según el filtro aplicado. |
| RF-BOD-02 | Crear, editar y eliminar artículos: categoría, nombre, código, costo y producto asociado. |
| RF-BOD-03 | Señalar los artículos sin categoría o sin producto asociado. |
| RF-BOD-04 | Crear, editar y eliminar categorías, con nombre y posición. Son compartidas por el catálogo, la bodega y la web. |

#### Inventario físico

| Código | Requerimiento |
|---|---|
| RF-BOD-10 | Tomar inventario de todos los artículos o de una categoría, comparando stock del sistema y stock real. |
| RF-BOD-11 | Contar todas las unidades existentes, incluidas las arrendadas. Lo que queda en blanco no se modifica. |
| RF-BOD-12 | Al guardar, elegir entre **reemplazar el stock** o dejar la toma solo como informe. |
| RF-BOD-13 | Consultar inventarios anteriores con diferencias y su valor en costo. |
| RF-BOD-14 | Modificar y eliminar inventarios anteriores. |

#### Mermas

| Código | Requerimiento |
|---|---|
| RF-BOD-20 | Historial de mermas con fecha, artículo, producto, motivo, cantidad, costo unitario y total. |
| RF-BOD-21 | Registrar una merma interna: artículo, cantidad y motivo. No puede superar el stock. |
| RF-BOD-22 | Editar y eliminar mermas, ajustando el stock. |

### 6.7 Ventas directas

| Código | Requerimiento |
|---|---|
| RF-VEN-01 | Registrar la venta de artículos de bodega, con número correlativo y fecha. |
| RF-VEN-02 | Buscar artículos por nombre. La cantidad y el precio se ingresan en la línea. |
| RF-VEN-03 | Aplicar un descuento al total. |
| RF-VEN-04 | Al finalizar, registrar IVA, número de factura o boleta, estado, vendedor y formas de pago. |
| RF-VEN-05 | Exigir que lo pagado cubra el total, y calcular el vuelto. A diferencia de las reservas, no admite abonos. |
| RF-VEN-06 | Descontar el stock al vender y restaurarlo al eliminar la venta. |
| RF-VEN-07 | Historial por fecha o completo, con totales de IVA y de venta. |
| RF-VEN-08 | Ver el detalle de la venta: productos, descuento y desglose del pago. |
| RF-VEN-09 | Modificar una venta (ver D-05). |

Estados en uso: "Pagada Local" y "Anulada - Devuelta".

### 6.8 Egresos

| Código | Requerimiento |
|---|---|
| RF-EGR-01 | Registrar un egreso: fecha, documento (factura, boleta, sin documento u otro), número, proveedor y forma de pago. |
| RF-EGR-02 | Agregar líneas de **Mercadería** (artículos de bodega) u **Otro Gasto** (según tipo). |
| RF-EGR-03 | La mercadería aumenta el stock y actualiza el costo del artículo. |
| RF-EGR-04 | Aplicar descuento e IVA. Aquí los precios se ingresan **netos** (RN-03). |
| RF-EGR-05 | Permitir la carga de stock inicial sin salida de dinero, con un descuento igual al total. |
| RF-EGR-06 | Historial por fecha o completo, con totales. Editar y eliminar. |
| RF-EGR-07 | Administrar los tipos de gasto. |
| RF-EGR-08 | Administrar proveedores: nombre (obligatorio), dirección, teléfono, correo y sitio web. |

Formas de pago disponibles: efectivo, Transbank, cheque, crédito y pendiente.

### 6.9 Clientes

| Código | Requerimiento |
|---|---|
| RF-CLI-01 | Listar clientes con nombre, RUT, dirección, comuna, teléfonos y correo. |
| RF-CLI-02 | Crear, editar y eliminar clientes. |
| RF-CLI-03 | Ver el historial de reservas del cliente: fechas, número, documentos de pago, total y estado, con enlace a cada reserva. |
| RF-CLI-04 | Buscar clientes por RUT desde la cotización. |

### 6.10 Contenido del sitio y datos de la empresa

| Código | Requerimiento |
|---|---|
| RF-CON-01 | Administrar banners: imagen, enlace opcional y orden. Medida recomendada: 1600 × 350 px. |
| RF-CON-02 | Editar los datos de la empresa: nombre, dirección, teléfono, celular, correo, ciudad y formas de pago. |
| RF-CON-03 | Editar los enlaces a redes sociales. |
| RF-CON-04 | Definir la ubicación haciendo clic en un mapa. |
| RF-CON-05 | Editar los textos "Condiciones de Uso" y "Acerca de". |

---

## 7. Reglas de negocio y cálculos

**RN-01. Disponibilidad**

Se calcula para cada día del período, incluidos el primero y el último:

```
stock del producto = Σ (cantidad − merma) de sus artículos asociados
disponible del día = stock del producto − unidades en reservas Confirmada o En Curso que incluyan ese día
```

No se cuentan las líneas en "Pend. Devol." ni la propia reserva cuando se está editando.

**RN-02. IVA en arriendos y ventas**

Los precios incluyen IVA (19 %). `neto = total ÷ 1,19` e `IVA = total − neto`. Marcar o no el IVA cambia el desglose, no el total.

**RN-03. IVA en egresos**

Los precios se ingresan netos y el IVA **se suma**: `total = neto × 1,19`.

**RN-04. Reposición por merma**

`reposición = unidades mermadas × precio de venta del producto en el catálogo`. Si el producto no tiene precio de venta, el cobro es $0. El costo de bodega se usa solo para valorizar la pérdida interna.

**RN-05. Recargo por atraso**

Según el código, se aplica a las unidades en "Pend. Devol." desde el tercer día posterior a la fecha de término:

`recargo = 50 % del precio unitario × (días de atraso − 2) × unidades faltantes`

Hay tres versiones distintas de esta regla y ningún registro de su cobro (ver D-01).

**RN-06. Total de la reserva**

`total = arriendo inicial + adicionales + reposición + atraso` y `por pagar = total − pagado`

El IVA de los cargos posteriores se muestra por separado del IVA inicial.

**RN-07. Duración del arriendo**

El precio **no se multiplica por los días**: es un valor por el período. La mitad de las reservas dura 3 días entre inicio y término (ver D-03).

**RN-08. Pagos**

- Formas: efectivo, tarjeta de débito, tarjeta de crédito, depósito o transferencia, y cheque (con banco y serie).
- Se pueden combinar varias en un mismo pago.
- Documento: sin documento, factura o boleta, con su número. Se anota el número, no se emite el documento electrónico.
- El vuelto se registra como salida de efectivo.

**RN-09. Cambio de estado de una reserva**

- No puede quedar **Finalizada** si hay líneas en "Pend. Devol.".
- No puede quedar Confirmada, En Curso ni Anulada si hay líneas en "Pend. Devol." o "Merma".
- Para finalizar con saldo hay que registrar el pago, con la caja abierta.

**RN-10. Caja abierta**

Se exige una caja abierta **del día** para registrar pagos, ventas y egresos. Cada movimiento queda asociado a ese turno. Las cotizaciones y reservas sin pago se pueden hacer con la caja cerrada.

**RN-11. Cuadratura del turno**

```
saldo de efectivo  = caja inicial + ingresos en efectivo − vueltos − egresos en efectivo
diferencia         = efectivo contado − saldo de efectivo
saldo total del día = todos los ingresos − todos los egresos (sin la caja inicial)
```

**RN-12. Numeración**

Cotizaciones, reservas y ventas tienen correlativos independientes. Cada número nuevo es el mayor existente más uno.

---

## 8. Documentos, correos e información a conservar

### 8.1 Documentos PDF

| Documento | Contenido |
|---|---|
| **Cotización** | Número, fecha, cliente, período, garantía, líneas, total y condiciones: recargo por atraso, revisión de la mercadería antes de salir, sin cambios ni anulación una vez reservado, y pago de roturas al devolver. |
| **Guía de despacho** | Ciudad y fecha, número de reserva, período, garantía, cliente, líneas, reposición, atraso, total y espacio para nombre, RUT y firma. |

### 8.2 Correos y avisos

| Evento | Destinatario |
|---|---|
| Solicitud de cotización web | Cliente, con copia de su solicitud |
| Mensaje de contacto | Empresa y visitante |
| Nueva solicitud web | Personal, mediante aviso en el panel (no por correo) |

El PDF de la cotización no se envía desde el sistema: se descarga y se manda por fuera (ver D-12).

### 8.3 Información a conservar

| Entidad | Datos principales | Relaciones |
|---|---|---|
| Cliente | RUT, nombre, apellidos, contacto, dirección, comuna | Tiene cotizaciones y reservas |
| Categoría | Nombre, orden | Agrupa productos y artículos |
| Producto | Nombre, descripción, código, precios, imagen, publicado | Tiene artículos asociados |
| Artículo de bodega | Nombre, código, costo, cantidad, merma | Pertenece a un producto |
| Cotización y líneas | Número, fechas, cliente, totales, garantía, estado | Origina una reserva |
| Reserva y líneas | Número, fechas, cliente, totales por concepto, garantía, estado | Tiene pagos y mermas |
| Pago de reserva | Forma, monto, fecha, documento, nota | Pertenece a una reserva y a un turno |
| Venta, líneas y pagos | Número, fecha, documento, vendedor, estado | Pertenece a un turno |
| Egreso y líneas | Fecha, documento, proveedor, pago, totales | Pertenece a un turno |
| Turno de caja y desglose | Apertura, cierre, usuarios, montos, diferencia | Agrupa los movimientos |
| Merma | Artículo, cantidad, costo, motivo, fecha, origen | Puede venir de una reserva |
| Inventario | Fecha, stock del sistema, stock real, diferencia | Por artículo |
| Proveedor y tipo de gasto | Datos maestros | Usados en egresos |
| Usuario | Nombre, usuario, correo, módulos, último acceso | Abre turnos y vende |
| Contenido web | Banners, datos de la empresa, textos | No aplica |

Las cotizaciones y reservas **guardan su propia copia** de los datos del cliente y de los precios. Así, un cambio posterior en el catálogo o en el cliente no altera documentos ya emitidos. Conviene mantener ese comportamiento.

### 8.4 Observaciones para la migración de datos

- Las cotizaciones y reservas disponibles comienzan en **enero de 2023**. Caja, ventas y egresos vienen desde 2016.
- Hay pagos de reservas desde 2017 cuya reserva ya no está en la base. Se necesitan para reproducir los arqueos antiguos.
- 5.392 líneas de reserva apuntan a productos que ya no existen, pero conservan el nombre y el precio.

---

## 9. Funcionalidades que no se usan

Están en el código o en la base, pero no tienen acceso desde el menú, están incompletas o no tienen datos. Muchas vienen de una plantilla anterior de restaurante o tienda en línea. **Se recomienda no migrarlas**, salvo decisión expresa.

| Funcionalidad | Evidencia |
|---|---|
| Registro e inicio de sesión de clientes en la web | La tabla de clientes no guarda contraseña |
| Compra en línea y pedidos web | La tabla de pedidos web nunca recibió registros |
| Chat de pedidos y promociones web | Faltan las tablas del chat. No hay promociones en el catálogo |
| Despacho a domicilio, mesas y zonas de reparto | Todas las ventas son locales |
| Correo masivo (mailing) | Hay pantallas, pero no la lógica que las atienda |
| Estadísticas | Menú desactivado y módulo inexistente |
| Balance General mensual | Menú desactivado. Queda una pantalla sin lógica |
| Impresión de tickets y del balance de caja | Desactivada |
| Subcategorías, ingredientes y atributos de producto | Sin pantallas activas |
| Varias imágenes por producto | Ningún producto las usa |
| Stock mínimo | Existe el parámetro, pero nada lo consulta |
| Limpieza total de cotizaciones y reservas | Utilidad interna de mantención, sin acceso en el menú |
| Comentarios por línea en reservas | Existe y funciona, pero solo 9 de 66.593 líneas lo usan |

---

## 10. Decisiones por confirmar con el negocio

El sistema actual es ambiguo en estos puntos, o la práctica difiere de lo programado. Conviene resolverlos **antes** de cerrar los requerimientos.

| N.º | Tema | Qué se observa | Pregunta |
|---|---|---|---|
| **D-01** | Recargo por atraso | El PDF dice 100 % por día. El manual dice 50 % por día desde el segundo día. El código aplica 50 % desde el tercero. Nunca se ha registrado un cobro. | ¿Cuál es la regla real? ¿Se cobra? ¿Cómo? |
| **D-02** | Servicios | Traslado, lavado y embalaje se manejan como productos. | ¿Crear un tipo "servicio", sin stock, y una tabla de tarifas de traslado por comuna? |
| **D-03** | Duración | El precio no depende de los días. En el catálogo existe un producto "Días de arriendo al 50 %". | ¿Cuántos días cubre el precio base y cómo se cobran los extras? |
| **D-04** | Descuentos | Se usan líneas negativas, muchas de "Descuento Institución" al 8 % o 10 %. | ¿Incorporar descuentos por porcentaje y por tipo de cliente? |
| **D-05** | Editar ventas | El manual y el menú lo ofrecen, pero en el código entregado falta la pantalla. | ¿Se necesita, o basta con anular y rehacer? |
| **D-06** | Precio en ventas directas | El manual dice que se toma del catálogo. Hoy ningún artículo tiene precio cargado y se escribe a mano. | ¿Proponer automáticamente el precio de venta del catálogo? |
| **D-07** | Reservar sin stock | El sistema avisa, pero permite reservar. | ¿Mantener el aviso, o bloquear con autorización? |
| **D-08** | Sucursales | Existe la estructura para varias, con una sola en uso. | ¿Se prevé abrir otra? |
| **D-09** | Permisos | Todos los usuarios tienen acceso total. | ¿Se necesitan perfiles, por ejemplo ventas, bodega y administración? |
| **D-10** | Disponibilidad en la web | El visitante no la ve. | ¿Mostrarla, o seguir revisándola internamente? |
| **D-11** | Datos obligatorios en la web | El formulario indica más campos obligatorios de los que valida. | ¿Cuáles deben serlo? ¿Se valida el RUT? |
| **D-12** | Envío de cotizaciones | El PDF se envía por fuera del sistema. | ¿Enviarlo por correo o WhatsApp desde el panel? |
| **D-13** | Boleta y factura electrónica | Solo se anota el número. | ¿Integrar la emisión con el SII? |
| **D-14** | Garantías | Se registran, pero no su devolución. | ¿Controlar la entrega y devolución de cheques y depósitos? |
| **D-15** | Reportes | No existe ninguno, aunque hubo intención de tenerlos. | ¿Qué informes se necesitan? Por ejemplo: ingresos por mes o productos más arrendados. |
| **D-16** | Tipos de gasto | Hay 169, y muchos son gastos puntuales. | ¿Ordenarlos en una lista más corta antes de migrar? |

---

## 11. Anexos

### Anexo A. Distribución de datos de referencia

| Dato | Distribución |
|---|---|
| Estado de cotizaciones | Reserva Generada 5.055, Entregada 2.162, Anulada 152, Por Entregar 26, Pendiente Web 2 |
| Estado de reservas | Finalizada 4.852, Finalizada - Pagos Pendientes 93, Anulada 64, Confirmada 61, En Curso 45 |
| Tipo de garantía en reservas | Cheque 3.686, Depósito 1.084, Efectivo 334, sin dato 11 |
| Reservas con cobro de reposición | 2.090 de 5.115 (41 %) |
| Reservas con adicionales | 668 de 5.115 (13 %) |
| Forma de pago en reservas | Transferencia 7.602, Débito 2.832, Efectivo 2.345, Crédito 740, Cheque 262, además de 179 registros de vuelto |
| Documento en pagos de reservas | Factura 6.860, Boleta 4.112, Sin documento 2.988 |
| Días entre inicio y término | 3 días: 2.627. 1 día: 1.286. 4 días: 606. 2 días: 340. Otros: 256 |
| Forma de pago en egresos | Efectivo 2.842, Transbank 272, otros 4 |
| Líneas de egresos | Otro Gasto 3.065, Mercadería 75 |

Las cifras de cotizaciones y reservas corresponden al período de enero de 2023 a diciembre de 2026. Las de pagos incluyen registros desde 2017, y las de egresos desde 2016.

### Anexo B. Correspondencia con el sistema actual

| Módulo de este documento | Controlador | Tablas principales |
|---|---|---|
| Sitio web (5) | `publico` | `productos`, `categorias`, `banner`, `cotizaciones`, `detalle_cotizacion`, `datos_tienda`, `acercade`, `condiciones_uso` |
| Acceso e inicio (3, 6.1) | `panel` | `admin`, `locales`, `reservas`, `cotizaciones` |
| Usuarios (3) | `administrador` | `admin` |
| Caja (6.2) | `caja` | `caja_loc1`, `monedero` |
| Cotizaciones (6.3) | `cotizacion` | `cotizaciones`, `detalle_cotizacion` |
| Reservas (6.4) | `reservas` | `reservas`, `detalle_reserva`, `detalle_pago_res_loc1` |
| Catálogo (6.5) | `catalogo` | `productos` |
| Bodega (6.6) | `bodega` | `articulos_bodega`, `categorias`, `inventario_loc1`, `mermas` |
| Ventas (6.7) | `venta` | `ordenes_loc1`, `pedidos_loc1`, `detalle_pago_pd_loc1` |
| Egresos (6.8) | `egresos` | `compras_loc1`, `detalle_compra_loc1`, `proveedores`, `tipo_gasto` |
| Clientes (6.9) | `clientes` | `clientes` |
| Contenido y empresa (6.10) | `web` | `banner`, `datos_tienda`, `acercade`, `condiciones_uso` |

Tablas sin uso funcional vigente: `ordenes_web`, `subcategoria`, `stock_loc1`, `parametros_loc1` y `configuracion`.
