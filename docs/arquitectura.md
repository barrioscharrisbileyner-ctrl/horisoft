# Arquitectura de Horisoft

## Componentes

- **Django 5.2** es el backend de referencia y contiene las reglas de negocio.
- **Django REST Framework** publica la API bajo `/api/v1/`; SimpleJWT emite
  tokens de acceso y renovación.
- **MySQL** es el motor de producción. Laragon puede proveerlo en desarrollo;
  Docker Compose define una instancia MySQL 8.4 con volumen persistente.
- **Gunicorn** ejecuta WSGI; **WhiteNoise** entrega los recursos estáticos.
- **Nginx** sirve de proxy inverso y aplica un límite de solicitudes al login.
  Compose lo enlaza a `127.0.0.1` para que un terminador TLS local y confiable
  sea quien exponga el servicio.
- **qrcode[pil]** genera en el servidor la imagen PNG de cada código QR de visita;
  **html5-qrcode** (archivo estático local, sin CDN) lo lee con la cámara.
- **Almacenamiento privado** (`private_media/`) guarda comprobantes y documentos;
  solo se descarga mediante vistas autenticadas. `horisoft/file_validation.py`
  valida extensión, firma real del archivo y tamaño máximo de 5 MB.
- **Redis** comparte el estado de throttling entre los procesos Gunicorn en
  Compose. Sin `REDIS_URL`, el entorno de desarrollo usa la caché local de
  Django.

## Aplicaciones

| App | Responsabilidad |
|---|---|
| `residentes` | Propiedad horizontal, personas, unidades y residencias |
| `usuarios` | Perfiles, roles, autenticación y permisos web |
| `reservas` | Zonas comunes, reservas, comprobantes de pago y disponibilidad JSON |
| `pqrs` | Solicitudes, quejas, reclamos y sugerencias |
| `financiera` | Cuentas de cobro (individuales y cobro masivo), correcciones y anulaciones con historial, pagos, reportes de pago con comprobante, multas y convenios de pago |
| `comunicaciones` | Comunicados por tipo y vigencia, con avisos de emergencia |
| `notificaciones` | Avisos internos por usuario (pagos, reservas pagadas, emergencias, cuentas corregidas o anuladas) y contador en el menú |
| `documental` | Documentos y descargas privadas |
| `seguridad` | Vigilantes, visitantes, autorizaciones QR, política de visitas, cámaras y vehículos |
| Panel Administrativo | Resumen operativo para Administrador y Administrativo |
| `inventario` | Elementos de inventario, movimientos (salidas, retornos, ingresos y ajustes) y documentos firmados en almacenamiento privado |
| `proveedores` | Proveedores |
| `configuracion` | Parámetros de configuración |
| `api_v1` | Serializadores, endpoints y JWT |
| `auditoria` | Eventos de solicitudes que modifican datos |

Cada aplicación conserva sus modelos, servicios, formularios/vistas y pruebas.
Las migraciones se mantienen en el repositorio y deben revisarse antes de
aplicarlas en una base con datos reales.

## Flujo de una solicitud

1. Nginx recibe la petición y, para el endpoint de login, aplica su límite por
   IP.
2. Gunicorn entrega la petición a Django; los controles de sesión/CSRF aplican
   a la interfaz web y JWT a la API.
3. Las vistas aplican rol y las reglas de acceso del dominio.
4. Los servicios/modelos validan datos y ejecutan transacciones cuando hay
   efectos contables o reservas concurrentes. Pagos, reservas y QR usan
   `select_for_update`; SQLite no aplica ese bloqueo, por lo que las tres pruebas
   de concurrencia se omiten allí y se ejecutan sobre MySQL con
   `HORISOFT_TEST_DATABASE=mysql` (perfil `test` de Docker Compose y trabajo
   `mysql-concurrency` de CI). Se verificaron en MariaDB 10.11; falta repetirlas
   en MySQL 8.4.
5. El middleware registra método, ruta, actor y código HTTP para solicitudes
   de escritura, sin guardar el cuerpo de la petición.

## Diagrama de componentes

```mermaid
flowchart LR
    Browser[Navegador web] -->|Sesión + CSRF| Nginx
    Android[App Android] -->|HTTPS + JWT| Nginx
    Nginx --> Gunicorn[Gunicorn / WSGI]
    Gunicorn --> Django[Django: vistas, permisos y reglas]
    Android -->|API v1| DRF[DRF + SimpleJWT]
    DRF --> Django
    Django --> ORM[Django ORM]
    ORM --> MySQL[(MySQL)]
    Django --> PrivateMedia[Almacenamiento privado: comprobantes y documentos]
    Django --> QR[qrcode: imagen PNG de la visita]
    Django --> Audit[Middleware de auditoría]
    Django --> Redis[(Redis opcional)]
    Static[WhiteNoise: estáticos] --> Browser
    Prototype[Express: prototipo aislado] -. no comparte datos .- Django
```

## Alcance de aislamiento por copropiedad

`UnidadResidencial` y los catálogos de zonas, comunicaciones, documentos,
vigilantes, inventario, proveedores y configuración pertenecen a una
`PropiedadHorizontal`. Reservas, PQR, cuentas, reportes de pago, autorizaciones QR y visitantes obtienen la
copropiedad mediante sus relaciones con `ZonaComun` o `Residencia`.

`AccesoPropiedad` asigna a los usuarios no residentes sus copropiedades. El
acceso de los residentes se deriva de sus residencias activas. Las vistas,
formularios, endpoints API y listados del administrador filtran por ese
ámbito; las operaciones sobre registros ajenos responden como no encontrados.
Los superusuarios conservan acceso global para tareas de soporte.

Las migraciones agregan inicialmente las claves como anulables, asignan los
datos existentes solo cuando la asignación sea inequívoca y después las
convierten en obligatorias. Si hay varias copropiedades y quedan filas sin
asignar, la migración se detiene con un error explícito para permitir una
asignación manual antes de reintentarla. Realiza una copia de seguridad antes
de ejecutarlas en una base con datos reales.
