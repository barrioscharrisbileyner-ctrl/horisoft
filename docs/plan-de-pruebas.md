# Plan de pruebas funcionales y aceptación

## Alcance

Se validan backend Django (interfaz web y API), reglas de dominio, permisos por
rol/copropiedad, Express como prototipo separado y compilación Android. Las
pruebas manuales de interfaz requieren datos ficticios. El despliegue Docker,
el recorrido móvil visual y la revisión por navegador se registran aparte y
no se dan por ejecutados sin evidencia.

## Ambiente y ejecución reproducible

Ejecuta los comandos desde la carpeta que contiene `manage.py`; así Django
descubre las pruebas de las apps:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

El runner de pruebas usa SQLite. Los demás comandos usan el motor configurado
para el entorno. Para Express:

```powershell
cd backend-node
npm test
npm audit
```

Para comprobar la compilación Android, abre `app-movil/` en Android Studio o
ejecuta `.\gradlew.bat assembleDebug` en una terminal con el SDK disponible.
No ejecutes migraciones o datos demo sobre una base real poblada.

## Criterios de aceptación

1. Los casos automatizados finalizan sin fallos y `manage.py check` no informa
   errores.
2. No hay migraciones de modelos sin generar (`makemigrations --check`).
3. Las entradas inválidas se rechazan con mensajes o estados HTTP adecuados;
   los datos no se guardan parcialmente.
4. Un usuario no obtiene registros de otra persona o copropiedad modificando
   URLs, IDs o el cuerpo de la solicitud.
5. Las operaciones de escritura exigen método y rol autorizados; las
   acciones destructivas requieren confirmación en interfaz.
6. La UI presenta estados y errores de forma comprensible y no expone secretos
   ni información personal en capturas.
7. El resultado manual se anota como ejecutado solo después de comprobarlo y
   conservar evidencia. Un resultado esperado no equivale a un resultado
   observado.

## Pruebas automatizadas existentes

| Grupo | Cobertura principal | Resultado observado en esta revisión |
|---|---|---|
| Django: `residentes` y `usuarios` | Reglas de asociación, autenticación, permisos, panel y comandos | La suite final completa pasó: 148 pruebas. |
| Django: `reservas` | Comprobantes privados, verificación, disponibilidad JSON, aislamiento y dos POST HTTP concurrentes | 20 pruebas focalizadas y la suite final de 148 pruebas pasaron; concurrencia observada con SQLite. |
| Django: `seguridad` | Generación QR, política, expiración, un solo uso, copropiedad, auditoría, roles, imagen PNG privada y demo | 15 pruebas focalizadas y la suite final de 148 pruebas pasaron. |
| Django: finanzas y comunicaciones | Reportes de pago, estados visibles, validaciones, permisos, vigencia y emergencia | Incluidas en la suite final: 148 pruebas pasaron. |
| Django: `notificaciones` | Aislamiento por usuario y copropiedad, lectura, enlaces externos rechazados | Incluidas en la suite: 148 pruebas pasan. |
| Django: v7 (privacidad, cobro masivo, PQR) | `VisitasPrivacidadResidenteTests`, `VigilantesDocumentoPrivadoTests`, `CobroMasivoTests`, `PqrMenuTests`, `PqrRolesTests` (12 pruebas) | Ejecutadas el 26-nov-2026: pasan en SQLite y MariaDB 10.11. |
| Django: v8 (movimientos de inventario) | `MovimientosInventarioTests` (7 pruebas) | Ejecutadas el 26-nov-2026: pasan en SQLite y MariaDB 10.11. |
| Django: v9 (correcciones de cuentas, lector QR) | `CorreccionCuentasTests` (6) y `LectorQrCamaraTests` (1) | Ejecutadas el 26-nov-2026: pasan en SQLite y MariaDB 10.11. La apertura real de la cámara solo se valida con CP-75. |
| Django: v10 (validación QR) | `ValidacionQrRobustezTests` (4 pruebas) | Ejecutadas el 26-nov-2026: pasan en SQLite y MariaDB 10.11. |
| Django: concurrencia | Dos reservas simultáneas, dos aprobaciones de un reporte de pago y dos validaciones del mismo QR | Se omiten en SQLite (requieren MySQL); pasan en MariaDB 10.11 con `HORISOFT_TEST_DATABASE=mysql`. Falta repetirlas en MySQL 8.4. |
| Express | JWT, roles, módulos y reglas de negocio del prototipo | 72 aserciones pasaron con `npm test`. |
| Migraciones Django | Modelos comparados con migraciones | `No changes detected`; las migraciones se aplican desde cero en MariaDB 10.11 al crear la base de pruebas. Falta aplicarlas en el MySQL local o de despliegue. |

