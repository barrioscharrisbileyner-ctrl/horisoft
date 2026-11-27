# Modelo de datos Horisoft

Diagramas basados en los modelos Django instalados y sus claves foráneas. El
esquema físico vigente lo determinan las migraciones; vuelve a contrastar este
documento después de cambiar modelos o migraciones. Las tablas `auth_*`,
`django_*` y `token_blacklist_*` son de Django/DRF, no entidades de negocio.

## Diagrama de clases

Se muestran los 30 modelos propios (29 de dominio y `AuditEvent`) y sus atributos principales;
`User` corresponde al modelo de autenticación de Django y se representa aparte.
Se omiten campos de auditoría rutinarios en varias clases; las operaciones indicadas son
reglas de negocio implementadas, no métodos CRUD genéricos del ORM.

```mermaid
classDiagram
    class PropiedadHorizontal {
        +id_ph
        +nombre
        +nit
    }
    class Persona {
        +id_persona
        +numero_documento
        +nombre
        +telefono
        +email
    }
    class UnidadResidencial {
        +id_unidad
        +numero_unidad
        +tipo_unidad
    }
    class Residencia {
        +id_residencia
        +rol
        +fecha_inicio
        +activo
    }
    class AccesoPropiedad {
        +usuario_id
        +propiedad_horizontal_id
        +creado
    }
    class PerfilUsuario {
        +user_id
        +rol
        +persona_id
    }
    class ZonaComun {
        +id_zona
        +nombre
        +capacidad
        +costo_reserva
        +estado
        +clean()
    }
    class Reserva {
        +id_reserva
        +fecha
        +hora_inicio
        +hora_fin
        +estado
        +valor_a_pagar
        +estado_pago
        +comprobante privado
        +hay_cruce()
        +clean()
    }
    class Pqr {
        +id_pqr
        +tipo
        +asunto
        +estado
        +respuesta
    }
    class CuentaCobro {
        +id_cuenta
        +concepto
        +valor
        +valor_pagado
        +estado
        +activo
    }
    class CorreccionCuentaCobro {
        +id_correccion
        +accion
        +observacion
        +datos_anteriores
        +datos_nuevos
    }
    class Pago {
        +id_pago
        +valor_pagado
        +metodo_pago
        +referencia
    }
    class ReportePago {
        +valor_reportado
        +fecha_pago
        +metodo_pago
        +comprobante privado
        +estado
        +motivo_rechazo
    }
    class Multa {
        +id
        +concepto
        +valor
        +estado
    }
    class ConvenioPago {
        +id
        +cuotas
        +valor_cuota
        +estado
    }
    class Comunicado {
        +id_comunicado
        +titulo
        +tipo
        +fecha_evento
        +vigencia_hasta
        +dirigido_a
        +estado
    }
    class Documento {
        +id_documento
        +titulo
        +tipo
        +url_archivo
        +archivo
    }
    class Vigilante {
        +id_vigilante
        +documento
        +turno
        +estado
    }
    class Visitante {
        +id_visita
        +documento
        +motivo
        +origen
        +registrado_por
        +hora_ingreso
        +hora_salida
        +estado
    }
    class PoliticaVisitas {
        +hora_inicio_generacion
        +hora_fin_generacion
        +max_qr_activos_por_unidad
        +antelacion_maxima_horas
        +duracion_maxima_horas
    }
    class AutorizacionVisita {
        +nombre_visitante
        +documento
        +placa
        +valido_desde
        +valido_hasta
        +token único
        +estado
    }
    class IntentoValidacionQR {
        +huella_token
        +tipo
        +resultado
        +fecha
    }
    class Camara {
        +id
        +ubicacion
        +estado
    }
    class Vehiculo {
        +id
        +placa
        +tipo
    }
    class ItemInventario {
        +id_item
        +nombre
        +cantidad
        +cantidad_minima
        +estado
    }
    class MovimientoInventario {
        +id_movimiento
        +tipo
        +cantidad
        +cantidad_antes
        +cantidad_despues
        +ubicacion_origen
        +ubicacion_destino
        +motivo
        +documento_firmado
    }
    class Proveedor {
        +id_proveedor
        +nit
        +servicio
        +estado
    }
    class ParametroConfiguracion {
        +id
        +clave
        +valor
    }
    class Notificacion {
        +id
        +tipo
        +mensaje
        +enlace
        +leida
        +fecha
    }
    class User {
        +id
        +username
        +email
    }
    class AuditEvent {
        +id
        +method
        +path
        +status_code
        +created_at
    }

    PropiedadHorizontal "1" --> "0..*" UnidadResidencial
    PropiedadHorizontal "1" --> "0..*" ZonaComun
    PropiedadHorizontal "0..*" -- "0..*" Persona : propiedades
    PropiedadHorizontal "1" --> "0..*" AccesoPropiedad
    User "1" --> "0..*" AccesoPropiedad
    User "1" --> "0..1" PerfilUsuario
    Persona "0..1" --> "0..1" PerfilUsuario
    Persona "1" --> "0..*" Residencia
    UnidadResidencial "1" --> "0..*" Residencia
    ZonaComun "1" --> "0..*" Reserva
    Residencia "1" --> "0..*" Reserva
    Residencia "1" --> "0..*" Pqr
    Residencia "1" --> "0..*" CuentaCobro
    Residencia "1" --> "0..*" Multa
    CuentaCobro "1" --> "0..*" Pago
    CuentaCobro "1" --> "0..*" ReportePago
    CuentaCobro "1" --> "0..*" ConvenioPago
    CuentaCobro "1" --> "0..*" CorreccionCuentaCobro
    User "0..1" --> "0..*" CorreccionCuentaCobro : realiza
    User "1" --> "0..*" ReportePago : revisa
    PropiedadHorizontal "1" --> "0..*" Comunicado
    PropiedadHorizontal "1" --> "0..*" Documento
    User "1" --> "0..*" Comunicado : autor
    User "1" --> "0..*" Documento : responsable
    PropiedadHorizontal "1" --> "0..*" Vigilante
    Residencia "1" --> "0..*" Visitante
    Vigilante "0..1" --> "0..*" Visitante
    User "0..1" --> "0..*" Visitante : valida
    PropiedadHorizontal "1" --> "0..1" PoliticaVisitas
    Residencia "1" --> "0..*" AutorizacionVisita
    User "0..1" --> "0..*" AutorizacionVisita : crea
    AutorizacionVisita "0..*" --> "0..1" Visitante : consume
    PropiedadHorizontal "1" --> "0..*" IntentoValidacionQR
    AutorizacionVisita "0..1" --> "0..*" IntentoValidacionQR
    User "0..1" --> "0..*" IntentoValidacionQR : valida
    ZonaComun "0..1" --> "0..*" Camara
    Residencia "1" --> "0..*" Vehiculo
    PropiedadHorizontal "1" --> "0..*" ItemInventario
    ItemInventario "1" --> "0..*" MovimientoInventario
    MovimientoInventario "0..1" --> "0..*" MovimientoInventario : retornos
    User "0..1" --> "0..*" MovimientoInventario : registra
    PropiedadHorizontal "1" --> "0..*" Proveedor
    PropiedadHorizontal "1" --> "0..*" ParametroConfiguracion
    User "1" --> "0..*" AuditEvent : actor
    User "1" --> "0..*" Notificacion : recibe
    PropiedadHorizontal "1" --> "0..*" Notificacion : delimita
```

