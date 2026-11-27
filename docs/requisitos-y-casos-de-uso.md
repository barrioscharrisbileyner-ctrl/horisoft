# Horisoft: requisitos y casos de uso

## Alcance y actores

Horisoft administra la operación de una o varias copropiedades. El backend
oficial es Django + MySQL; la interfaz web usa sesiones y la aplicación
Android consume la API REST v1 con JWT. `backend-node/` es un prototipo
independiente en memoria, no una fuente de datos de producción.

| Actor | Responsabilidad principal |
|---|---|
| Administrador | Configura usuarios, políticas de visitas y operación; verifica pagos, reservas y comunicados en sus copropiedades. |
| Administrativo | Ejecuta tareas operativas habilitadas (incluido el cobro masivo y la consulta de PQR); no administra usuarios ni funciones reservadas al Administrador. |
| Residente | Consulta su información, reporta pagos, crea reservas, autoriza visitas QR, ve solo las visitas de su unidad y registra PQR propias. |
| Vigilante | Consulta información operativa autorizada, valida QR y registra entradas y salidas de visitantes; no accede a PQR ni ve documentos de otros vigilantes. |
| Proveedor | Consulta el directorio de proveedores de su copropiedad; no recibe permisos administrativos de escritura. |
| Superusuario técnico | Acceso global de soporte a través del panel Django; no es un rol operativo de copropiedad. |

Los permisos efectivos están centralizados en `usuarios/permisos.py` y las
vistas/API también limitan los datos a las copropiedades asignadas.

## Requisitos funcionales

