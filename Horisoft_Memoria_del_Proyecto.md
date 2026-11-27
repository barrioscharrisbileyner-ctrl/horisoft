# Memoria del Proyecto Horisoft

## Alcance y decisiones vigentes

- **Backend oficial:** Django + Django REST Framework + MySQL.
- **Interfaz web:** Django, con sesión, CSRF, permisos por rol y aislamiento por copropiedad.
- **Aplicación móvil:** Android Java, conectada a `/api/v1/` con JWT.
- **Express:** prototipo didáctico en `backend-node/`, con datos en memoria; no se usa como backend final ni con datos reales.
- **Base de datos:** migraciones versionadas. La asignación de registros antiguos falla explícitamente cuando hay más de una copropiedad y los datos no permiten decidir la propiedad correcta.
- **Datos demo:** únicamente en una base aislada. No se cargaron datos demo en la base real poblada.

## Revisión de la v11 (26 de noviembre de 2026)

Se ejecutó por primera vez la suite de las versiones v7 a v11: **179 pruebas**, que pasan en SQLite (3 omitidas) y en MariaDB 10.11 (0 omitidas, concurrencia incluida). Express: 72 aserciones OK y `npm audit` sin vulnerabilidades. El diccionario (30 tablas, 236 columnas) y el esquema SQL (43 tablas) coinciden con una base MariaDB migrada con esta versión.

Defectos encontrados y corregidos:

1. `financiera/services.py`: el historial de correcciones de cuentas guardaba el valor nuevo sin dos decimales (`180000` frente a `250000.00`); fallaba `test_administrador_edita_cuenta_con_observacion_y_aviso`.
2. `inventario/views.py`: la lista de movimientos se paginaba sin orden (`UnorderedObjectListWarning`); se añadió `order_by('-fecha', '-pk')`.
3. `inventario/tests.py`: una prueba llamaba `descarga.close()` dentro de la transacción y rompía las pruebas siguientes solo en MariaDB/MySQL; ahora consume `streaming_content`.
4. `seguridad/tests.py`: variable sin uso (Pyflakes).
5. `.github/workflows/django.yml`: con `DJANGO_ENV=production` el sitio redirige a HTTPS y las pruebas por HTTP recibían 301 (133 fallas y 9 errores). Los pasos de pruebas ahora desactivan solo la redirección y las cookies seguras; `check --deploy` sigue con la configuración segura completa.

Sigue sin verificar: lector QR con cámara real, MySQL 8.4, Docker, Android en emulador, recorrido visual por rol y Python 3.10 a 3.12 del CI (se probó con 3.12). Según el aprendiz, el video ya está grabado (no se vio ni se verificó su enlace).

## Actualización de modelos, diagramas y documentos (v11, 24 de noviembre de 2026)

Se actualizó todo lo derivado de los modelos y de las funciones nuevas (v7 a v10):

- **Modelo de datos:** 2 tablas nuevas (`financiera_correccioncuentacobro` e
  `inventario_movimientoinventario`): 30 modelos propios, 43 tablas en el esquema y
  71 migraciones. Actualizados `docs/sql/02_esquema_mysql.sql`,
  `docs/diccionario_datos.json`, `docs/diccionario-datos.md`,
  `docs/diagrama_clases.json` y `docs/modelo-datos.md` (clases y ER en Mermaid).
- **Diagramas (`docs/diagramas/`):** MER general, de finanzas y de operación;
  clases UML (general, finanzas y operación); componentes; casos de uso general y
  RQ02 (sin Vigilante), RQ10, RQ11 y RQ12; actividad del QR (vigencia inmediata y
  motivo de rechazo); y nuevos `actividad_inventario`, `actividad_cobro_masivo`,
  `secuencia_inventario` y `secuencia_correccion_cuenta`.
