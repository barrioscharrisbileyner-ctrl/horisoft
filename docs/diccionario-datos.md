# Diccionario de datos

Generado con `scripts/generar_diccionario.py` desde 30 modelos del proyecto y la base ya migrada.
Los tipos son los de MySQL/MariaDB. `auth_user` pertenece a Django y se omite.

## residentes_accesopropiedad (AccesoPropiedad, módulo Estructura)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id` | bigint(20) | PK | ID | Autoincremental |
| `usuario_id` | int(11) | FK → auth_user.id | Usuario | NOT NULL |
| `propiedad_horizontal_id` | int(11) | FK → residentes_propiedadhorizontal.id_ph | Propiedad horizontal | NOT NULL |
| `creado` | datetime(6) | — | Creado | NOT NULL |

Índices: `acceso_usuario_propiedad_unico` (usuario_id, propiedad_horizontal_id, único); `residentes_accesopro_propiedad_horizontal_b0ce0cc4_fk_residente` (propiedad_horizontal_id)

## residentes_persona (Persona, módulo Estructura)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id_persona` | int(11) | PK | Id persona | Autoincremental |
| `numero_documento` | varchar(20) | UNIQUE | Número de documento | NOT NULL |
| `nombre` | varchar(150) | — | Nombre completo | NOT NULL |
| `telefono` | varchar(20) | — | Teléfono | NOT NULL |
| `email` | varchar(254) | — | Correo electrónico | NOT NULL |

Índices: `numero_documento` (numero_documento, único)

## residentes_propiedadhorizontal (PropiedadHorizontal, módulo Estructura)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id_ph` | int(11) | PK | Id ph | Autoincremental |
| `nombre` | varchar(150) | — | Nombre de la copropiedad | NOT NULL |
| `nit` | varchar(30) | — | NIT | NOT NULL |

## residentes_residencia (Residencia, módulo Estructura)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id_residencia` | int(11) | PK | Id residencia | Autoincremental |
| `id_persona` | int(11) | FK → residentes_persona.id_persona | Persona | NOT NULL |
| `id_unidad` | int(11) | FK → residentes_unidadresidencial.id_unidad | Unidad residencial | NOT NULL |
| `rol` | varchar(20) | — | Rol | NOT NULL; Valores: Propietario, Arrendatario, Familiar; Por defecto: Arrendatario |
| `fecha_inicio` | date | — | Fecha de inicio | NOT NULL |
| `activo` | tinyint(1) | — | Residencia activa | NOT NULL; Por defecto: True |

Índices: `residentes_residenci_id_persona_48bdf6b2_fk_residente` (id_persona); `residentes_residenci_id_unidad_6fb387b8_fk_residente` (id_unidad)

## residentes_unidadresidencial (UnidadResidencial, módulo Estructura)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id_unidad` | int(11) | PK | Id unidad | Autoincremental |
| `numero_unidad` | varchar(20) | — | Número de unidad (Apto/Casa) | NOT NULL |
| `tipo_unidad` | varchar(20) | — | Tipo de unidad | NOT NULL; Valores: Apartamento, Casa, Local; Por defecto: Apartamento |
| `id_ph` | int(11) | FK → residentes_propiedadhorizontal.id_ph | Propiedad horizontal | NOT NULL |

Índices: `residentes_unidadresidencial_numero_unidad_id_ph_12864019_uniq` (numero_unidad, id_ph, único); `residentes_unidadres_id_ph_a5347150_fk_residente` (id_ph)

## usuarios_perfilusuario (PerfilUsuario, módulo Estructura)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id` | bigint(20) | PK | ID | Autoincremental |
| `user_id` | int(11) | FK → auth_user.id, UNIQUE | User | NOT NULL |
| `rol` | varchar(20) | — | Rol | NOT NULL; Valores: Administrador, Residente, Vigilante, Administrativo, Proveedor; Por defecto: Residente |
| `persona_id` | int(11) | FK → residentes_persona.id_persona, UNIQUE | Obligatoria para los residentes. | Admite NULL |
| `creado` | datetime(6) | — | Creado | NOT NULL |