| ID | Requisito | Actor(es) | Criterio de aceptación |
|---|---|---|---|
| RF-01 | Iniciar y cerrar sesión con una cuenta habilitada; asociar perfil y rol. | Todos | Credenciales inválidas o cuenta inactiva no abren una sesión; las contraseñas se validan y almacenan con mecanismos de Django. |
| RF-02 | Administrar copropiedades, personas, unidades y residencias. | Administrador, Administrativo; Vigilante consulta | Se conservan las relaciones persona-unidad y se rechazan duplicados o dos propietarios activos incompatibles. |
| RF-03 | Administrar zonas comunes y su disponibilidad. | Administrador, Administrativo; Residente consulta | Una zona pertenece a una copropiedad y puede marcarse Disponible, Mantenimiento o Inactiva. |
| RF-04 | Crear, consultar, confirmar y cancelar reservas según rol; pagar zonas con costo. | Residente, Administrador, Administrativo; Vigilante consulta | Una zona pagada exige comprobante privado y queda apartada mientras se verifica; rechazo cancela y libera el horario. La creación bloquea la zona en transacción y revalida cruces. |
| RF-05 | Radicar, consultar, responder y cerrar PQR. | Residente radica y consulta las suyas; Administrador responde y cierra; Administrador y Administrativo consultan; Vigilante sin acceso | Se exige tipo, asunto, descripción y residencia autorizada; no se responde una PQR cerrada. El menú muestra el enlace PQR a los roles con acceso. |
| RF-06 | Registrar cuentas, pagos, multas y convenios; permitir al residente reportar un pago. | Administrador, Administrativo; Residente consulta sus registros y reporta | El reporte no excede el saldo; adjunta JPG/PNG/PDF privado de máximo 5 MB validado por extensión y firma. Aprobar crea un pago una sola vez; rechazar requiere motivo y el estado se muestra al residente. Marcar una cuenta como pagada exige método de pago (incluido «Ajuste administrativo») y una nota obligatoria. El Administrador y el Administrativo pueden generar de una vez la cuota de administración para todas las unidades de una copropiedad (cobro masivo): se factura una cuenta por unidad al propietario activo (o arrendatario/familiar si no hay), no se duplica una cuenta con el mismo concepto y vencimiento, se informan las unidades sin residente activo y se exige confirmación. La cuenta individual se mantiene para cuotas diferenciales. Solo el Administrador puede editar o anular una cuenta (por ejemplo, una duplicada entre cobro masivo y manual): la observación es obligatoria, queda el historial de cambios, no se anulan cuentas con pagos y el residente recibe un aviso. La creación individual rechaza una cuenta con el mismo concepto y vencimiento que otra activa de la unidad. |
| RF-07 | Publicar, editar, archivar y consultar comunicados por copropiedad. | Administrador, Administrativo; todos los roles consultan | Tipos, fecha de evento y vigencia son visibles en el ámbito autorizado; Emergencia aparece destacada en el inicio. La lectura no modifica datos. |
| RF-08 | Registrar y consultar documentos de la copropiedad. | Administrador, Administrativo; usuarios autorizados consultan | Los PDF se validan y descargan solo desde una vista autenticada; los enlaces heredados requieren HTTPS. |
| RF-09 | Registrar vigilantes, visitas, cámaras y vehículos; autorizar visitas con QR de un solo uso. | Residente genera; Administrador configura; Administrador, Administrativo y Vigilante validan | El código respeta la política horaria y límites por unidad; validación atómica comprueba vigencia, estado y copropiedad, registra al validador/origen y crea un intento consultable. El Residente solo consulta las visitas de su(s) unidad(es); la lista de vigilantes no muestra el documento a Residentes ni a Vigilantes. La pantalla de validación de QR abre automáticamente la cámara del dispositivo (con reintento, cambio de cámara y entrada manual como alternativa). El código QR puede comenzar a valer de inmediato (se tolera un inicio de hasta 5 minutos en el pasado), el texto leído se normaliza antes de validarlo y cada rechazo indica su motivo (no encontrado, aún no vigente, vencido, usado, cancelado, otra copropiedad o ingreso duplicado). |
| RF-10 | Gestionar inventario y estados de elementos. | Administrador, Administrativo | Cada elemento pertenece a una copropiedad y conserva cantidad, mínimo, ubicación y estado. Las salidas de una ubicación a otra y sus retornos se registran con documento imprimible para firma, adjunto del archivo firmado e historial. El Administrador y el Administrativo registran salidas y retornos; solo el Administrador registra ingresos y corrige ítems (los cambios de cantidad dejan un ajuste con motivo). |
| RF-11 | Registrar proveedores y su estado. | Administrador, Administrativo | El proveedor queda asociado a una copropiedad y se valida su identificación fiscal. |
| RF-12 | Administrar parámetros de configuración por copropiedad. | Administrador; Administrativo según permisos | Una clave no se duplica dentro del mismo ámbito; no se consulta ni modifica otra copropiedad. |
| RF-13 | Consultar un panel con indicadores operativos autorizados. | Administrador, Administrativo | El acceso se restringe por rol y los datos agregados respetan el ámbito de copropiedad. |
| RF-14 | Exponer autenticación y operaciones API v1 documentadas. | App Android y clientes autorizados | JWT, paginación, límites de uso y permisos de rol; las relaciones de escritura se validan en el servidor. |
| RF-15 | Registrar eventos de auditoría de solicitudes de escritura. | Administrador técnico | Se conserva actor, método, ruta, estado y fecha; no se guardan contraseñas, tokens ni cuerpos de formularios. |
| RF-16 | Permitir al residente consultar zonas y operar sus reservas desde Android. | Residente | Login JWT, consulta de zonas y ciclo de reserva usan `/api/v1/`; la app no obtiene datos de otra residencia. |
| RF-17 | Mostrar al residente sus cuentas y reportes de pago; verificar o rechazar reportes. | Residente, Administrador, Administrativo | Solo se reportan cuentas de residencias activas propias y saldos abiertos; una segunda aprobación no crea otro pago. |
| RF-18 | Consultar disponibilidad de reservas actualizada y verificar comprobantes de zonas pagadas. | Residente, Administrador, Administrativo | El endpoint JSON informa únicamente Libre/Ocupado e intervalos; la pantalla sondea cada 12 segundos sin divulgar datos personales. |
| RF-19 | Emitir, descargar, compartir, cancelar y validar autorizaciones QR de visita. | Residente, Administrador, Administrativo, Vigilante | Imagen PNG generada en servidor; lector local o entrada manual; un QR válido crea una visita y queda Usado dentro de una transacción. |
| RF-20 | Configurar políticas QR por copropiedad y consultar intentos de validación. | Administrador | Solo Administrador cambia horario, límite de códigos, antelación y duración; los intentos guardan huella de token, no el token original. |
| RF-21 | Recibir avisos dentro de la aplicación sobre pagos, reservas pagadas y emergencias. | Residente recibe; Administrador y Administrativo los originan con sus acciones | Se crea un aviso al aprobar o rechazar un pago reportado, al verificar o rechazar una reserva pagada y al publicar un comunicado de tipo Emergencia (a los residentes activos de la copropiedad). Cada usuario ve y marca como leídos solo sus avisos; el menú muestra el contador de no leídos; el enlace debe ser una ruta interna. No hay correo ni notificación push. |