## Modelo entidad-relación

`PK` es clave primaria y `FK` clave foránea. Django crea una tabla intermedia
para la relación muchos-a-muchos Persona–PropiedadHorizontal.

```mermaid
erDiagram
    residentes_propiedadhorizontal {
        int id_ph PK
        varchar nombre
        varchar nit
    }
    residentes_persona {
        int id_persona PK
        varchar numero_documento UK
        varchar nombre
        varchar telefono
        varchar email
    }
    residentes_persona_propiedades {
        int persona_id FK
        int propiedadhorizontal_id FK
    }
    residentes_unidadresidencial {
        int id_unidad PK
        varchar numero_unidad
        varchar tipo_unidad
        int id_ph FK
    }
    residentes_residencia {
        int id_residencia PK
        int id_persona FK
        int id_unidad FK
        varchar rol
        date fecha_inicio
        boolean activo
    }
    residentes_accesopropiedad {
        bigint id PK
        int user_id FK
        int propiedad_horizontal_id FK
    }
    usuarios_perfilusuario {
        bigint id PK
        int user_id FK
        int persona_id FK
        varchar rol
    }
    auth_user {
        int id PK
        varchar username
        varchar email
    }
    reservas_zonacomun {
        int id_zona PK
        varchar nombre
        int capacidad
        int costo_reserva
        varchar estado
        int propiedad_horizontal_id FK
    }
    reservas_reserva {
        int id_reserva PK
        int id_zona FK
        int id_residencia FK
        date fecha
        time hora_inicio
        time hora_fin
        varchar estado
        int valor_a_pagar
        varchar estado_pago
        varchar comprobante_privado
    }
    pqrs_pqr {
        int id_pqr PK
        int residencia_id FK
        varchar tipo
        varchar asunto
        varchar estado
    }
    financiera_cuentacobro {
        int id_cuenta PK
        int residencia_id FK
        decimal valor
        decimal valor_pagado
        varchar estado
    }
    financiera_correccioncuentacobro {
        int id_correccion PK
        int cuenta_id FK
        int realizado_por_id FK
        varchar accion
        text observacion
        json datos_anteriores
        json datos_nuevos
        datetime fecha
    }
    financiera_pago {
        int id_pago PK
        int cuenta_id FK
        int registrado_por_id FK
        decimal valor_pagado
        datetime fecha_pago
    }
    financiera_reportepago {
        bigint id PK
        int cuenta_id FK
        decimal valor_reportado
        date fecha_pago
        varchar metodo_pago
        varchar comprobante_privado
        varchar estado
        int revisado_por_id FK
    }
    financiera_multa {
        bigint id PK
        int residencia_id FK
        decimal valor
        varchar estado
    }
    financiera_conveniopago {
        bigint id PK
        int cuenta_id FK
        int cuotas
        decimal valor_cuota
        varchar estado
    }
    comunicaciones_comunicado {
        int id_comunicado PK
        int autor_id FK
        int propiedad_horizontal_id FK
        varchar titulo
        varchar tipo
        datetime fecha_evento
        date vigencia_hasta
        varchar dirigido_a
        varchar estado
    }
    documental_documento {
        int id_documento PK
        int responsable_id FK
        int propiedad_horizontal_id FK
        varchar titulo
        varchar tipo
        varchar archivo
    }
    seguridad_vigilante {
        int id_vigilante PK
        int propiedad_horizontal_id FK
        varchar documento
        varchar estado
    }
    seguridad_visitante {
        int id_visita PK
        int residencia_id FK
        int vigilante_id FK nullable
        int registrado_por_id FK nullable
        varchar origen
        datetime hora_ingreso
        datetime hora_salida
        varchar estado
    }
    seguridad_politicavisitas {
        bigint id PK
        int propiedad_horizontal_id FK UK
        time hora_inicio_generacion
        time hora_fin_generacion
        smallint max_qr_activos_por_unidad
        smallint antelacion_maxima_horas
        smallint duracion_maxima_horas
    }
    seguridad_autorizacionvisita {
        bigint id PK
        int residencia_id FK
        int creada_por_id FK nullable
        int visita_id FK nullable
        varchar token UK
        datetime valido_desde
        datetime valido_hasta
        varchar estado
    }
    seguridad_intentovalidacionqr {
        bigint id PK
        int propiedad_horizontal_id FK
        int autorizacion_id FK nullable
        int usuario_id FK nullable
        varchar huella_token
        varchar tipo
        varchar resultado
        datetime fecha
    }
    seguridad_camara {
        bigint id PK
        int zona_id FK
        varchar ubicacion
        varchar estado
    }
    seguridad_vehiculo {
        bigint id PK
        int residencia_id FK
        varchar placa
        varchar tipo
    }
    inventario_iteminventario {
        int id_item PK
        int propiedad_horizontal_id FK
        varchar nombre
        int cantidad
        int cantidad_minima
    }
    inventario_movimientoinventario {
        int id_movimiento PK
        int item_id FK
        int salida_relacionada_id FK
        int registrado_por_id FK
        varchar tipo
        int cantidad
        int cantidad_antes
        int cantidad_despues
        varchar ubicacion_origen
        varchar ubicacion_destino
        varchar motivo
        varchar documento_firmado
    }
    proveedores_proveedor {
        int id_proveedor PK
        int propiedad_horizontal_id FK
        varchar nit
        varchar nombre
        varchar estado
    }
    configuracion_parametroconfiguracion {
        bigint id PK
        int propiedad_horizontal_id FK
        varchar clave
        text valor
    }
    notificaciones_notificacion {
        bigint id PK
        int usuario_id FK
        int propiedad_horizontal_id FK
        varchar tipo
        text mensaje
        varchar enlace
        boolean leida
        datetime fecha
    }
    auditoria_auditevent {
        bigint id PK
        int actor_id FK
        varchar method
        varchar path
        int status_code
        datetime created_at
    }

    residentes_propiedadhorizontal ||--o{ residentes_unidadresidencial : contiene
    residentes_propiedadhorizontal ||--o{ reservas_zonacomun : administra
    residentes_propiedadhorizontal ||--o{ residentes_persona_propiedades : relaciona
    residentes_persona ||--o{ residentes_persona_propiedades : pertenece
    residentes_persona ||--o{ residentes_residencia : tiene
    residentes_unidadresidencial ||--o{ residentes_residencia : ocupa
    auth_user ||--o| usuarios_perfilusuario : posee
    residentes_persona ||--o| usuarios_perfilusuario : vincula
    auth_user ||--o{ residentes_accesopropiedad : recibe
    residentes_propiedadhorizontal ||--o{ residentes_accesopropiedad : autoriza
    reservas_zonacomun ||--o{ reservas_reserva : agenda
    residentes_residencia ||--o{ reservas_reserva : solicita
    residentes_residencia ||--o{ pqrs_pqr : radica
    residentes_residencia ||--o{ financiera_cuentacobro : genera
    financiera_cuentacobro ||--o{ financiera_pago : recibe
    financiera_cuentacobro ||--o{ financiera_correccioncuentacobro : corrige
    auth_user o|--o{ financiera_correccioncuentacobro : realiza
    financiera_cuentacobro ||--o{ financiera_reportepago : recibe
    financiera_cuentacobro ||--o{ financiera_conveniopago : acuerda
    residentes_residencia ||--o{ financiera_multa : causa
    auth_user ||--o{ financiera_pago : registra
    auth_user o|--o{ financiera_reportepago : revisa
    auth_user ||--o{ comunicaciones_comunicado : publica
    residentes_propiedadhorizontal ||--o{ comunicaciones_comunicado : delimita
    auth_user ||--o{ documental_documento : responde
    residentes_propiedadhorizontal ||--o{ documental_documento : delimita
    residentes_propiedadhorizontal ||--o{ seguridad_vigilante : asigna
    residentes_residencia ||--o{ seguridad_visitante : recibe
    seguridad_vigilante o|--o{ seguridad_visitante : registra
    auth_user o|--o{ seguridad_visitante : valida
    residentes_propiedadhorizontal ||--o| seguridad_politicavisitas : configura
    residentes_residencia ||--o{ seguridad_autorizacionvisita : autoriza
    auth_user o|--o{ seguridad_autorizacionvisita : crea
    seguridad_visitante ||--o{ seguridad_autorizacionvisita : consume
    residentes_propiedadhorizontal ||--o{ seguridad_intentovalidacionqr : registra
    seguridad_autorizacionvisita o|--o{ seguridad_intentovalidacionqr : intenta
    auth_user o|--o{ seguridad_intentovalidacionqr : valida
    reservas_zonacomun o|--o{ seguridad_camara : ubica
    residentes_residencia ||--o{ seguridad_vehiculo : registra
    residentes_propiedadhorizontal ||--o{ inventario_iteminventario : posee
    inventario_iteminventario ||--o{ inventario_movimientoinventario : mueve
    inventario_movimientoinventario o|--o{ inventario_movimientoinventario : retorna
    auth_user o|--o{ inventario_movimientoinventario : registra
    residentes_propiedadhorizontal ||--o{ proveedores_proveedor : contrata
    residentes_propiedadhorizontal ||--o{ configuracion_parametroconfiguracion : configura
    auth_user ||--o{ auditoria_auditevent : actua
    auth_user ||--o{ notificaciones_notificacion : recibe
    residentes_propiedadhorizontal ||--o{ notificaciones_notificacion : delimita
```