- **Documentos Word y PDF:** Casos de uso (RQ01 a RQ12, 27 páginas), Diagrama de
  clases (30 clases, 14 páginas), Manual técnico 1.1 (45 páginas), Manual de usuario
  1.2 (34 páginas; secciones 4.8, 5.9, 5.10, 5.11 y 6.2 nuevas), Plan de capacitación
  y UAT 1.1 (casos UAT-01 a UAT-38) y la Lista de chequeo (novena revisión).
- **Generadores:** `generar_diagramas.py --sql` lee el esquema SQL sin base de datos;
  `generar_diagrama_clases.py --desde-json` no necesita Django.
- **Limitaciones:** el esquema SQL y el diccionario se completaron a partir del
  código de los modelos y las migraciones, **no** de una base migrada (no había
  Django ni MySQL en el entorno de preparación); conviene regenerarlos con
  `python scripts/generar_diccionario.py` y `python scripts/generar_diagramas.py`
  sobre la base real y comparar. Las capturas del Manual de usuario no se
  regeneraron: la figura de *Validar QR* muestra la pantalla anterior y las
  funciones nuevas no tienen captura.

## Cambios de la versión v10 (24 de noviembre de 2026)

Corrección del rechazo generalizado de códigos QR en la validación del vigilante.
No se pudo reproducir con una cámara real; se corrigieron las causas probables y se
hizo que cada rechazo diga su motivo exacto:

1. **Vigencia que empezaba "en el futuro":** el formulario de *Mis visitas* propone
   la hora actual (redondeada al minuto), pero el sistema la rechazaba por unos
   segundos "en el pasado"; el residente tenía que poner una hora futura y el
   vigilante rechazaba el código como *fuera de vigencia* hasta esa hora. Ahora se
   acepta un inicio hasta 5 minutos en el pasado (el código sirve de inmediato) y el
   formulario explica que una hora futura hará que se rechace hasta que llegue.
2. **Texto leído por el lector:** antes de buscar el código se limpia (espacios,
   saltos de línea, comillas, caracteres invisibles) y, si el lector entrega una URL
   o `token=...`, se extrae el código. El script de la cámara también recorta el texto.
3. **Mensajes de rechazo con motivo:** *no encontrado* (indica cuántos caracteres se
   leyeron), *aún no vigente* y *vencido* (con la ventana de vigencia en hora local),
   *ya usado*, *cancelado*, *otra copropiedad* y *ingreso duplicado*.

Si tras actualizar sigue rechazando, el mensaje y la pantalla *Trazabilidad de códigos
QR* (Intentos) indican el motivo exacto; ese dato es lo que hay que revisar.
Pruebas nuevas: 4 (`ValidacionQrRobustezTests`), **pendientes de ejecutar**.

## Cambios de la versión v9 (24 de noviembre de 2026)

1. **Lector QR con cámara automática:** al entrar a *Validar QR* el sistema abre
   solo la cámara del dispositivo (trasera si existe; si no, la primera disponible),
   con botón *Abrir cámara* para reintentar, *Cambiar cámara* cuando hay más de una
   y mensajes claros si se niega el permiso, no hay cámara o está en uso. Tras leer
   un código la cámara se detiene y se pide confirmar. Requiere HTTPS (o localhost)
   por una restricción de los navegadores; el campo manual sigue disponible. **No se
   pudo probar con una cámara real** (CP-75 sigue pendiente).
2. **Corrección de cuentas de cobro (solo Administrador):** puede **editar**
   concepto, valor y vencimiento, o **anular** una cuenta (por ejemplo una duplicada
   entre cobro masivo y manual). La anulación no borra: la cuenta queda inactiva y
   visible como *Anulada* para el personal; el residente deja de verla.
   Cada acción exige una **observación obligatoria** (10 a 500 caracteres), queda en
   el historial (`CorreccionCuentaCobro`: antes, después, quién y cuándo) y el
   residente recibe un **aviso** (tipos nuevos *Cuenta de cobro corregida* y
   *Cuenta de cobro anulada*) con el cambio y la observación.
3. **Reglas:** no se anula una cuenta con pagos ni con un reporte de pago por
   verificar; una cuenta anulada no admite pagos, vencimiento ni reapertura; no se
   edita una cuenta hacia un duplicado.