Índices: `persona_id` (persona_id, único); `user_id` (user_id, único)

## reservas_reserva (Reserva, módulo Reservas)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id_reserva` | int(11) | PK | Id reserva | Autoincremental |
| `id_zona` | int(11) | FK → reservas_zonacomun.id_zona | Zona común | NOT NULL |
| `id_residencia` | int(11) | FK → residentes_residencia.id_residencia | Residencia | NOT NULL |
| `fecha` | date | — | Fecha | NOT NULL |
| `hora_inicio` | time(6) | — | Hora de inicio | NOT NULL |
| `hora_fin` | time(6) | — | Hora de fin | NOT NULL |
| `observaciones` | varchar(255) | — | Observaciones | NOT NULL |
| `estado` | varchar(20) | — | Estado | NOT NULL; Valores: Pendiente, Confirmada, Cancelada; Por defecto: Pendiente |
| `comprobante` | varchar(100) | — | Comprobante de pago | NOT NULL |
| `valor_a_pagar` | int(10) unsigned | — | Valor a pagar (COP) | NOT NULL; Por defecto: 0 |
| `estado_pago` | varchar(20) | — | Estado del pago | NOT NULL; Valores: No aplica, Por verificar, Verificado, Rechazado; Por defecto: No aplica |
| `motivo_rechazo` | longtext | — | Motivo de rechazo | NOT NULL |
| `verificado_por_id` | int(11) | FK → auth_user.id | Verificado por | Admite NULL |
| `fecha_verificacion` | datetime(6) | — | Fecha de verificación | Admite NULL |
| `creada` | datetime(6) | — | Creada el | NOT NULL |

Índices: `reservas_reserva_id_residencia_32086148_fk_residente` (id_residencia); `reservas_reserva_verificado_por_id_011418e3_fk_auth_user_id` (verificado_por_id); `reserva_zona_fecha_idx` (id_zona, fecha)

## reservas_zonacomun (ZonaComun, módulo Reservas)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id_zona` | int(11) | PK | Id zona | Autoincremental |
| `nombre` | varchar(100) | — | Nombre | NOT NULL |
| `descripcion` | varchar(255) | — | Descripción | NOT NULL |
| `capacidad` | int(10) unsigned | — | Capacidad (personas) | NOT NULL |
| `costo_reserva` | int(10) unsigned | — | Costo de la reserva (COP) | NOT NULL; Por defecto: 0 |
| `estado` | varchar(20) | — | Estado | NOT NULL; Valores: Disponible, Mantenimiento, Inactiva; Por defecto: Disponible |
| `propiedad_horizontal_id` | int(11) | FK → residentes_propiedadhorizontal.id_ph | Propiedad horizontal | NOT NULL |

Índices: `zona_nombre_por_propiedad_unico` (propiedad_horizontal_id, nombre, único)

## pqrs_pqr (Pqr, módulo Atención)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id_pqr` | int(11) | PK | Id pqr | Autoincremental |
| `residencia_id` | int(11) | FK → residentes_residencia.id_residencia | Residencia | NOT NULL |
| `tipo` | varchar(20) | — | Tipo | NOT NULL; Valores: Petición, Queja, Reclamo, Sugerencia; Por defecto: Petición |
| `asunto` | varchar(160) | — | Asunto | NOT NULL |
| `descripcion` | longtext | — | Descripción | NOT NULL |
| `respuesta` | longtext | — | Respuesta | NOT NULL |
| `estado` | varchar(20) | — | Estado | NOT NULL; Valores: Abierta, En proceso, Cerrada; Por defecto: Abierta |
| `fecha_creacion` | datetime(6) | — | Creada el | NOT NULL |
| `fecha_actualizacion` | datetime(6) | — | Actualizada el | NOT NULL |