## Casos manuales ejecutados con evidencia disponible

| ID | Escenario | Resultado observado |
|---|---|---|
| CP-01–CP-09 | Crear/validar residentes, unidades, asociar, paginar, editar y eliminar con confirmación | 9 de 9 exitosos en la evidencia suministrada. |
| CP-21 | Rechazar reserva de zona en mantenimiento | Captura existente; error de validación visible. |
| CP-24 | Rechazar cruce de horario | Captura existente; error de validación visible. |
| CP-31 | Denegar acceso a rol no autorizado | Captura existente; acceso denegado visible. |

![Formulario de reserva con rechazo por cruce horario (CP-24)](../evidencias/figura_4_cp24_cruce_horario.png)

![Formulario de reserva con zona en mantenimiento (CP-21)](../evidencias/figura_5_cp21_zona_mantenimiento.png)

![Acceso denegado por rol (CP-31)](../evidencias/figura_6_cp31_acceso_denegado.png)

![Resultados del plan manual de residentes CP-01 a CP-09](../evidencias/figura_8_plan_manual_cp01_cp09.png)

## Casos manuales pendientes

Usa cuentas ficticias separadas por rol y registra **Resultado observado** y
**Estado** después de cada ejecución. El estado inicial es Pendiente; no se
debe presentar como prueba pasada.