## Modelo relacional y reglas

| Área | Tablas de dominio | Restricción o relación relevante |
|---|---|---|
| Copropiedad y residentes | `residentes_propiedadhorizontal`, `residentes_persona`, `residentes_unidadresidencial`, `residentes_residencia`, `residentes_accesopropiedad`, `usuarios_perfilusuario` | Documento de persona único; unidad única por copropiedad; acceso usuario-copropiedad único; residencia une persona y unidad. |
| Zonas y reservas | `reservas_zonacomun`, `reservas_reserva` | Nombre de zona único por copropiedad; índice zona-fecha; la reserva conserva precio, estado de verificación y comprobante privado. |
| Atención y finanzas | `pqrs_pqr`, `financiera_cuentacobro`, `financiera_correccioncuentacobro`, `financiera_pago`, `financiera_reportepago`, `financiera_multa`, `financiera_conveniopago` | Reportes y pagos enlazan a cuenta; reportes conservan comprobante privado, estado y revisión; pagos aprobados conservan su inmutabilidad. Las correcciones y anulaciones de cuentas quedan en `financiera_correccioncuentacobro` (estado anterior y nuevo, autor y observación obligatoria); una cuenta anulada conserva su fila con `activo` en falso. |
| Comunicaciones y documentos | `comunicaciones_comunicado`, `documental_documento` | Comunicados guardan tipo, evento y vigencia; ambos dominios delimitados por copropiedad. |
| Seguridad | `seguridad_vigilante`, `seguridad_visitante`, `seguridad_politicavisitas`, `seguridad_autorizacionvisita`, `seguridad_intentovalidacionqr`, `seguridad_camara`, `seguridad_vehiculo` | QR se consume una vez y crea visita; la política es por copropiedad; los intentos guardan huella de token y resultado, nunca el token. Vigilante puede ser nulo si valida otro rol. |
| Operación | `inventario_iteminventario`, `inventario_movimientoinventario`, `proveedores_proveedor`, `configuracion_parametroconfiguracion` | Catálogos delimitados por copropiedad. Cada salida, retorno, ingreso o ajuste de inventario queda en `inventario_movimientoinventario` con cantidades antes y después, ubicaciones y documento firmado; un retorno apunta a su salida y no puede superar lo pendiente. |
| Avisos | `notificaciones_notificacion` | Aviso interno por usuario y copropiedad con tipo (pago aprobado o rechazado, reserva verificada o rechazada, cuenta de cobro corregida o anulada, emergencia), estado leída e índice usuario-leída-fecha; el enlace solo puede ser una ruta interna. |
| Trazabilidad | `auditoria_auditevent` | Actor Django y metadatos de solicitud; no guarda payload. |

El esquema contiene campos adicionales (fechas de creación/actualización,
descripciones y estados). Para nombres y tipos exactos, usa `python
manage.py sqlmigrate <app> <migracion>` o inspecciona el modelo y migraciones;
no uses este diagrama como sustituto de una migración revisada.