Índices: `pqrs_pqr_residencia_id_bb806930_fk_residente` (residencia_id)

## financiera_conveniopago (ConvenioPago, módulo Finanzas)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id` | bigint(20) | PK | ID | Autoincremental |
| `cuenta_id` | int(11) | FK → financiera_cuentacobro.id_cuenta | Cuenta de cobro | NOT NULL |
| `cuotas` | int(10) unsigned | — | Número de cuotas | NOT NULL |
| `valor_cuota` | decimal(12,2) | — | Valor por cuota | NOT NULL |
| `estado` | varchar(20) | — | Estado | NOT NULL; Valores: Pendiente, Aprobado, Cumplido, Cancelado; Por defecto: Pendiente |

Índices: `financiera_conveniop_cuenta_id_00ccd23e_fk_financier` (cuenta_id)

## financiera_correccioncuentacobro (CorreccionCuentaCobro, módulo Finanzas)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id_correccion` | int(11) | PK | Id correccion | Autoincremental |
| `cuenta_id` | int(11) | FK → financiera_cuentacobro.id_cuenta | Cuenta | NOT NULL |
| `accion` | varchar(20) | — | Acción | NOT NULL; Valores: Edición, Anulación |
| `observacion` | longtext | — | Observación | NOT NULL |
| `datos_anteriores` | longtext | — | Datos anteriores | NOT NULL |
| `datos_nuevos` | longtext | — | Datos nuevos | NOT NULL |
| `realizado_por_id` | int(11) | FK → auth_user.id | Realizado por | Admite NULL |
| `fecha` | datetime(6) | — | Fecha | NOT NULL |

Índices: `financiera_correccio_cuenta_id_dc878083_fk_financier` (cuenta_id); `financiera_correccio_realizado_por_id_c3087404_fk_auth_user` (realizado_por_id)

## financiera_cuentacobro (CuentaCobro, módulo Finanzas)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id_cuenta` | int(11) | PK | Id cuenta | Autoincremental |
| `residencia_id` | int(11) | FK → residentes_residencia.id_residencia | Residencia | NOT NULL |
| `concepto` | varchar(200) | — | Concepto | NOT NULL |
| `valor` | decimal(12,2) | — | Valor | NOT NULL |
| `valor_pagado` | decimal(12,2) | — | Valor pagado | NOT NULL; Por defecto: 0.00 |
| `fecha_vencimiento` | date | — | Fecha de vencimiento | NOT NULL |
| `estado` | varchar(20) | — | Estado | NOT NULL; Valores: Pendiente, Pagada, Vencida; Por defecto: Pendiente |
| `activo` | tinyint(1) | — | Activa | NOT NULL; Por defecto: True |
| `fecha_creacion` | datetime(6) | — | Creada el | NOT NULL |
| `fecha_actualizacion` | datetime(6) | — | Actualizada el | NOT NULL |

Índices: `financiera_cuentacob_residencia_id_b7202d97_fk_residente` (residencia_id)

## financiera_multa (Multa, módulo Finanzas)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id` | bigint(20) | PK | ID | Autoincremental |
| `residencia_id` | int(11) | FK → residentes_residencia.id_residencia | Residencia | NOT NULL |
| `concepto` | varchar(200) | — | Concepto | NOT NULL |
| `valor` | decimal(12,2) | — | Valor | NOT NULL |
| `fecha` | date | — | Fecha | NOT NULL |
| `estado` | varchar(20) | — | Estado | NOT NULL; Valores: Pendiente, Pagada, Anulada; Por defecto: Pendiente |

Índices: `financiera_multa_residencia_id_2d1fd999_fk_residente` (residencia_id)