| ID | Módulo / caso | Pasos resumidos | Resultado esperado | Observado / estado |
|---|---|---|---|---|
| CP-37 | PQR: residente registra solicitud | Iniciar como residente, crear PQR completa y abrir detalle | Se guarda como abierta y solo aparece en el ámbito de su residencia | Pendiente |
| CP-38 | PQR: validar campos | Enviar formulario sin asunto o descripción | No guarda y muestra errores de validación | Pendiente |
| CP-39 | PQR: responder y cerrar | Entrar como Administrador, responder solicitud abierta e intentar responder de nuevo | Se guarda respuesta, cambia a cerrada y rechaza segunda respuesta | Pendiente |
| CP-40 | Finanzas: registrar cuenta y pago | Crear cuenta, registrar pago parcial y consultar saldo | El saldo se actualiza y el pago queda asociado a la cuenta | Pendiente |
| CP-41 | Finanzas: pago mayor al saldo | Enviar un pago mayor al saldo pendiente | Rechaza la operación y no altera el saldo ni crea pago | Pendiente |
| CP-42 | Documental: archivo no permitido | Intentar cargar archivo no PDF o PDF mayor al límite documentado | Rechaza el archivo con error; no queda publicado | Pendiente |
| CP-43 | Documental: descarga privada | Abrir la URL de descarga sin sesión y con un rol ajeno | Sin sesión se exige autenticación; otro ámbito no revela el archivo | Pendiente |
| CP-44 | Vigilancia: ingreso y salida | Registrar visita y luego registrar su salida | Guarda hora de ingreso/salida y evita una segunda salida | Pendiente |
| CP-45 | Seguridad: acceso por residencia | Como residente, consultar o alterar un vehículo de otra residencia | La operación no expone ni modifica el registro ajeno | Pendiente |
| CP-46 | Comunicaciones: publicación | Publicar comunicado para un rol y consultar con dos roles distintos | Solo el rol destinatario ve el comunicado publicado | Pendiente |
| CP-47 | Inventario: cambio de estado | Cambiar estado/cantidad desde rol autorizado y consultar desde otro ámbito | Guarda cambios válidos y mantiene aislamiento por copropiedad | Pendiente |
| CP-48 | Proveedores: datos obligatorios | Crear proveedor con datos completos y luego repetir identificación | Primer registro válido; duplicado rechazado | Pendiente |
| CP-49 | Configuración: clave duplicada | Crear clave y repetirla en la misma copropiedad | Rechaza duplicado; una clave en otra copropiedad permanece aislada | Pendiente |
| CP-50 | API: sin JWT | Consultar endpoint privado sin `Authorization` | Responde 401 sin datos protegidos | Pendiente |
| CP-51 | API: rol no autorizado | Enviar solicitud a endpoint con token válido de rol no autorizado | Responde 403 o 404 según política sin filtrar recursos ajenos | Pendiente |
| CP-52 | API: paginación | Consultar una lista con más de 20 registros | Respuesta paginada contiene `count`, `next`, `previous`, `results` | Pendiente |
| CP-53 | Android: flujo básico | En emulador, iniciar sesión, listar zonas y solicitar una reserva | La app consume Django; valida errores de red/permisos sin exponer tokens | Pendiente de emulador |
| CP-54 | Docker: despliegue de prueba | Con Docker Engine iniciado, ejecutar configuración, build, healthchecks y logs | Servicios disponibles y healthchecks saludables; registrar captura/log redactado | Pendiente de Docker |
| CP-55 | Pagos: aislamiento del residente | Como residente, abrir Mis cuentas y pagos e intentar reportar en una cuenta ajena o de otra copropiedad | Solo se muestran cuentas de residencias propias activas; una cuenta ajena no se consulta ni modifica | Pendiente |
| CP-56 | Pagos: comprobante inválido | Reportar JPG, PNG y PDF válidos; repetir con extensión engañosa, firma inválida y archivo mayor de 5 MB | Solo JPG/PNG/PDF hasta 5 MB con firma válida se guardan en almacenamiento privado aleatorio | Pendiente |
| CP-57 | Pagos: verificar y rechazar | Aprobar una vez, intentar aprobar de nuevo; rechazar otro reporte sin motivo y con motivo | Un solo Pago real actualiza saldo/convenio; segundo intento no duplica; rechazo exige motivo y se ve al residente | Pendiente |
| CP-58 | Cuentas: acciones de saldo | Marcar pagada, vencida y reabrir una cuenta cuando proceda | Marcar pagada registra el saldo restante; estados incompatibles se rechazan y acciones quedan auditadas | Pendiente |
| CP-59 | Comunicados: ciclo y emergencia | Crear, editar y archivar; entrar con varios roles; publicar Emergencia vigente y luego vencida | Todos los roles autorizados de la copropiedad leen; Emergencia vigente destaca y la vencida no aparece | Pendiente |
| CP-60 | Reservas pagadas: recibo y precio | Reservar una zona con costo, probar comprobantes válidos/inválidos y cambiar luego el precio de la zona | Recibo privado requerido, firma/tamaño validados y valor queda congelado en la reserva | Pendiente |
| CP-61 | Reservas: aprobar o rechazar pago | Verificar una reserva pagada; rechazar otra con motivo y consultar cruces | Verificar confirma una vez; rechazo cancela y libera el horario | Pendiente |
| CP-62 | Reservas: disponibilidad | Consultar disponibilidad JSON y dejar la pantalla abierta mientras otra sesión reserva | Solo devuelve Libre/Ocupado e intervalos sin datos personales; actualización automática en 10–15 s | Pendiente |
| CP-63 | Reservas: concurrencia | Lanzar dos solicitudes HTTP simultáneas para la misma zona y horario | Solo una solicitud crea/aparta la reserva; repetir también contra MySQL en staging | Pendiente de MySQL |
| CP-64 | Visitas: generación propia | Como propietario e inquilino, generar QR para residencia activa propia y probar una residencia ajena | Genera token único solo para residencia propia; historial no incluye datos de otra persona/copropiedad | Pendiente |
| CP-65 | Visitas: política y horario | Como Administrador configurar ventana, máximo por unidad, antelación y duración; generar fuera de ventana | Los valores aplican por copropiedad; fuera de horario se rechaza claramente y se registra el intento | Pendiente |
| CP-66 | Visitas: imagen QR privada | Descargar y compartir el PNG, luego intentar abrirlo sin sesión o con otro residente | PNG se genera en servidor; requiere sesión y pertenencia al residente; no se publica el token en URL | Pendiente |
| CP-67 | Visitas: QR válido y un solo uso | Escanear o ingresar manualmente el token válido y volver a validarlo | Primer intento crea Visitante QR, guarda validador/hora y marca Usada; segundo se rechaza sin duplicar ingreso | Pendiente |
| CP-68 | Visitas: QR inválido temporal | Validar códigos vencido, cancelado y aún fuera de vigencia | No crea visitas; cada intento muestra rechazo y queda registrado con el resultado correcto | Pendiente |
| CP-69 | Visitas: copropiedad ajena | Desde un Vigilante/Administrativo de PH-A validar un token de PH-B | Se rechaza como otra copropiedad; no se crea visita ni se filtran datos del visitante de PH-B | Pendiente |
| CP-70 | Visitas: matriz de roles | Probar Mis visitas, Validar QR y Política de visitas como Residente, Vigilante, Administrativo y Administrador | Residente solo genera propios; personal autorizado valida; solo Administrador configura políticas | Pendiente |
| CP-71 | Visitas: intentos consultables | Como Administrador consultar intentos de QR de su PH y repetir con otra copropiedad | Se muestran resultados y actor solo dentro del ámbito autorizado; token completo nunca se almacena | Pendiente |
| CP-72 | Finanzas: marcar cuenta como pagada | Como Administrador abrir una cuenta pendiente, usar Marcar como pagada, elegir Ajuste administrativo, dejar la nota vacía y luego completarla | Sin nota se rechaza con mensaje; con nota se registra un pago por el saldo restante con el método elegido y la cuenta pasa a Pagada | Pendiente |
| CP-73 | Avisos: pagos y reservas | Reportar un pago y reservar una zona con costo como Residente; aprobar y rechazar como Administrador | El residente ve el aviso con el contador en el menú, lo abre y lo marca como leído; el rechazo muestra el motivo | Pendiente |
| CP-74 | Avisos: emergencia y aislamiento | Publicar un comunicado de Emergencia; entrar como otro residente de la misma copropiedad y como residente de otra | Los residentes de la copropiedad reciben el aviso; nadie ve avisos ajenos ni de otra copropiedad | Pendiente |
| CP-75 | Visitas: lector con cámara real | Abrir Validar QR por HTTPS en un dispositivo con cámara (la cámara debe abrirse sola), escanear un código válido; repetir negando el permiso de cámara y en un equipo sin cámara | Con cámara se valida el código; sin permiso se registra lo observado y el campo de código manual debe seguir utilizable | Pendiente |
| CP-76 | Visitas: privacidad por unidad | Como Residente de la unidad A abrir Seguridad, con visitas registradas en la unidad B | Solo aparecen las visitas de la unidad A; no se ve nombre ni documento de visitantes de B | Pendiente |
| CP-77 | Finanzas: cobro masivo | Como Administrativo abrir Cuentas de cobro > Cobro masivo, completar el formulario con confirmación y enviar | Se crea una cuenta por unidad con residente activo y el mensaje informa creadas, omitidas y unidades sin residente | Pendiente |
| CP-78 | Finanzas: cobro masivo repetido | Repetir exactamente el CP-77 | No se duplican cuentas; el mensaje indica las unidades omitidas | Pendiente |
| CP-79 | Finanzas: cuota diferencial | Tras el cobro masivo, usar Nueva cuenta individual con otro valor para una unidad | Se crea la cuenta individual; el cobro masivo no se ve afectado | Pendiente |
| CP-80 | PQR: menú y roles | Entrar como Residente, Administrativo, Administrador y Vigilante y revisar el menú y la URL de PQR | El Residente, Administrativo y Administrador ven el enlace PQR; el Vigilante recibe 403 | Pendiente |
| CP-81 | Vigilantes: documento oculto | Abrir la lista de vigilantes como Residente y como Administrador | El Residente no ve la columna Documento; el Administrador sí | Pendiente |
| CP-82 | Inventario: salida | Como Administrativo sacar 100 de 500 sillas hacia otro salón | Disponible baja a 400, la lista muestra 100 fuera y se crea el documento SAL | Pendiente |
| CP-83 | Inventario: documento para firma | Abrir el documento del movimiento e imprimirlo o guardarlo como PDF | Muestra ítem, cantidad, origen, destino, motivo y bloques de firma de quien entrega y recibe | Pendiente |
| CP-84 | Inventario: adjuntar firmado | Adjuntar un PDF y luego un archivo .txt o un PDF falso | El PDF válido se guarda y se puede descargar; los demás se rechazan | Pendiente |
| CP-85 | Inventario: retorno | Registrar retorno parcial y luego el resto; intentar devolver de más | Se repone la ubicación inicial, se generan documentos ENT y se rechaza el exceso | Pendiente |
| CP-86 | Inventario: permisos | Entrar como Administrativo, Administrador, Residente y Vigilante | Administrativo hace salidas/retornos pero no corrige ni ingresa; Administrador sí; Residente y Vigilante no ven movimientos | Pendiente |
| CP-87 | Inventario: corrección y ajuste | Como Administrador cambiar la cantidad sin y con motivo | Sin motivo se rechaza; con motivo se guarda y aparece un ajuste en el historial | Pendiente |
| CP-88 | Cuentas: anular duplicada | Como Administrador anular una cuenta duplicada con y sin observación | Sin observación se rechaza; con ella queda Anulada, aparece en el historial y el residente recibe el aviso y ya no la ve | Pendiente |
| CP-89 | Cuentas: editar | Como Administrador cambiar el valor de una cuenta con observación | Se actualiza, el historial muestra antes y después y el residente recibe un aviso con el cambio | Pendiente |
| CP-90 | Cuentas: reglas y permisos | Intentar anular una cuenta con pagos, crear una cuenta manual duplicada y entrar como Administrativo o Residente | Se rechazan; Administrativo solo ve el historial; Residente recibe 403 | Pendiente |
| CP-91 | QR: vigencia inmediata | Como Residente generar un QR dejando la hora actual en "Válido desde" y validarlo enseguida como Vigilante | Se acepta y se registra el ingreso, sin rechazo por vigencia | Pendiente |
| CP-92 | QR: motivo del rechazo | Validar un QR con inicio futuro, uno vencido, uno ya usado y un texto cualquiera | Cada rechazo muestra su motivo y, cuando aplica, la ventana de vigencia en hora local | Pendiente |

