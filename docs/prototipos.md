# Prototipos de interfaz Horisoft

Estos wireframes de baja fidelidad describen la navegación construida en las
plantillas Django y la app Android. No son capturas ni sustituyen la
validación visual en navegador/emulador. Las capturas reales disponibles se
conservan en `evidencias/` y se referencian en el plan de pruebas.

## Navegación por actor

```mermaid
flowchart TD
    Login[Inicio de sesión] --> Rol{Rol y copropiedad}
    Rol --> Admin[Panel administrativo]
    Rol --> Operacion[Panel operativo]
    Rol --> Residente[Inicio residente]
    Rol --> Guardia[Inicio vigilante]
    Rol --> Proveedor[Acceso proveedor]
    Admin --> Usuarios[Usuarios y permisos]
    Admin --> Modulos[Módulos de gestión]
    Operacion --> Modulos
    Residente --> Zonas[Zonas comunes]
    Residente --> Reservas[Mis reservas]
    Residente --> PQR[PQR]
    Residente --> Cuenta[Información financiera propia]
    Guardia --> Visitas[Visitantes]
    Guardia --> Consulta[Consultas autorizadas]
```

## Wireframe web: administrador

```text
+------------------------------------------------------------------+
| HORISOFT                         Copropiedad: [seleccionar v]   |
| Panel | Residentes | Reservas | PQR | Finanzas | Seguridad | ... |
+------------------------------------------------------------------+
| Hola, Administrador                                              |
| [Unidades] [Reservas pendientes] [PQR abiertas] [Visitas activas] |
|                                                                  |
| Actividad reciente                   Accesos rápidos             |
| - Reserva pendiente                 [+ Persona] [+ Comunicado]   |
| - PQR recibida                      [+ Cuenta]  [+ Visitante]    |
+------------------------------------------------------------------+
```

## Wireframe web: listado y formulario

```text
+------------------------------------------------------------------+
| HORISOFT | Inicio | Módulo actual | Usuario / Rol | Cerrar sesión|
+------------------------------------------------------------------+
| Residentes                                    [Crear residente]  |
| Buscar [________________]   Copropiedad [________ v] [Filtrar]   |
|------------------------------------------------------------------|
| Nombre       Unidad      Rol          Estado      Acciones        |
| Persona A    101         Propietario  Activo      Ver Editar      |
| Persona B    102         Arrendatario Activo      Ver Editar      |
|------------------------------------------------------------------|
|                         < Anterior  1  2  Siguiente >            |
+------------------------------------------------------------------+

Formulario:
  Nombre completo       [________________________________]
  Documento             [________________________________]
  Teléfono / correo     [________________________________]
  Unidad y rol          [___________________________ v]
  [Guardar] [Cancelar]       Mensajes de validación junto al campo
```

## Wireframe web: residente y reserva

```text
+------------------------------------------------------------------+
| HORISOFT | Zonas comunes | Mis reservas | PQR | Mi perfil         |
+------------------------------------------------------------------+
| Mis zonas                 Mis reservas                            |
| [Salón social]            Fecha       Zona        Estado          |
| [Disponible]              10/12/2026  Salón       Pendiente       |
| [Cancha]                  [Nueva reserva] [Cancelar propia]      |
+------------------------------------------------------------------+

Nueva reserva
  Zona [Salón social v]   Residencia [Unidad propia v]
  Fecha [____-__-__]      Inicio [__:__] Fin [__:__]
  Observaciones [_____________________________________]
  [Solicitar reserva] [Volver]
  Mensaje de error: cruce / mantenimiento / fecha / horario
```

## Wireframe web: vigilancia y seguridad

```text
+------------------------------------------------------------------+
| HORISOFT | Visitantes | Residentes (consulta) | Zonas | Cerrar    |
+------------------------------------------------------------------+
| Registro de ingreso                                               |
| Nombre [________________] Documento [____________]                |
| Residencia [Unidad autorizada v] Motivo [________________]        |
| Placa opcional [____________] Vigilante [________________ v]       |
| [Registrar ingreso]                                               |
|                                                                  |
| Visitas activas: nombre | residencia | hora ingreso | [Registrar salida]
+------------------------------------------------------------------+
```

## Wireframe web: residente - pagos, reserva pagada y visitas QR