## financiera_pago (Pago, módulo Finanzas)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id_pago` | int(11) | PK | Id pago | Autoincremental |
| `cuenta_id` | int(11) | FK → financiera_cuentacobro.id_cuenta | Cuenta | NOT NULL |
| `valor_pagado` | decimal(12,2) | — | Valor pagado | NOT NULL |
| `metodo_pago` | varchar(30) | — | Método de pago | NOT NULL; Valores: Efectivo, Transferencia, Consignación, App bancaria, Tarjeta, PSE, Ajuste administrativo |
| `referencia` | varchar(100) | — | Referencia | NOT NULL |
| `registrado_por_id` | int(11) | FK → auth_user.id | Registrado por | Admite NULL |
| `fecha_pago` | datetime(6) | — | Fecha de pago | NOT NULL |

Índices: `financiera_pago_cuenta_id_51828c6d_fk_financier` (cuenta_id); `financiera_pago_registrado_por_id_24538887_fk_auth_user_id` (registrado_por_id)

## financiera_reportepago (ReportePago, módulo Finanzas)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id` | bigint(20) | PK | ID | Autoincremental |
| `cuenta_id` | int(11) | FK → financiera_cuentacobro.id_cuenta | Cuenta de cobro | NOT NULL |
| `valor_reportado` | decimal(12,2) | — | Valor reportado | NOT NULL |
| `fecha_pago` | date | — | Fecha del pago | NOT NULL |
| `metodo_pago` | varchar(30) | — | Método de pago | NOT NULL; Valores: Efectivo, Transferencia, Consignación, App bancaria, Tarjeta, PSE, Ajuste administrativo |
| `referencia` | varchar(100) | — | Referencia | NOT NULL |
| `comprobante` | varchar(100) | — | Comprobante | NOT NULL |
| `estado` | varchar(20) | — | Estado | NOT NULL; Valores: Por verificar, Aprobado, Rechazado; Por defecto: Por verificar |
| `motivo_rechazo` | longtext | — | Motivo de rechazo | NOT NULL |
| `revisado_por_id` | int(11) | FK → auth_user.id | Revisado por | Admite NULL |
| `fecha_revision` | datetime(6) | — | Fecha de revisión | Admite NULL |
| `creado` | datetime(6) | — | Reportado el | NOT NULL |

Índices: `financiera_reportepago_revisado_por_id_30179818_fk_auth_user_id` (revisado_por_id); `financiera_reportepa_cuenta_id_be517a0c_fk_financier` (cuenta_id)

## comunicaciones_comunicado (Comunicado, módulo Atención)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id_comunicado` | int(11) | PK | Id comunicado | Autoincremental |
| `titulo` | varchar(200) | — | Título | NOT NULL |
| `contenido` | longtext | — | Contenido | NOT NULL |
| `tipo` | varchar(30) | — | Tipo | NOT NULL; Valores: Junta o reunión, Jornada de limpieza, Fumigación, Emergencia, Otro; Por defecto: Otro |
| `fecha_evento` | datetime(6) | — | Fecha y hora del evento | Admite NULL |
| `vigencia_hasta` | date | — | Vigente hasta | Admite NULL |
| `dirigido_a` | varchar(20) | — | Dirigido a | NOT NULL; Valores: Todos, Administradores, Residentes, Vigilantes; Por defecto: Todos |
| `autor_id` | int(11) | FK → auth_user.id | Autor | NOT NULL |
| `propiedad_horizontal_id` | int(11) | FK → residentes_propiedadhorizontal.id_ph | Propiedad horizontal | NOT NULL |
| `estado` | varchar(20) | — | Estado | NOT NULL; Valores: Publicado, Archivado; Por defecto: Publicado |
| `fecha_publicacion` | datetime(6) | — | Publicación | NOT NULL |
| `fecha_actualizacion` | datetime(6) | — | Actualización | NOT NULL |

Índices: `comunicaciones_comunicado_autor_id_24cc09ae_fk_auth_user_id` (autor_id); `comunicaciones_comun_propiedad_horizontal_2cf364e1_fk_residente` (propiedad_horizontal_id)