4. **Prevención de duplicados:** la creación individual rechaza una cuenta con el
   mismo concepto y vencimiento que otra activa de la misma unidad (sin distinguir
   mayúsculas), igual que ya hacía el cobro masivo. Para una cuota diferencial hay
   que usar otro concepto o corregir la cuenta existente.
5. El Panel ya no cuenta cuentas anuladas como pendientes. Administrativo puede ver
   el historial pero no corregir ni anular.

Migraciones nuevas: `financiera/0005_correccioncuentacobro.py` y
`notificaciones/0002_alter_notificacion_tipo.py` (escritas a mano; confirmar con
`python manage.py makemigrations --check`). Pruebas nuevas: 7 (`CorreccionCuentasTests`
6, `LectorQrCamaraTests` 1), **pendientes de ejecutar**.

## Cambios de la versión v8 (24 de noviembre de 2026)

Módulo de **movimientos de inventario** con trazabilidad y documentos:

1. **Salida:** Administrador y Administrativo sacan unidades de la ubicación base
   de un ítem hacia otra ubicación (p. ej. 120 de 500 sillas al Salón A para un
   evento). Se descuenta lo disponible, se registra quién recibe, el motivo o
   evento y se genera el documento `SAL-000001`.
2. **Retorno:** cada salida puede devolverse total o parcialmente a su ubicación
   inicial; el sistema impide devolver más de lo pendiente y genera el documento
   de entrada `ENT-000001`.
3. **Documentos:** cada movimiento tiene una página imprimible (imprimir o guardar
   como PDF desde el navegador) con campos de nombre, cédula, fecha y firma de
   quien entrega y de quien recibe. El archivo firmado (JPG, PNG o PDF, máx. 5 MB)
   se adjunta al movimiento y se guarda en el almacenamiento privado; solo el
   Administrador puede reemplazarlo.
4. **Trazabilidad:** historial de movimientos por ítem o general, con filtros por
   tipo y por salidas pendientes de retorno; la lista de inventario muestra
   disponible, fuera y total.
5. **Administrador:** corrige datos del ítem (nombre, categoría, cantidad,
   mínimo, ubicación, estado) y registra **ingresos** (compra, donación,
   reposición). Si cambia la cantidad, exige motivo y queda un **ajuste** en el
   historial. El Administrativo no corrige ítems ni registra ingresos.
6. Se corrigió el formulario rápido de cantidad (recibía texto y fallaba) y se
   restringió al Administrador. Menú **Inventario** para Administrador y
   Administrativo.

Detalles: nueva migración `inventario/0005_movimientoinventario.py` (escrita a mano,
sin ejecutar `makemigrations`; confirmar con `python manage.py makemigrations --check`).
Las salidas descuentan la cantidad disponible, por lo que un ítem puede aparecer
bajo el mínimo en el Panel mientras está prestado. Pruebas nuevas: 7
(`MovimientosInventarioTests`), **pendientes de ejecutar**.

## Cambios de la versión v7 (23 de noviembre de 2026)

Correcciones de privacidad, permisos y operación detectadas al revisar el kit v6:

1. **Visitas (Seguridad):** el residente ya no ve las visitas de todo el
   conjunto. Solo ve las de la(s) unidad(es) donde tiene una residencia activa
   (incluidas las registradas por otros residentes de la misma unidad). Vigilante,
   Administrativo y Administrador siguen viendo todas las de su copropiedad.
2. **Cobro masivo (Cuentas de cobro):** nuevo botón *Cobro masivo* para
   Administrador y Administrativo. Genera la misma cuenta (p. ej. cuota de
   administración) para todas las unidades de una copropiedad en una sola
   transacción. Factura una vez por unidad (propietario, si no hay arrendatario,
   si no familiar), omite unidades que ya tienen esa cuenta con el mismo concepto
   y vencimiento, e informa las unidades sin residente activo. Exige confirmación.
   La creación individual se conserva como *Nueva cuenta individual* para cuotas
   diferenciales.