Las pruebas de CP-55 a CP-75 están automatizadas parcialmente por módulo,
pero esta tabla es un guion de aceptación manual: permanece Pendiente hasta
recorrerlo visualmente por rol y registrar el resultado observado.

## Validación final automatizada

- `python manage.py test`: 148 pruebas; en SQLite pasan (3 omitidas que requieren MySQL) y en MariaDB 10.11 pasan las 148.
- `python manage.py check`: sin problemas.
- `python manage.py makemigrations --check --dry-run`: `No changes detected`.
- Pyflakes en las apps y superficies modificadas: sin avisos.
- `npm audit --omit=dev` para la biblioteca local del lector QR: cero vulnerabilidades.
- Los bloqueos de concurrencia se comprobaron en MariaDB 10.11 (compatible con MySQL); falta repetirlos en MySQL 8.4 con `docker compose --profile test` o con el CI.
- No se validó la cámara en un navegador o dispositivo real (CP-75).
- Las 148 pruebas anteriores corresponden a la v6. La v7 añade 12 pruebas que deben ejecutarse con `python manage.py test` y registrarse aquí.

## Evidencias y reporte

Guarda capturas no sensibles en `evidencias/`, identificadas por caso de
prueba. Anota fecha, entorno, versión y resultado observado. La suite
automatizada no sustituye la navegación visual por rol; las pruebas Android y
Docker requieren emulador/daemon disponibles.