## documental_documento (Documento, módulo Atención)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id_documento` | int(11) | PK | Id documento | Autoincremental |
| `titulo` | varchar(200) | — | Título | NOT NULL |
| `tipo` | varchar(20) | — | Tipo | NOT NULL; Valores: Reglamento, Acta, Circular, Otro; Por defecto: Reglamento |
| `responsable_id` | int(11) | FK → auth_user.id | Responsable | NOT NULL |
| `propiedad_horizontal_id` | int(11) | FK → residentes_propiedadhorizontal.id_ph | Propiedad horizontal | NOT NULL |
| `url_archivo` | varchar(500) | — | URL externa del archivo | NOT NULL |
| `archivo` | varchar(100) | — | Archivo PDF | NOT NULL |
| `descripcion` | longtext | — | Descripción | NOT NULL |
| `fecha_subida` | datetime(6) | — | Fecha de subida | NOT NULL |

Índices: `documental_documento_propiedad_horizontal_f1e0844b_fk_residente` (propiedad_horizontal_id); `documental_documento_responsable_id_aaf4447a_fk_auth_user_id` (responsable_id)

## seguridad_autorizacionvisita (AutorizacionVisita, módulo Seguridad)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id` | bigint(20) | PK | ID | Autoincremental |
| `residencia_id` | int(11) | FK → residentes_residencia.id_residencia | Residencia | NOT NULL |
| `nombre_visitante` | varchar(150) | — | Nombre del visitante | NOT NULL |
| `documento` | varchar(30) | — | Documento | NOT NULL |
| `placa` | varchar(20) | — | Placa del vehículo | NOT NULL |
| `valido_desde` | datetime(6) | — | Válido desde | NOT NULL |
| `valido_hasta` | datetime(6) | — | Válido hasta | NOT NULL |
| `token` | varchar(128) | UNIQUE | Token privado | NOT NULL |
| `estado` | varchar(20) | — | Estado | NOT NULL; Valores: Activa, Usada, Vencida, Cancelada; Por defecto: Activa |
| `creada_por_id` | int(11) | FK → auth_user.id | Creada por | Admite NULL |
| `visita_id` | int(11) | FK → seguridad_visitante.id_visita | Visita registrada | Admite NULL |
| `creada` | datetime(6) | — | Creada el | NOT NULL |

Índices: `qr_res_estado_idx` (residencia_id, estado); `seguridad_autorizaci_creada_por_id_a346fe06_fk_auth_user` (creada_por_id); `seguridad_autorizaci_visita_id_348a3b01_fk_seguridad` (visita_id); `token` (token, único)

## seguridad_camara (Camara, módulo Seguridad)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id` | bigint(20) | PK | ID | Autoincremental |
| `ubicacion` | varchar(150) | — | Ubicación | NOT NULL |
| `estado` | varchar(20) | — | Estado | NOT NULL; Valores: Activa, Inactiva, Mantenimiento; Por defecto: Activa |
| `zona_id` | int(11) | FK → reservas_zonacomun.id_zona | Zona común | NOT NULL |

Índices: `seguridad_camara_zona_id_39b04afa_fk_reservas_zonacomun_id_zona` (zona_id)

## seguridad_intentovalidacionqr (IntentoValidacionQR, módulo Seguridad)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id` | bigint(20) | PK | ID | Autoincremental |
| `propiedad_horizontal_id` | int(11) | FK → residentes_propiedadhorizontal.id_ph | Copropiedad donde se validó | NOT NULL |
| `autorizacion_id` | bigint(20) | FK → seguridad_autorizacionvisita.id | Autorización | Admite NULL |
| `usuario_id` | int(11) | FK → auth_user.id | Validado por | Admite NULL |
| `huella_token` | varchar(64) | — | Huella token | NOT NULL |
| `resultado` | varchar(30) | — | Resultado | NOT NULL; Valores: Válido, No encontrado, Otra copropiedad, Vencido, Fuera de vigencia, Ya usado, Cancelado, Ingreso duplicado, Fuera de horario |
| `tipo` | varchar(12) | — | Tipo | NOT NULL; Valores: Validación, Generación; Por defecto: Validación |
| `fecha` | datetime(6) | — | Fecha del intento | NOT NULL |