3. **PQR:** se añadió el enlace *PQR* al menú de Residente, Administrativo y
   Administrador (antes solo se llegaba por URL o por el Panel).
4. **PQR y Vigilante:** se retiró el acceso del Vigilante a las PQR (web y API
   `/pqrs/`), porque exponían quejas y datos personales sin necesidad operativa.
5. **PQR y Administrativo:** el rol Administrativo ahora puede consultar PQR
   (antes el Panel mostraba el enlace pero la vista respondía 403). Responder y
   cerrar sigue siendo exclusivo del Administrador.
6. **Vigilantes:** la lista ya no muestra el documento de identidad a Residentes
   ni a Vigilantes; solo a Administrador y Administrativo.

Pruebas: se añadieron 12 pruebas automatizadas (`seguridad` 4, `financiera` 5,
`pqrs` 3). **Aún no se han ejecutado**: el entorno donde se prepararon los
cambios no tenía Django instalado. Ejecutar `python manage.py test` antes de
dar por cerrada la versión. No hay migraciones nuevas.

## Estado por componente

| Componente | Estado actual | Evidencia | Pendiente |
|---|---|---|---|
| Django y módulos | Cobro masivo de administración, privacidad de visitas por unidad, pagos reportados por residentes, comunicados con emergencia, reservas pagadas con disponibilidad y visitas QR; aislamiento multi-copropiedad | `manage.py test`: 148 pruebas OK (SQLite y MariaDB 10.11); `manage.py check`, migraciones y Pyflakes limpios | Completar recorrido visual CRUD y de cámara por rol; repetir la concurrencia en MySQL 8.4 |
| Laragon/MySQL | Migraciones anteriores aplicadas tras respaldos; cambios actuales no aplicados al MySQL local | Migraciones y suite completa verificadas en MariaDB 10.11 (148 pruebas, concurrencia incluida) | Aplicar y verificar las migraciones nuevas en el MySQL local y repetir la concurrencia en MySQL 8.4; no ejecutar datos demo en la base real |
| API v1 | JWT, paginación, permisos por rol/propiedad y endpoints documentados para módulos API | Incluida en las 148 pruebas Django; esta fase no cambió rutas API ni `docs/api-v1.md` | Completar una matriz manual HTTP de 200/401/403/400 por endpoint y rol |
| Express | Hash bcrypt, roles granulares, restricciones de registro/usuarios, cierre SIGINT/SIGTERM y cuentas demo excluidas de entornos no dev/test | `npm test`: 72 aserciones OK; `npm audit`: 0 vulnerabilidades tras actualizar `minimatch` | Mantener Node.js 20 o 22+ para la versión segura de `minimatch` |
| App Android | Integrada con Django/JWT; APK debug compilado | `gradlew.bat assembleDebug` exitoso: `app-movil/app/build/outputs/apk/debug/app-debug.apk` | Flujo no verificado visualmente en emulador/dispositivo; PQR y Comunicados móviles no implementados |
| Docker | Compose definido y configuración sintáctica válida | `docker compose config --quiet` pasó con variables temporales | Docker Engine no estaba disponible; `docker compose up --build` no ejecutado |
| Documentación | README, API, arquitectura, seguridad, requisitos, historias, diagramas UML/MER, wireframes, plan de pruebas, guion de presentación, evidencias y manuales Word | Documentación Markdown local; cuatro capturas en `evidencias/`; tres incluidas en el manual de usuario | Añadir las tres capturas faltantes del manual de usuario y el MER al manual técnico; grabar video, preparar diapositivas visuales y validar Drive/repositorio |

## Pruebas registradas

