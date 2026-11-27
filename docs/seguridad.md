# Controles de seguridad

## Configuración y secretos

- Django carga `.env` desde la carpeta del proyecto; variables del proceso
  tienen prioridad.
- En `DJANGO_ENV=production` el arranque exige una clave de al menos 50
  caracteres y `DJANGO_ALLOWED_HOSTS`.
- Mantén `.env`, respaldos, datos personales y claves fuera del control de
  versiones. La cuenta de base de datos de producción debe tener permisos
  mínimos y una contraseña propia. Usa el usuario `horisoft_app`, nunca
  `root`; limítalo al host de aplicación y otorga solo los permisos sobre el
  esquema Horisoft que requiere la instalación y las migraciones.
- `crear_datos_demo` requiere `DEBUG=True` o la opción explícita
  `--confirmar`. En `DJANGO_ENV=production` siempre exige `--confirmar`,
  incluso si alguien habilitó DEBUG por error. No lo ejecutes sobre una base
  real con información de residentes.
- Ejecuta `manage.py check --deploy --fail-level WARNING` antes de desplegar.

## Autenticación y solicitudes

- La API usa JWT con tokens de acceso de 15 minutos y renovación rotativa.
- El login está limitado por DRF y el proxy Nginx; el refresh también tiene un
  límite específico.
- En Docker, Redis proporciona caché compartida para las cuotas de DRF.
  En desarrollo sin Redis, el fallback en memoria no comparte cuotas entre
  procesos.
- DRF pagina las listas a 20 elementos. Las vistas web mantienen CSRF y
  autenticación de sesión.
- Los permisos API son por rol y copropiedad. Las relaciones seleccionables en
  los endpoints también se limitan a las copropiedades autorizadas.
- Los usuarios administrativos reciben accesos explícitos mediante
  `AccesoPropiedad`; residentes solo heredan acceso de sus residencias activas.
  Las vistas, formularios, API y administración aplican el mismo alcance.
- El acceso de compatibilidad sin fila `AccesoPropiedad` solo se concede si
  existe exactamente una copropiedad. Al crear la segunda, asigna accesos
  explícitos a la copropiedad existente antes de crearla, para evitar
  ambigüedades o perder accesos.

## Auditoría

`auditoria.AuditEvent` conserva actor, método, ruta, código de respuesta y
fecha para peticiones de escritura. No registra contraseñas, tokens ni cuerpos
de formulario. Como los eventos no guardan una copropiedad, solo un
superusuario puede consultarlos; no se pueden crear, modificar ni borrar desde
la interfaz de administración.

## Archivos

- El módulo documental acepta PDF de hasta 10 MiB y valida extensión y firma.
- Los comprobantes de pagos y reservas aceptan JPG, PNG o PDF de hasta 5 MB;
  extensión, firma y tamaño se validan y el nombre de archivo es aleatorio.
- Los archivos están en `MEDIA_ROOT` privado; no se publican con una URL de
  almacenamiento. La descarga pasa por una vista protegida por rol, se entrega
  como adjunto y usa `X-Content-Type-Options: nosniff`.
- Los enlaces externos deben usar HTTPS. Mantén el límite de Nginx coherente
  con el tamaño máximo y el overhead multipart.

## Visitas con código QR

- El token de autorización se genera con un generador criptográfico y se
  consume una sola vez dentro de una transacción con bloqueo de fila.
- La política se aplica por copropiedad y unidad. Solo residentes con
  residencia activa propia pueden generar autorizaciones; solo Administrador,
  Administrativo y Vigilante validan ingresos.
- El lector `html5-qrcode` se sirve desde un archivo estático local, sin CDN.
  La cámara del navegador requiere HTTPS o `localhost`; el campo manual queda
  disponible como respaldo.
- El PNG se genera en el servidor y la vista exige sesión de residente y
  propiedad de la autorización. No existe una URL pública de media para el QR.
- Los intentos guardan una huella SHA-256 del token y el resultado, nunca el
  valor original. El listado de intentos está limitado al Administrador y a
  sus copropiedades asignadas.

## Privacidad de datos personales entre roles

- **Visitantes:** el Residente solo ve las visitas registradas contra la(s)
  unidad(es) donde tiene una residencia activa. Nombres y documentos de
  visitantes de otras unidades no se exponen. Administrador, Administrativo y
  Vigilante ven las de su copropiedad.
- **PQR:** pueden consultarlas el Administrador y el Administrativo; el Residente
  solo las suyas. El Vigilante no tiene acceso (web ni API).
- **Vigilantes:** el documento de identidad solo se muestra a Administrador y
  Administrativo.
- **Inventario:** los movimientos y sus documentos solo los ven Administrador y
  Administrativo de la copropiedad del ítem (otra copropiedad responde 404). Los
  documentos firmados se guardan en el almacenamiento privado con nombre aleatorio,
  se validan por extensión, tamaño (5 MB) y firma del archivo, y se descargan solo
  a través de una vista autenticada.
- **Cuentas de cobro:** solo el Administrador corrige o anula; el Administrativo
  solo consulta el historial. Las cuentas no se borran: la anulación deja el rastro
  completo (autor, fecha, observación y valores antes y después).
- **Cámara del lector QR:** el navegador solo permite abrir la cámara en HTTPS o
  localhost, y siempre pide permiso al usuario. La página no guarda imágenes: el
  video se procesa en el propio dispositivo y solo se envía el texto del código.
- Todo filtrado se hace en el servidor (consulta y permisos de la vista), no
  ocultando datos en la plantilla.

## Avisos internos

- Cada aviso pertenece a un usuario y a una copropiedad; solo su destinatario puede verlo o marcarlo como leído, y no se muestran avisos de copropiedades a las que el usuario no tiene acceso.
- El enlace de un aviso debe ser una ruta interna (comienza con `/` y no con `//`); se rechazan enlaces externos.
- Los avisos no contienen comprobantes ni datos bancarios; solo el tipo, un mensaje breve y, cuando corresponde, el motivo del rechazo.

## Base de datos y despliegue

- Haz un respaldo antes de aplicar migraciones o restaurar datos.
- El servicio web no migra automáticamente al arrancar; usa el perfil
  `maintenance` explícitamente después de respaldar.
- El puerto HTTP de Compose escucha en loopback. Expón el servicio solo a
  través de un terminador TLS confiable y configura `X-Forwarded-Proto`.
- En producción, mantén `DJANGO_SECURE_SSL_REDIRECT=True`,
  `DJANGO_SESSION_COOKIE_SECURE=True`, `DJANGO_CSRF_COOKIE_SECURE=True` y
  `DJANGO_SECURE_HSTS_SECONDS` en al menos un año cuando el dominio esté
  listo para HTTPS. En desarrollo local Django conserva HTTP y cookies no
  seguras para `localhost`; no copies esos valores al entorno productivo.
- Revisa `docker compose logs` y conserva los respaldos fuera del volumen de
  base de datos.

## Migración a aislamiento multi-copropiedad

Las migraciones asignan automáticamente filas antiguas sin copropiedad solo
cuando hay exactamente una copropiedad. Si hay más de una, asigna manualmente
los registros de catálogo, las personas y los accesos de usuarios no
residentes antes de reintentar `manage.py migrate`. Las tablas nuevas quedan
creadas por las migraciones previas antes de que falle la migración de
asignación. En el shell de Django, asigna cada registro de catálogo con
`obj.propiedad_horizontal = propiedad` y guarda; para personas usa
`persona.propiedades.add(propiedad)` y para usuarios no residentes crea su
`AccesoPropiedad` correspondiente. No apliques la migración en producción sin
respaldo ni ignores un error de asignación.