Índices: `seguridad_intentovalidacionqr_huella_token_4a2fec4a` (huella_token); `seguridad_intentoval_autorizacion_id_0766bbca_fk_seguridad` (autorizacion_id); `seguridad_intentoval_propiedad_horizontal_c54cc1ba_fk_residente` (propiedad_horizontal_id); `seguridad_intentoval_usuario_id_678a194c_fk_auth_user` (usuario_id)

## seguridad_politicavisitas (PoliticaVisitas, módulo Seguridad)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id` | bigint(20) | PK | ID | Autoincremental |
| `propiedad_horizontal_id` | int(11) | FK → residentes_propiedadhorizontal.id_ph, UNIQUE | Propiedad horizontal | NOT NULL |
| `hora_inicio_generacion` | time(6) | — | Desde qué hora se pueden generar QR | NOT NULL; Por defecto: 06:00:00 |
| `hora_fin_generacion` | time(6) | — | Hasta qué hora se pueden generar QR | NOT NULL; Por defecto: 20:00:00 |
| `max_qr_activos_por_unidad` | smallint(5) unsigned | — | Máximo de QR activos por unidad | NOT NULL; Por defecto: 3 |
| `antelacion_maxima_horas` | smallint(5) unsigned | — | Antelación máxima (horas) | NOT NULL; Por defecto: 168 |
| `duracion_maxima_horas` | smallint(5) unsigned | — | Duración máxima (horas) | NOT NULL; Por defecto: 24 |

Índices: `propiedad_horizontal_id` (propiedad_horizontal_id, único)

## seguridad_vehiculo (Vehiculo, módulo Seguridad)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id` | bigint(20) | PK | ID | Autoincremental |
| `placa` | varchar(6) | UNIQUE | Placa | NOT NULL |
| `tipo` | varchar(20) | — | Tipo | NOT NULL; Valores: Automóvil, Motocicleta, Otro |
| `residencia_id` | int(11) | FK → residentes_residencia.id_residencia | Residencia | NOT NULL |

Índices: `placa` (placa, único); `seguridad_vehiculo_residencia_id_5ea3066e_fk_residente` (residencia_id)

## seguridad_vigilante (Vigilante, módulo Seguridad)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id_vigilante` | int(11) | PK | Id vigilante | Autoincremental |
| `nombre` | varchar(150) | — | Nombre | NOT NULL |
| `documento` | varchar(30) | — | Documento | NOT NULL |
| `telefono` | varchar(20) | — | Teléfono | NOT NULL |
| `turno` | varchar(20) | — | Turno | NOT NULL; Valores: Diurno, Nocturno, Mixto; Por defecto: Diurno |
| `estado` | varchar(20) | — | Estado | NOT NULL; Valores: Activo, Inactivo; Por defecto: Activo |
| `fecha_creacion` | datetime(6) | — | Fecha de registro | NOT NULL |
| `propiedad_horizontal_id` | int(11) | FK → residentes_propiedadhorizontal.id_ph | Propiedad horizontal | NOT NULL |

Índices: `vigilante_documento_por_propiedad_unico` (propiedad_horizontal_id, documento, único)