## Requisitos no funcionales

Las metas de rendimiento son criterios propuestos para validar en un entorno
representativo; no se reportan como mediciones ya ejecutadas.

| ID | Requisito | Verificación propuesta |
|---|---|---|
| RNF-01 Seguridad | Las vistas web exigen sesión/rol; la API exige JWT salvo endpoints públicos; aplicar CSRF a formularios y HTTPS en producción. | Pruebas 401/403, revisión de permisos y `manage.py check --deploy`. |
| RNF-02 Privacidad | No exponer secretos, contraseñas, documentos o datos de otra copropiedad; descargas privadas no deben tener URL pública. | Pruebas de aislamiento y revisión de logs/respuestas. |
| RNF-03 Integridad | Restricciones y validaciones de dominio deben rechazar referencias incompatibles, duplicados y pagos superiores al saldo. | Pruebas unitarias y de integración de modelos, formularios y servicios. |
| RNF-04 Rendimiento | Como meta inicial, el percentil 95 de listados y consultas habituales debe ser inferior a 2 s con 25 usuarios concurrentes y datos de prueba representativos. | Prueba de carga en staging; pendiente de medición. |
| RNF-05 Usabilidad | Formularios deben mostrar errores en español junto al campo o como mensaje; acciones destructivas deben pedir confirmación. | Recorrido manual por rol y lista de aceptación de interfaz. |
| RNF-06 Compatibilidad | Backend soportado en Python 3.10–3.13; prototipo Express requiere Node 20 o 22+; Android se compila con Gradle/Android SDK. | CI Django, `npm test` y `gradlew.bat assembleDebug`; validar dispositivos por separado. |
| RNF-07 Mantenibilidad | Apps separadas por dominio, migraciones versionadas, permisos centralizados y pruebas automatizadas. | `manage.py check`, `makemigrations --check`, suites y revisión de cambios. |
| RNF-08 Recuperación | La base de datos debe respaldarse antes de migrar o restaurar; la recuperación se verifica en un entorno aislado. | Ejecutar scripts de backup/restore con una copia descartable. |

## Historias de usuario y criterios

### HU-01 — Acceder al sistema

Como usuario habilitado, quiero iniciar sesión para ver las funciones de mi
rol.

- **Dado** un usuario activo con perfil, **cuando** envía credenciales válidas,
  **entonces** accede a la página autorizada.
- **Cuando** la contraseña es inválida o la cuenta está inactiva, **entonces**
  el acceso se rechaza sin revelar información sensible.

### HU-02 — Mantener residentes y unidades

Como Administrador, quiero crear personas, unidades y residencias para
mantener el padrón de la copropiedad.

- Una residencia vincula una persona, unidad y rol.
- La misma asociación no se duplica y no se permiten propietarios activos
  incompatibles en una unidad.

### HU-03 — Reservar una zona

Como Residente, quiero reservar una zona disponible para una fecha y horario.

- Solo puedo elegir una residencia propia y una zona de mi copropiedad.
- El servidor rechaza mantenimiento, fecha pasada, duración inválida y cruce
  de horario; las reservas contiguas son válidas.
- Puedo consultar y cancelar únicamente mis reservas.

### HU-04 — Atender una solicitud PQR

Como Residente, quiero registrar una PQR y consultar su avance.

