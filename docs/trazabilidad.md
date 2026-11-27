# Trazabilidad entre el análisis y el sistema

Esta tabla relaciona cada requerimiento del análisis entregado en la guía GA2
(RQ01 a RQ06 y funcionalidades adicionales) con los requisitos funcionales
(RF) de [requisitos-y-casos-de-uso.md](requisitos-y-casos-de-uso.md), su estado
real en el código y las pruebas que lo cubren. Los estados se comprobaron
contra el código el 10 de noviembre de 2026 y se actualizaron el 23 y el 24 de noviembre de 2026 (v7 a v10).

- **Implementado**: existe en el código y tiene pruebas automatizadas.
- **Parcial**: existe una parte de lo pedido; la columna de observaciones indica qué falta.
- **No implementado**: no existe en el código. Se declara fuera de alcance en
  [requisitos-y-casos-de-uso.md](requisitos-y-casos-de-uso.md) y no debe presentarse como disponible.

## RQ01. Gestión de pagos y cartera

| Requerimiento del análisis | RF | Estado | Observaciones | Pruebas |
|---|---|---|---|---|
| Registrar pagos de cuotas y otros cargos (multas) por unidad | RF-06 | Implementado | Cuentas de cobro, pagos y multas; el administrador también puede marcar una cuenta como pagada con método y nota. | `financiera/tests.py` |
| Estado de cuenta individual | RF-06, RF-17 | Implementado | Mis cuentas y pagos muestra valor, pagado, saldo y estado de los reportes. | `financiera/tests.py` |
| Alertas automáticas de cuotas pendientes o vencidas | RF-21 | Parcial | Los avisos internos cubren aprobación o rechazo de pagos; no hay recordatorios automáticos de cuotas pendientes. | `notificaciones/tests.py` |
| Recibo de pago digital | n/a | No implementado | Fuera de alcance. | n/a |
| Pasarela de pago electrónica | n/a | No implementado | PSE y Tarjeta existen solo como valores del método de pago registrados manualmente; no hay integración. | n/a |
| Reporte de pago por el residente con comprobante (ampliación) | RF-17 | Implementado | Ver caso de uso RQ07. | `financiera/tests.py` |
| Cobro masivo de la cuota de administración a todas las unidades | RF-06 | Implementado | Botón Cobro masivo; una cuenta por unidad, sin duplicados, con informe de omitidas y unidades sin residente. La cuenta individual sigue disponible para cuotas diferenciales. Pruebas escritas, pendientes de ejecutar. | `financiera/tests.py` (`CobroMasivoTests`) |

## RQ02. Gestión de quejas y solicitudes

| Requerimiento del análisis | RF | Estado | Observaciones | Pruebas |
|---|---|---|---|---|
| Registrar quejas o solicitudes | RF-05 | Implementado | PQR con tipo, asunto, descripción y residencia autorizada. | `pqrs/tests.py` |
| Asignar un estado | RF-05 | Implementado | Estados Abierta, En proceso y Cerrada. | `pqrs/tests.py` |
| Acceso a PQR por rol y enlace en el menú | RF-05 | Implementado | Menú PQR para Residente, Administrativo y Administrador; el Vigilante ya no accede (web ni API). Pruebas escritas, pendientes de ejecutar. | `pqrs/tests.py` (`PqrMenuTests`, `PqrRolesTests`) |
| Salidas, retornos, ingresos y ajustes de inventario con documentos firmables | RF-10 | Implementado | Documento imprimible por movimiento, adjunto del firmado en almacenamiento privado, historial y saldo fuera de la ubicación base. Administrador: ingresos y correcciones. Pruebas escritas, pendientes de ejecutar. | `inventario/tests.py` (`MovimientosInventarioTests`) |
| Corrección y anulación de cuentas de cobro por el Administrador | RF-06 | Implementado | Observación obligatoria, historial antes/después, aviso al residente, bloqueo si hay pagos y prevención de duplicados al crear. Pruebas escritas, pendientes de ejecutar. | `financiera/tests.py` (`CorreccionCuentasTests`) |
| Lector QR que abre la cámara automáticamente | RF-09 | Implementado (sin validar con cámara real) | Abre la cámara al entrar, con reintento, cambio de cámara y entrada manual. Requiere HTTPS. Pendiente CP-75. | `seguridad/tests.py` (`LectorQrCamaraTests`), CP-75 |
| Validación de QR robusta con motivo de rechazo | RF-09 | Implementado (sin validar con cámara real) | Inicio de vigencia inmediato, texto del lector normalizado y mensajes de rechazo con motivo. Pruebas escritas, pendientes de ejecutar. | `seguridad/tests.py` (`ValidacionQrRobustezTests`), CP-91, CP-92 |
| Adjuntar archivos | n/a | No implementado | La PQR no tiene campo de archivo. | n/a |
| Notificar al administrador y al residente | RF-21 | No implementado | Los avisos internos no cubren PQR. | n/a |