## seguridad_visitante (Visitante, módulo Seguridad)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id_visita` | int(11) | PK | Id visita | Autoincremental |
| `nombre` | varchar(150) | — | Nombre | NOT NULL |
| `documento` | varchar(30) | — | Documento | NOT NULL |
| `residencia_id` | int(11) | FK → residentes_residencia.id_residencia | Residencia | NOT NULL |
| `vigilante_id` | int(11) | FK → seguridad_vigilante.id_vigilante | Vigilante | Admite NULL |
| `registrado_por_id` | int(11) | FK → auth_user.id | Validado por | Admite NULL |
| `origen` | varchar(10) | — | Origen del registro | NOT NULL; Valores: Manual, QR; Por defecto: Manual |
| `motivo` | varchar(200) | — | Motivo | NOT NULL |
| `placa_vehiculo` | varchar(20) | — | Placa del vehículo | NOT NULL |
| `fecha` | date | — | Fecha | NOT NULL |
| `hora_ingreso` | datetime(6) | — | Hora de ingreso | NOT NULL |
| `hora_salida` | datetime(6) | — | Hora de salida | Admite NULL |
| `estado` | varchar(20) | — | Estado | NOT NULL; Valores: En instalación, Finalizada; Por defecto: En instalación |

Índices: `seguridad_visitante_registrado_por_id_1f71762c_fk_auth_user_id` (registrado_por_id); `seguridad_visitante_residencia_id_9e7fc8bf_fk_residente` (residencia_id); `seguridad_visitante_vigilante_id_43058b6e_fk_seguridad` (vigilante_id)

## inventario_iteminventario (ItemInventario, módulo Operación)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id_item` | int(11) | PK | Id item | Autoincremental |
| `nombre` | varchar(150) | — | Nombre | NOT NULL |
| `categoria` | varchar(100) | — | Categoría | NOT NULL |
| `cantidad` | int(10) unsigned | — | Cantidad | NOT NULL; Por defecto: 0 |
| `cantidad_minima` | int(10) unsigned | — | Cantidad mínima | NOT NULL; Por defecto: 0 |
| `ubicacion` | varchar(200) | — | Ubicación | NOT NULL |
| `estado` | varchar(30) | — | Estado | NOT NULL; Valores: Bueno, Regular, Malo, Fuera de servicio; Por defecto: Bueno |
| `fecha_creacion` | datetime(6) | — | Fecha de registro | NOT NULL |
| `propiedad_horizontal_id` | int(11) | FK → residentes_propiedadhorizontal.id_ph | Propiedad horizontal | NOT NULL |

Índices: `inventario_iteminven_propiedad_horizontal_3f4e2a6d_fk_residente` (propiedad_horizontal_id)

## inventario_movimientoinventario (MovimientoInventario, módulo Operación)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id_movimiento` | int(11) | PK | Id movimiento | Autoincremental |
| `item_id` | int(11) | FK → inventario_iteminventario.id_item | Ítem | NOT NULL |
| `tipo` | varchar(10) | — | Tipo | NOT NULL; Valores: Salida, Retorno, Ingreso, Ajuste |
| `cantidad` | int(10) unsigned | — | Cantidad | NOT NULL |
| `cantidad_antes` | int(10) unsigned | — | Disponible antes | NOT NULL |
| `cantidad_despues` | int(10) unsigned | — | Disponible después | NOT NULL |
| `ubicacion_origen` | varchar(200) | — | Ubicación de origen | NOT NULL |
| `ubicacion_destino` | varchar(200) | — | Ubicación de destino | NOT NULL |
| `motivo` | varchar(200) | — | Motivo o evento | NOT NULL |
| `responsable` | varchar(150) | — | Persona que recibe o entrega | NOT NULL |
| `observaciones` | longtext | — | Observaciones | NOT NULL |
| `salida_relacionada_id` | int(11) | FK → inventario_movimientoinventario.id_movimiento | Salida relacionada | Admite NULL |
| `registrado_por_id` | int(11) | FK → auth_user.id | Registrado por | Admite NULL |
| `fecha` | datetime(6) | — | Fecha | NOT NULL |
| `documento_firmado` | varchar(100) | — | Documento firmado | NOT NULL |
| `documento_cargado` | datetime(6) | — | Documento cargado el | Admite NULL |