- La solicitud requiere tipo, asunto, descripción y residencia autorizada.
- El Administrador puede responder y cerrar una solicitud abierta; una
  solicitud cerrada no se vuelve a responder.

### HU-05 — Gestionar cartera

Como Administrativo, quiero crear una cuenta y registrar pagos para mantener
el saldo actualizado.

- El pago queda ligado a la cuenta y no puede superar el saldo pendiente.
- El Residente solo consulta información de sus propias residencias.

### HU-06 — Controlar visitantes

Como Vigilante, quiero registrar la entrada y salida de un visitante para
mantener trazabilidad de acceso.

- El ingreso requiere residencia, motivo y vigilante habilitados.
- La salida se registra sobre una visita abierta; no se crea un segundo
  ingreso activo para la misma visita.

### HU-07 — Consultar información móvil

Como Residente, quiero consultar zonas y reservas desde Android para usar el
sistema sin un navegador de escritorio.

- La app usa el API Django, maneja expiración JWT y muestra errores de
  autorización/red sin ampliar permisos.
- La validación visual en emulador o dispositivo sigue pendiente.

### HU-08 — Administrar catálogos

Como Administrador, quiero gestionar comunicaciones, documentos, inventario,
proveedores y parámetros de mi copropiedad para mantener su operación.

- Cada registro queda asociado al ámbito autorizado.
- Las descargas privadas requieren autenticación; los elementos con historial
  se archivan o cambian de estado en vez de borrarse indiscriminadamente.

## Diagrama de casos de uso

```mermaid
flowchart LR
    Admin([Administrador])
    Administrativo([Administrativo])
    Residente([Residente])
    Vigilante([Vigilante])
    Proveedor([Proveedor])
    Android([App Android])

    UCUsuarios([Administrar usuarios y accesos])
    UCCatalogos([Gestionar catálogos])
    UCPanel([Consultar panel])
    UCResidentes([Consultar residentes y unidades])
    UCReservar([Solicitar y cancelar reserva propia])
    UCReservas([Gestionar y confirmar reservas])
    UCPQR([Radicar y consultar PQR propias])
    UCResponder([Responder y cerrar PQR])
    UCCartera([Gestionar cartera])
    UCMisCuentas([Consultar cartera propia])
    UCVisita([Registrar entrada y salida])
    UCConsulta([Consultar información autorizada])
    UCProveedores([Consultar directorio de proveedores])
    UCMovil([Consultar zonas y reservas por API])

    Admin --> UCUsuarios
    Admin --> UCCatalogos
    Admin --> UCPanel
    Admin --> UCResidentes
    Admin --> UCReservas
    Admin --> UCResponder
    Admin --> UCCartera
    Admin --> UCVisita
    Administrativo --> UCCatalogos
    Administrativo --> UCPanel
    Administrativo --> UCResidentes
    Administrativo --> UCReservas
    Administrativo --> UCResponder
    Administrativo --> UCCartera
    Administrativo --> UCVisita
    Residente --> UCReservar
    Residente --> UCPQR
    Residente --> UCMisCuentas
    Residente --> UCConsulta
    Residente --> UCMovil
    Vigilante --> UCVisita
    Vigilante --> UCResidentes
    Vigilante --> UCConsulta
    Proveedor --> UCProveedores
    Android --> UCMovil
```

La autorización concreta depende de la copropiedad y de la matriz vigente en
`usuarios/permisos.py`; el diagrama resume los casos principales, no concede
permisos adicionales.

## Casos de uso de las funciones ampliadas (RQ07 a RQ12)

Estas plantillas siguen el formato de las plantillas RQ01 a RQ06 del análisis y
describen el comportamiento implementado en el código.

### RQ07. Reportar y verificar un pago