| Prueba | Resultado |
|---|---|
| `python manage.py check` | Sin problemas |
| `python manage.py makemigrations --check --dry-run` | No hay cambios de migración pendientes |
| `python manage.py check --deploy --fail-level WARNING` con variables temporales seguras | Sin advertencias bloqueantes |
| `python manage.py test` (entorno virtual del proyecto) | 148 pruebas, 0 fallidas en SQLite (3 omitidas) y en MariaDB 10.11 (resultado de la v6) |
| Pruebas nuevas de la v7 (12) | Ejecutadas el 26-nov-2026: pasan |
| Pruebas nuevas de la v8 (7) | Ejecutadas el 26-nov-2026: pasan |
| Pruebas nuevas de la v9 (7) | Ejecutadas el 26-nov-2026: pasan |
| Pruebas nuevas de la v10 (4) | Ejecutadas el 26-nov-2026: pasan |
| Migración MySQL aislada desde cero | 36 tablas en una validación anterior; las migraciones actuales se aplicaron desde cero en MariaDB 10.11 |
| `crear_administrador` + `crear_datos_demo` + `runserver` en MySQL aislado | Comandos correctos; health API HTTP 200 |
| `npm test` | 72 aserciones, 0 fallidas |
| `npm audit` | 0 vulnerabilidades con Node.js 24.18.0 y el override compatible de `minimatch` |
| Pyflakes en apps modificadas | 0 avisos |
| Gradle `assembleDebug` | Build exitoso; advertencias no bloqueantes de Java source/target 8 y deprecaciones Gradle |
| Docker Compose | Configuración validada; servicio no ejecutado por falta del daemon |

## Riesgos y pendientes de producción

1. Antes de desplegar, sustituir/rotar las claves y credenciales locales por
   secretos fuertes propios del entorno; no se modificó ni se publicó `.env`.
2. No exponer Express: su almacenamiento es volátil y conserva endpoints de
   lectura pública propios del prototipo.
3. Ejecutar validación visual de Android y de la interfaz web con cuentas
   ficticias de todos los roles.
4. Iniciar Docker Engine y completar el despliegue de prueba, healthchecks,
   logs y flujo TLS.
5. Confirmar permisos y confirmaciones de eliminación de cada módulo, y
   actualizar el plan manual con los resultados realmente observados.
6. Completar publicación del repositorio/Drive, capturas restantes, video,
   recorrido Android y prueba Docker cuando se disponga del entorno.
7. Revisar visualmente (la suite de 179 pruebas ya pasa),
   con cuentas ficticias, el cobro masivo, la lista de visitas de un residente y
   el menú PQR por rol, el flujo salida → documento → adjunto → retorno de inventario,
   la corrección/anulación de una cuenta y el lector QR con una cámara real por HTTPS.
8. Tomar capturas nuevas con el sistema en marcha (Validar QR con cámara, cobro
   masivo, corrección de cuentas, inventario con documentos) y regenerar el Manual
   de usuario; contrastar el esquema SQL y el diccionario con la base migrada.

## Revisión CRUD y paginación

Se añadieron páginas de 20 registros en los seis listados Django que no tenían
paginación y se reutilizó el control compartido de navegación. Sus listas y
formularios ahora extienden `residentes/base.html`; las acciones destructivas
disponibles en Documental y Configuración y el archivado de Comunicaciones
solicitan confirmación en el navegador.

El ciclo de vida de entidades con trazabilidad no se debe equiparar a un CRUD
genérico: las PQR se responden y cierran, las visitas registran ingreso/salida,
y los movimientos financieros deben conservarse. Proveedores e inventario
disponen de cambios de estado; no se añadió borrado físico indiscriminado. La
revisión manual por rol y la definición de reglas de edición adicionales siguen
pendientes.

## Repositorio y commits

No se crearon commits. La carpeta de Horisoft está ubicada bajo una raíz Git
que apunta al repositorio `barrioscharrisbileyner-ctrl/mi-portafolio`, no al
repositorio de Horisoft. No se añadieron ni publicaron estos archivos para
evitar enviarlos al repositorio equivocado. Antes de versionar, abrir Horisoft
como repositorio independiente o configurar la raíz/remoto correcto y revisar
el estado completo.