Índices: `inventario_movimient_item_id_47fc9204_fk_inventari` (item_id); `inventario_movimient_registrado_por_id_549e57aa_fk_auth_user` (registrado_por_id); `inventario_movimient_salida_relacionada_i_6b54678f_fk_inventari` (salida_relacionada_id)

## proveedores_proveedor (Proveedor, módulo Operación)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id_proveedor` | int(11) | PK | Id proveedor | Autoincremental |
| `nombre` | varchar(150) | — | Nombre | NOT NULL |
| `nit` | varchar(30) | — | NIT | NOT NULL |
| `servicio` | varchar(150) | — | Servicio | NOT NULL |
| `telefono` | varchar(20) | — | Teléfono | NOT NULL |
| `estado` | varchar(20) | — | Estado | NOT NULL; Valores: Activo, Inactivo; Por defecto: Activo |
| `fecha_creacion` | datetime(6) | — | Fecha de registro | NOT NULL |
| `propiedad_horizontal_id` | int(11) | FK → residentes_propiedadhorizontal.id_ph | Propiedad horizontal | NOT NULL |

Índices: `proveedor_nit_por_propiedad_unico` (propiedad_horizontal_id, nit, único)

## configuracion_parametroconfiguracion (ParametroConfiguracion, módulo Operación)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id` | bigint(20) | PK | ID | Autoincremental |
| `clave` | varchar(100) | — | Clave | NOT NULL |
| `valor` | longtext | — | Valor | NOT NULL |
| `descripcion` | longtext | — | Descripción | NOT NULL |
| `fecha_actualizacion` | datetime(6) | — | Última actualización | NOT NULL |
| `propiedad_horizontal_id` | int(11) | FK → residentes_propiedadhorizontal.id_ph | Propiedad horizontal | NOT NULL |

Índices: `parametro_clave_por_propiedad_unico` (propiedad_horizontal_id, clave, único)

## auditoria_auditevent (AuditEvent, módulo Trazabilidad)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id` | bigint(20) | PK | ID | Autoincremental |
| `actor_id` | int(11) | FK → auth_user.id | Actor | Admite NULL |
| `method` | varchar(8) | — | Method | NOT NULL |
| `path` | varchar(500) | — | Path | NOT NULL |
| `status_code` | smallint(5) unsigned | — | Status code | NOT NULL |
| `created_at` | datetime(6) | — | Created at | NOT NULL |

Índices: `auditoria_auditevent_actor_id_1a874dcb_fk_auth_user_id` (actor_id)

## notificaciones_notificacion (Notificacion, módulo Avisos)

| Columna | Tipo | Clave | Descripción | Regla / restricción |
|---|---|---|---|---|
| `id` | bigint(20) | PK | ID | Autoincremental |
| `usuario_id` | int(11) | FK → auth_user.id | Usuario | NOT NULL |
| `propiedad_horizontal_id` | int(11) | FK → residentes_propiedadhorizontal.id_ph | Propiedad horizontal | NOT NULL |
| `tipo` | varchar(30) | — | Tipo | NOT NULL; Valores: Pago aprobado, Pago rechazado, Reserva verificada, Reserva rechazada, Emergencia, Cuenta de cobro corregida, Cuenta de cobro anulada |
| `mensaje` | longtext | — | Mensaje | NOT NULL |
| `enlace` | varchar(500) | — | Enlace interno | NOT NULL |
| `leida` | tinyint(1) | — | Leída | NOT NULL; Por defecto: False |
| `fecha` | datetime(6) | — | Fecha | NOT NULL |

Índices: `notificaciones_notif_propiedad_horizontal_beba47ac_fk_residente` (propiedad_horizontal_id); `notif_user_read_date_idx` (usuario_id, leida, fecha)