| Campo | Descripción |
|---|---|
| Actor principal | Residente |
| Actores secundarios | Administrador, Administrativo |
| Precondiciones | El residente tiene sesión y una residencia activa con una cuenta de cobro con saldo abierto. |
| Flujo principal | 1. El residente abre Mis cuentas y pagos. 2. Elige la cuenta y selecciona Reportar pago. 3. Indica valor, fecha, método y referencia y adjunta el comprobante (JPG, PNG o PDF de hasta 5 MB). 4. El sistema valida el archivo y el saldo y crea el reporte en estado Por verificar. 5. El administrador revisa el comprobante en Pagos por verificar y lo aprueba. 6. El sistema crea el pago, recalcula el saldo y avisa al residente. |
| Flujos alternativos | A1: El administrador rechaza el reporte con un motivo obligatorio; el residente recibe un aviso y puede reportar de nuevo. A2: El administrador usa Marcar como pagada en la cuenta, elige el método (incluido «Ajuste administrativo») y escribe una nota. |
| Excepciones | E1: Archivo no permitido, firma inválida o mayor de 5 MB. E2: Valor mayor que el saldo disponible. E3: Segunda aprobación del mismo reporte (no crea otro pago). |
| Postcondiciones | El saldo y el estado de la cuenta reflejan el pago; la acción queda en auditoría y el residente tiene un aviso. |
| Requisitos | RF-06, RF-17, RF-21 |

```mermaid
flowchart LR
    Residente([Residente]) --- UC1(Reportar pago)
    UC1 -. include .-> UC2(Adjuntar comprobante)
    Admin([Administrador / Administrativo]) --- UC3(Verificar pago)
    UC3 -. include .-> UC4(Aprobar o rechazar)
    UC5(Marcar cuenta como pagada) -. extend .-> UC3
    Admin --- UC5
    UC4 -. include .-> UC6(Avisar al residente)
```

### RQ08. Reservar una zona común con costo

| Campo | Descripción |
|---|---|
| Actor principal | Residente |
| Actores secundarios | Administrador, Administrativo |
| Precondiciones | La zona está Disponible y tiene costo; el residente tiene una residencia activa. |
| Flujo principal | 1. El residente consulta la disponibilidad (Libre/Ocupado, actualizada cada 12 segundos). 2. Elige zona, fecha y horario. 3. Adjunta el comprobante de pago. 4. El sistema bloquea la zona en una transacción, revalida cruces y crea la reserva Pendiente: el horario queda apartado. 5. El administrador verifica el comprobante en Pagos por verificar. 6. La reserva pasa a Confirmada y el residente recibe un aviso. |
| Flujos alternativos | A1: El administrador rechaza el comprobante; la reserva se cancela, el horario se libera y el residente recibe un aviso con el motivo. A2: El residente cancela su reserva. |
| Excepciones | E1: Horario ocupado (solo una de dos solicitudes simultáneas se crea). E2: Zona en Mantenimiento o Inactiva. E3: Comprobante inválido. |
| Postcondiciones | El horario figura ocupado para todos y la acción queda en auditoría. |
| Requisitos | RF-03, RF-04, RF-18, RF-21 |

```mermaid
flowchart LR
    Residente([Residente]) --- UC1(Reservar zona con costo)
    UC1 -. include .-> UC2(Consultar disponibilidad)
    UC1 -. include .-> UC3(Adjuntar comprobante)
    Admin([Administrador / Administrativo]) --- UC4(Verificar comprobante de reserva)
    UC5(Rechazar y liberar horario) -. extend .-> UC4
    Residente --- UC6(Cancelar reserva)
```

### RQ09. Autorizar y validar una visita con código QR

| Campo | Descripción |
|---|---|
| Actor principal | Residente |
| Actores secundarios | Vigilante, Administrativo, Administrador |
| Precondiciones | El residente tiene una residencia activa; la política de visitas de la copropiedad permite generar códigos en ese momento. |
| Flujo principal | 1. El residente abre Mis visitas e indica visitante, documento, placa (opcional) y vigencia (puede iniciar desde ahora). 2. El sistema comprueba la ventana horaria, el máximo de códigos activos por unidad, la antelación y la duración máxima. 3. El sistema crea la autorización y muestra la imagen QR (PNG generado en el servidor). 4. En portería, al abrir Validar QR la cámara del dispositivo se abre sola; el Vigilante, el Administrativo o el Administrador escanea el código o escribe el token. 5. El sistema normaliza el texto leído y valida vigencia, estado y copropiedad dentro de una transacción, crea el Visitante con origen QR y quién validó, y marca el código como Usado. |
| Flujos alternativos | A1: El residente cancela el código antes de usarlo. A2: El Administrador cambia la política y consulta los intentos de validación. |
| Excepciones | E1: Fuera de la ventana de generación o límite alcanzado. E2: Código vencido, cancelado, ya usado, aún no vigente o de otra copropiedad: se rechaza indicando el motivo exacto y el intento queda registrado (solo huella del token). E2b: Sin permiso, sin cámara o sin HTTPS, la cámara no abre y se usa la entrada manual del código. E3: Dos validaciones simultáneas: solo una crea la visita. |
| Postcondiciones | La visita queda en el módulo de visitantes y el intento en el registro de intentos. |
| Requisitos | RF-09, RF-19, RF-20 |