```text
+------------------------------------------------------------------+
| HORISOFT | Mis cuentas y pagos | Reservas | Mis visitas | Comunicados |
+------------------------------------------------------------------+
| Cuenta: Administración nov  Saldo: $ ______  [Reportar pago]      |
| Reportar pago                                                     |
|   Valor [______] Fecha [____-__-__] Método [Transferencia v]      |
|   Referencia [________]  Comprobante [Elegir JPG/PNG/PDF, máx 5 MB]|
|   Estado de mis reportes: Por verificar | Aprobado | Rechazado    |
|                                  (si se rechaza: motivo visible)  |
+------------------------------------------------------------------+
| Reserva de zona con costo: Zona [Salón v] Valor a pagar $ _____    |
|   Comprobante [Elegir archivo]   [Solicitar reserva]              |
|   El horario queda apartado de inmediato; disponibilidad          |
|   Libre/Ocupado se actualiza cada 12 s para todos.                |
+------------------------------------------------------------------+
| Mis visitas: Visitante [____] Documento [____] Placa [____]       |
|   Válido desde [____] hasta [____]  [Generar QR]                  |
|   Fuera del horario definido por la administración: mensaje       |
|   Lista: QR | estado (Activa/Usada/Vencida) | [Compartir][Cancelar]|
+------------------------------------------------------------------+
```

## Wireframe web: administración - verificación y política de visitas

```text
+------------------------------------------------------------------+
| Pagos por verificar        Filtro estado [Por verificar v]        |
| Residencia | Cuenta | Valor | Comprobante | [Aprobar] [Rechazar]   |
|   Rechazar exige motivo; aprobar registra un Pago real.           |
+------------------------------------------------------------------+
| Cuentas de cobro: [Cobro masivo] [Nueva cuenta individual]        |
| Por cuenta: [Marcar pagada] [Marcar vencida] [Reabrir]            |
| Reservas por verificar: Zona | Residente | Comprobante | [Verificar]|
|                                                      [Rechazar]  |
+------------------------------------------------------------------+
| Política de visitas (solo Administrador)                          |
|   Generar QR de [06:00] a [20:00]   Máx. activos por unidad [3]   |
|   Antelación máx. [168 h]  Duración máx. [24 h]  [Guardar]        |
| Intentos QR: fecha | resultado | usuario | huella del código      |
| Comunicados: [Nuevo comunicado] tipo | título | vigencia          |
+------------------------------------------------------------------+
```

## Wireframe web: avisos y ajuste administrativo

```text
+------------------------------------------------------------------+
| HORISOFT | ... | Mis avisos (3) | ...                              |
+------------------------------------------------------------------+
| Mis avisos                                                        |
|  Pago rechazado       "Comprobante ilegible"      [Abrir] [Leído] |
|  Reserva verificada   "Salón social, sábado"      [Abrir] [Leído] |
|  Emergencia           "Corte de agua hoy 2 pm"    [Abrir] [Leído] |
+------------------------------------------------------------------+
| Marcar cuenta como pagada (Administrador / Administrativo)        |
|   Método [Ajuste administrativo v]  Nota [obligatoria, 3-100 car.]|
|   [Confirmar]  [Cancelar]                                         |
+------------------------------------------------------------------+
```

## Wireframe web: vigilancia - validar QR

```text
+------------------------------------------------------------------+
| HORISOFT | Visitantes | Validar QR | Cerrar                       |
+------------------------------------------------------------------+
| [Cámara: lector html5-qrcode]   o   Código [______________]       |
| [Validar]                                                         |
| Resultado: Válido -> se registra el ingreso (origen QR)           |
|   o rechazo: vencido / ya usado / cancelado / otra copropiedad    |
+------------------------------------------------------------------+
```

## Wireframe Android: residente

```text
+-------------------------------+
| HORISOFT                      |
| Hola, Residente                |
| [Zonas comunes]                |
| [Mis reservas]                 |
| [Mi perfil]                    |
|                               |
| Zonas                          |
| Salón social       Disponible  |
| Cancha            Mantenimiento|
| [Reservar]                     |
+-------------------------------+
```

## Correspondencia con la interfaz implementada

Las rutas web están descritas en el README del proyecto y las plantillas
reales se distribuyen en las apps `residentes`, `reservas`, `pqrs`,
`financiera`, `seguridad`, `comunicaciones`, `documental`, `inventario`,
`proveedores` y `configuracion`. La aplicación móvil implementa login, zonas y
reservas; PQR y Comunicados móviles no hacen parte del alcance actual. Los
módulos de pagos con comprobante, reservas pagadas, visitas con QR y
administración de comunicados existen solo en la interfaz web; no están en
`api/v1` ni en la app Android.

Antes de entregar, reemplaza wireframes por capturas actuales si se requiere
alta fidelidad y verifica que cada rol solo vea opciones autorizadas. No
incluyas datos personales, claves, tokens ni el contenido de `.env`.