## RQ03. Gestión de reservas de zonas comunes

| Requerimiento del análisis | RF | Estado | Observaciones | Pruebas |
|---|---|---|---|---|
| Visualizar la disponibilidad | RF-03, RF-18 | Implementado | Libre/Ocupado con actualización cada 12 segundos. | `reservas/tests.py` |
| Reservar por rango de fecha y hora | RF-04 | Implementado | Incluye zonas con costo y comprobante (caso RQ08). | `reservas/tests.py` |
| Evitar reservas duplicadas | RF-04 | Implementado | Bloqueo transaccional; la prueba de dos solicitudes simultáneas pasa en MariaDB 10.11. | `reservas/tests.py` (concurrencia) |
| Confirmaciones al residente y notificación al administrador | RF-21 | Parcial | Aviso interno al residente al verificar o rechazar una reserva pagada; el administrador ve la bandeja Pagos por verificar. No hay correo ni push. | `reservas/tests.py`, `notificaciones/tests.py` |

## RQ04. Gestión de comunicación y notificaciones

| Requerimiento del análisis | RF | Estado | Observaciones | Pruebas |
|---|---|---|---|---|
| Comunicados a todos, a grupos o a un residente | RF-07 | Parcial | Se dirige a Todos, Administradores, Residentes o Vigilantes; no por torre ni a un residente individual. | `comunicaciones/tests.py` |
| Tipos de notificación (correo, push) | RF-21 | No implementado | Solo avisos dentro de la aplicación. | `notificaciones/tests.py` |
| Historial de comunicaciones | RF-07 | Implementado | Lista de comunicados con estado Publicado o Archivado. | `comunicaciones/tests.py` |
| Programar el envío | n/a | No implementado | Existe vigencia, pero no envío programado. | n/a |

## RQ05. Gestión de residentes e información

| Requerimiento del análisis | RF | Estado | Observaciones | Pruebas |
|---|---|---|---|---|
| Registrar y gestionar residentes | RF-02 | Implementado | Personas, unidades y residencias. | `residentes/tests.py` |
| Asociar residentes a unidades | RF-02 | Implementado | La residencia une persona y unidad. | `residentes/tests.py` |
| Que el residente actualice sus datos de contacto | n/a | No implementado | No se encontró una pantalla de autoedición; la edición de personas es de gestión. | n/a |

## RQ06. Gestión documental

| Requerimiento del análisis | RF | Estado | Observaciones | Pruebas |
|---|---|---|---|---|
| Subir documentos | RF-08 | Implementado | Validación de PDF y descarga solo desde una vista autenticada. | `documental/tests.py` |
| Permisos de acceso por documento | n/a | No implementado | El acceso depende del rol, no de cada documento. | n/a |
| Búsqueda y descarga | RF-08 | Parcial | Listado paginado y descarga; no hay búsqueda. | `documental/tests.py` |

## Funcionalidades adicionales del análisis

| Funcionalidad | RF | Estado | Observaciones |
|---|---|---|---|
| Módulo de votaciones | n/a | No implementado | Fuera de alcance. |
| Directorio de proveedores | RF-11 | Implementado | `proveedores/tests.py`. |
| Reportes básicos de ingresos, egresos y cartera | RF-13 | Parcial | Panel de indicadores para Administrador y Administrativo; no hay reporte de ingresos y egresos. |
| Calendario de eventos | RF-07 | Parcial | Los comunicados tienen fecha de evento; no hay calendario. |

## Funciones agregadas después del análisis

| Caso de uso | Funcionalidad | RF |
|---|---|---|
| RQ07 | Reportar y verificar pagos | RF-06, RF-17, RF-21 |
| RQ08 | Reservar una zona con costo y comprobante | RF-03, RF-04, RF-18, RF-21 |
| RQ09 | Visitas con código QR | RF-09, RF-19, RF-20 |
| RQ10 | Cobro masivo de administración | RF-06 |
| RQ11 | Salida y retorno de inventario con documentos firmados | RF-10 |
| RQ12 | Corregir o anular una cuenta de cobro | RF-06 |