```mermaid
flowchart LR
    Residente([Residente]) --- UC1(Generar QR de visita)
    UC1 -. include .-> UC2(Validar política horaria)
    Portero([Vigilante / Administrativo / Administrador]) --- UC3(Validar QR)
    UC3 -. include .-> UC4(Registrar visita)
    UC3 -. include .-> UC5(Registrar intento)
    UC6(Rechazar código inválido) -. extend .-> UC3
    Admin([Administrador]) --- UC7(Configurar política de visitas)
    Admin --- UC8(Consultar intentos)
```

### RQ10. Generar el cobro masivo de administración

| Campo | Descripción |
|---|---|
| Actor principal | Administrador o Administrativo |
| Actores secundarios | Residente (recibe la cuenta en Mis cuentas y pagos) |
| Precondiciones | La copropiedad tiene unidades con residencias activas. |
| Flujo principal | 1. El actor abre Cuentas de cobro y elige Cobro masivo. 2. Selecciona la copropiedad e indica concepto, valor por unidad y fecha de vencimiento. 3. Marca la casilla de confirmación y envía. 4. El sistema elige, por unidad, la residencia activa a facturar (Propietario, luego Arrendatario, luego Familiar). 5. Crea todas las cuentas en una sola transacción e informa cuántas creó. |
| Flujos alternativos | A1: Una unidad ya tiene una cuenta activa con el mismo concepto y vencimiento: se omite y se informa. A2: Para una cuota diferencial a una unidad concreta, el actor usa Nueva cuenta individual. |
| Excepciones | E1: Valor menor o igual que cero, concepto o fecha vacíos, o sin confirmación: no se crea ninguna cuenta. E2: Unidades sin residente activo: no se facturan y se informan. E3: El Residente o el Vigilante intentan abrir la pantalla: 403. |
| Postcondiciones | Cada unidad facturada tiene una cuenta Pendiente; las unidades de otras copropiedades no se modifican. |
| Requisitos | RF-06 |

### RQ11. Registrar salida y retorno de inventario con documentos firmados

| Campo | Descripción |
|---|---|
| Actor principal | Administrador o Administrativo |
| Actores secundarios | Persona que recibe y devuelve los elementos |
| Precondiciones | El ítem existe en la copropiedad del actor y tiene unidades disponibles. |
| Flujo principal | 1. El actor abre Inventario y elige Salida en un ítem. 2. Indica cantidad, ubicación de destino, motivo o evento y persona que recibe. 3. El sistema descuenta lo disponible y registra el movimiento SAL-000001. 4. El actor imprime el documento, lo hace firmar y adjunta el archivo firmado. 5. Al terminar el evento, registra el retorno (total o parcial); el sistema repone la ubicación inicial y genera el documento ENT-000001, que también se imprime, firma y adjunta. |
| Flujos alternativos | A1: Retorno parcial: queda un saldo pendiente visible en la lista y en el filtro de salidas pendientes. A2: El Administrador registra un ingreso (compra o reposición) o corrige un ítem; si cambia la cantidad, indica el motivo y queda un ajuste. |
| Excepciones | E1: Cantidad mayor que la disponible, destino igual al origen o cantidad no positiva: no se registra. E2: Retorno mayor que lo pendiente: no se registra. E3: Archivo que no es JPG, PNG o PDF, mayor de 5 MB o con firma inválida: se rechaza. E4: Residente o Vigilante, o ítem de otra copropiedad: 403 o 404. |
| Postcondiciones | La cantidad disponible, lo que está fuera y el historial son coherentes; cada movimiento puede tener su documento firmado. |
| Requisitos | RF-10 |

### RQ12. Corregir o anular una cuenta de cobro

| Campo | Descripción |
|---|---|
| Actor principal | Administrador |
| Actores secundarios | Residente (recibe el aviso) |
| Precondiciones | La cuenta está activa y no tiene pagos registrados (para anular). |
| Flujo principal | 1. El Administrador abre Cuentas de cobro y elige Corregir o Anular en la cuenta. 2. Modifica concepto, valor o vencimiento (o confirma la anulación). 3. Escribe la observación obligatoria. 4. El sistema guarda el cambio, registra el antes y el después con el autor y la fecha, y envía un aviso al residente con el cambio y la observación. |
| Flujos alternativos | A1: La cuenta duplicada se anula y queda visible como Anulada para el personal; el residente deja de verla. A2: El Administrativo consulta el historial pero no puede corregir ni anular. |
| Excepciones | E1: Observación vacía o menor de 10 caracteres: no se guarda. E2: La cuenta tiene pagos o un reporte de pago por verificar: no se anula. E3: La edición produce un duplicado o no cambia nada: se rechaza. E4: Cuenta ya anulada: no admite edición, pagos ni cambios de estado. |
| Postcondiciones | La cuenta queda coherente, con el historial de correcciones y el aviso entregado. |
| Requisitos | RF-06 |

## Trazabilidad con las pruebas

| Requisito | Pruebas existentes o relacionadas |
|---|---|
| RF-01, RF-02 | `usuarios/tests.py`, `residentes/tests.py`, CP-10 a CP-19 y CP-30/31 |
| RF-03, RF-04, RF-18 | `reservas/tests.py`, incluye concurrencia HTTP, comprobantes, bandeja y disponibilidad; CP-20 a CP-29, CP-33 |
| RF-05 | `pqrs/tests.py` (incluye `PqrMenuTests` y `PqrRolesTests`), pruebas API en `api_v1/tests.py` |
| RF-06, RF-17 | `financiera/tests.py` (incluye `CobroMasivoTests` y `CorreccionCuentasTests`), permisos, aislamiento, archivos y revisión única; CP-34 |
| RF-07, RF-08 | `comunicaciones/tests.py`, `documental/tests.py` |
| RF-09, RF-19, RF-20 | `seguridad/tests.py` (incluye `VisitasPrivacidadResidenteTests`, `VigilantesDocumentoPrivadoTests` `LectorQrCamaraTests` y `ValidacionQrRobustezTests`), generación, límites, QR vencido/usado/otra copropiedad, roles y trazabilidad |
| RF-10, RF-11, RF-12 | `inventario/tests.py` (incluye `MovimientosInventarioTests`), `proveedores/tests.py`, `configuracion/tests.py` |
| RF-13, RF-14, RF-15 | `usuarios/tests.py`, `api_v1/tests.py`, `auditoria/tests.py`; también se comprueba auditoría de escrituras de visitas |
| RF-21 | `notificaciones/tests.py` (aislamiento, lectura y enlaces externos) y las pruebas de `financiera`, `reservas` y `comunicaciones` que generan avisos; CP-73 y CP-74 |
| RF-16 | Pruebas Android pendientes de ejecución visual; build informado en la memoria del proyecto. |

## Fuera de alcance confirmado

La app móvil no incluye PQR ni Comunicados ni los módulos de pagos, reservas
pagadas y QR. El sistema no incluye notificaciones por correo ni push (los avisos
internos de RF-21 sí existen), pasarela de pago, recibo digital ni despliegue
público. La tabla [trazabilidad.md](trazabilidad.md) relaciona cada requerimiento
del análisis (RQ01 a RQ06) con su estado real.
No se deben presentar esas funciones como implementadas sin evidencia y
cambios de alcance aprobados.
