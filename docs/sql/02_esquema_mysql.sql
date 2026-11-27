-- Horisoft · Paso 2 (referencia): esquema de tablas generado desde las migraciones (mysqldump --no-data).
-- El procedimiento oficial es `python manage.py migrate`; este archivo sirve para revisar el esquema o crearlo manualmente.
-- Uso:  mysql -u horisoft_app -p horisoft_db < docs/sql/02_esquema_mysql.sql
-- Generado desde MariaDB 10.11 con las 71 migraciones del proyecto; en MySQL 8.x debe validarse antes de usarlo en producción.


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `auditoria_auditevent` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `method` varchar(8) NOT NULL,
  `path` varchar(500) NOT NULL,
  `status_code` smallint(5) unsigned NOT NULL CHECK (`status_code` >= 0),
  `created_at` datetime(6) NOT NULL,
  `actor_id` int(11) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `auditoria_auditevent_actor_id_1a874dcb_fk_auth_user_id` (`actor_id`),
  CONSTRAINT `auditoria_auditevent_actor_id_1a874dcb_fk_auth_user_id` FOREIGN KEY (`actor_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_group` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(150) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_group_permissions` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `group_id` int(11) NOT NULL,
  `permission_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_group_permissions_group_id_permission_id_0cd325b0_uniq` (`group_id`,`permission_id`),
  KEY `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` (`permission_id`),
  CONSTRAINT `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `auth_group_permissions_group_id_b120cbf9_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_permission` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `content_type_id` int(11) NOT NULL,
  `codename` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_permission_content_type_id_codename_01ab375a_uniq` (`content_type_id`,`codename`),
  CONSTRAINT `auth_permission_content_type_id_2f476e4b_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_user` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `password` varchar(128) NOT NULL,
  `last_login` datetime(6) DEFAULT NULL,
  `is_superuser` tinyint(1) NOT NULL,
  `username` varchar(150) NOT NULL,
  `first_name` varchar(150) NOT NULL,
  `last_name` varchar(150) NOT NULL,
  `email` varchar(254) NOT NULL,
  `is_staff` tinyint(1) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `date_joined` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_user_groups` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `user_id` int(11) NOT NULL,
  `group_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_user_groups_user_id_group_id_94350c0c_uniq` (`user_id`,`group_id`),
  KEY `auth_user_groups_group_id_97559544_fk_auth_group_id` (`group_id`),
  CONSTRAINT `auth_user_groups_group_id_97559544_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`),
  CONSTRAINT `auth_user_groups_user_id_6a12ed8b_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_user_user_permissions` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `user_id` int(11) NOT NULL,
  `permission_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_user_user_permissions_user_id_permission_id_14a6b632_uniq` (`user_id`,`permission_id`),
  KEY `auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm` (`permission_id`),
  CONSTRAINT `auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `auth_user_user_permissions_user_id_a95ead1b_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `comunicaciones_comunicado` (
  `id_comunicado` int(11) NOT NULL AUTO_INCREMENT,
  `titulo` varchar(200) NOT NULL,
  `contenido` longtext NOT NULL,
  `dirigido_a` varchar(20) NOT NULL,
  `estado` varchar(20) NOT NULL,
  `fecha_publicacion` datetime(6) NOT NULL,
  `fecha_actualizacion` datetime(6) NOT NULL,
  `autor_id` int(11) NOT NULL,
  `propiedad_horizontal_id` int(11) NOT NULL,
  `fecha_evento` datetime(6) DEFAULT NULL,
  `tipo` varchar(30) NOT NULL,
  `vigencia_hasta` date DEFAULT NULL,
  PRIMARY KEY (`id_comunicado`),
  KEY `comunicaciones_comunicado_autor_id_24cc09ae_fk_auth_user_id` (`autor_id`),
  KEY `comunicaciones_comun_propiedad_horizontal_2cf364e1_fk_residente` (`propiedad_horizontal_id`),
  CONSTRAINT `comunicaciones_comun_propiedad_horizontal_2cf364e1_fk_residente` FOREIGN KEY (`propiedad_horizontal_id`) REFERENCES `residentes_propiedadhorizontal` (`id_ph`),
  CONSTRAINT `comunicaciones_comunicado_autor_id_24cc09ae_fk_auth_user_id` FOREIGN KEY (`autor_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `configuracion_parametroconfiguracion` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `clave` varchar(100) NOT NULL,
  `valor` longtext NOT NULL,
  `descripcion` longtext NOT NULL,
  `fecha_actualizacion` datetime(6) NOT NULL,
  `propiedad_horizontal_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `parametro_clave_por_propiedad_unico` (`propiedad_horizontal_id`,`clave`),
  CONSTRAINT `configuracion_parame_propiedad_horizontal_a867f640_fk_residente` FOREIGN KEY (`propiedad_horizontal_id`) REFERENCES `residentes_propiedadhorizontal` (`id_ph`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_admin_log` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `action_time` datetime(6) NOT NULL,
  `object_id` longtext DEFAULT NULL,
  `object_repr` varchar(200) NOT NULL,
  `action_flag` smallint(5) unsigned NOT NULL CHECK (`action_flag` >= 0),
  `change_message` longtext NOT NULL,
  `content_type_id` int(11) DEFAULT NULL,
  `user_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `django_admin_log_content_type_id_c4bce8eb_fk_django_co` (`content_type_id`),
  KEY `django_admin_log_user_id_c564eba6_fk_auth_user_id` (`user_id`),
  CONSTRAINT `django_admin_log_content_type_id_c4bce8eb_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`),
  CONSTRAINT `django_admin_log_user_id_c564eba6_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_content_type` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `app_label` varchar(100) NOT NULL,
  `model` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `django_content_type_app_label_model_76bd3d3b_uniq` (`app_label`,`model`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_migrations` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `app` varchar(255) NOT NULL,
  `name` varchar(255) NOT NULL,
  `applied` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_session` (
  `session_key` varchar(40) NOT NULL,
  `session_data` longtext NOT NULL,
  `expire_date` datetime(6) NOT NULL,
  PRIMARY KEY (`session_key`),
  KEY `django_session_expire_date_a5c62663` (`expire_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `documental_documento` (
  `id_documento` int(11) NOT NULL AUTO_INCREMENT,
  `titulo` varchar(200) NOT NULL,
  `tipo` varchar(20) NOT NULL,
  `url_archivo` varchar(500) NOT NULL,
  `descripcion` longtext NOT NULL,
  `fecha_subida` datetime(6) NOT NULL,
  `responsable_id` int(11) NOT NULL,
  `archivo` varchar(100) NOT NULL,
  `propiedad_horizontal_id` int(11) NOT NULL,
  PRIMARY KEY (`id_documento`),
  KEY `documental_documento_responsable_id_aaf4447a_fk_auth_user_id` (`responsable_id`),
  KEY `documental_documento_propiedad_horizontal_f1e0844b_fk_residente` (`propiedad_horizontal_id`),
  CONSTRAINT `documental_documento_propiedad_horizontal_f1e0844b_fk_residente` FOREIGN KEY (`propiedad_horizontal_id`) REFERENCES `residentes_propiedadhorizontal` (`id_ph`),
  CONSTRAINT `documental_documento_responsable_id_aaf4447a_fk_auth_user_id` FOREIGN KEY (`responsable_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `financiera_conveniopago` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `cuotas` int(10) unsigned NOT NULL CHECK (`cuotas` >= 0),
  `valor_cuota` decimal(12,2) NOT NULL,
  `estado` varchar(20) NOT NULL,
  `cuenta_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `financiera_conveniop_cuenta_id_00ccd23e_fk_financier` (`cuenta_id`),
  CONSTRAINT `financiera_conveniop_cuenta_id_00ccd23e_fk_financier` FOREIGN KEY (`cuenta_id`) REFERENCES `financiera_cuentacobro` (`id_cuenta`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `financiera_correccioncuentacobro` (
  `id_correccion` int(11) NOT NULL AUTO_INCREMENT,
  `accion` varchar(20) NOT NULL,
  `observacion` longtext NOT NULL,
  `datos_anteriores` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL CHECK (json_valid(`datos_anteriores`)),
  `datos_nuevos` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL CHECK (json_valid(`datos_nuevos`)),
  `fecha` datetime(6) NOT NULL,
  `cuenta_id` int(11) NOT NULL,
  `realizado_por_id` int(11) DEFAULT NULL,
  PRIMARY KEY (`id_correccion`),
  KEY `financiera_correccio_cuenta_id_3e7a41b9_fk_financier` (`cuenta_id`),
  KEY `financiera_correccio_realizado_por_id_8c52d0f6_fk_auth_user` (`realizado_por_id`),
  CONSTRAINT `financiera_correccio_cuenta_id_3e7a41b9_fk_financier` FOREIGN KEY (`cuenta_id`) REFERENCES `financiera_cuentacobro` (`id_cuenta`),
  CONSTRAINT `financiera_correccio_realizado_por_id_8c52d0f6_fk_auth_user` FOREIGN KEY (`realizado_por_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `financiera_cuentacobro` (
  `id_cuenta` int(11) NOT NULL AUTO_INCREMENT,
  `concepto` varchar(200) NOT NULL,
  `valor` decimal(12,2) NOT NULL,
  `valor_pagado` decimal(12,2) NOT NULL,
  `fecha_vencimiento` date NOT NULL,
  `estado` varchar(20) NOT NULL,
  `activo` tinyint(1) NOT NULL,
  `fecha_creacion` datetime(6) NOT NULL,
  `fecha_actualizacion` datetime(6) NOT NULL,
  `residencia_id` int(11) NOT NULL,
  PRIMARY KEY (`id_cuenta`),
  KEY `financiera_cuentacob_residencia_id_b7202d97_fk_residente` (`residencia_id`),
  CONSTRAINT `financiera_cuentacob_residencia_id_b7202d97_fk_residente` FOREIGN KEY (`residencia_id`) REFERENCES `residentes_residencia` (`id_residencia`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `financiera_multa` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `concepto` varchar(200) NOT NULL,
  `valor` decimal(12,2) NOT NULL,
  `fecha` date NOT NULL,
  `estado` varchar(20) NOT NULL,
  `residencia_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `financiera_multa_residencia_id_2d1fd999_fk_residente` (`residencia_id`),
  CONSTRAINT `financiera_multa_residencia_id_2d1fd999_fk_residente` FOREIGN KEY (`residencia_id`) REFERENCES `residentes_residencia` (`id_residencia`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `financiera_pago` (
  `id_pago` int(11) NOT NULL AUTO_INCREMENT,
  `valor_pagado` decimal(12,2) NOT NULL,
  `metodo_pago` varchar(30) NOT NULL,
  `referencia` varchar(100) NOT NULL,
  `fecha_pago` datetime(6) NOT NULL,
  `cuenta_id` int(11) NOT NULL,
  `registrado_por_id` int(11) DEFAULT NULL,
  PRIMARY KEY (`id_pago`),
  KEY `financiera_pago_cuenta_id_51828c6d_fk_financier` (`cuenta_id`),
  KEY `financiera_pago_registrado_por_id_24538887_fk_auth_user_id` (`registrado_por_id`),
  CONSTRAINT `financiera_pago_cuenta_id_51828c6d_fk_financier` FOREIGN KEY (`cuenta_id`) REFERENCES `financiera_cuentacobro` (`id_cuenta`),
  CONSTRAINT `financiera_pago_registrado_por_id_24538887_fk_auth_user_id` FOREIGN KEY (`registrado_por_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `financiera_reportepago` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `valor_reportado` decimal(12,2) NOT NULL,
  `fecha_pago` date NOT NULL,
  `metodo_pago` varchar(30) NOT NULL,
  `referencia` varchar(100) NOT NULL,
  `comprobante` varchar(100) NOT NULL,
  `estado` varchar(20) NOT NULL,
  `motivo_rechazo` longtext NOT NULL,
  `fecha_revision` datetime(6) DEFAULT NULL,
  `creado` datetime(6) NOT NULL,
  `cuenta_id` int(11) NOT NULL,
  `revisado_por_id` int(11) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `financiera_reportepa_cuenta_id_be517a0c_fk_financier` (`cuenta_id`),
  KEY `financiera_reportepago_revisado_por_id_30179818_fk_auth_user_id` (`revisado_por_id`),
  CONSTRAINT `financiera_reportepa_cuenta_id_be517a0c_fk_financier` FOREIGN KEY (`cuenta_id`) REFERENCES `financiera_cuentacobro` (`id_cuenta`),
  CONSTRAINT `financiera_reportepago_revisado_por_id_30179818_fk_auth_user_id` FOREIGN KEY (`revisado_por_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `inventario_iteminventario` (
  `id_item` int(11) NOT NULL AUTO_INCREMENT,
  `nombre` varchar(150) NOT NULL,
  `categoria` varchar(100) NOT NULL,
  `cantidad` int(10) unsigned NOT NULL CHECK (`cantidad` >= 0),
  `ubicacion` varchar(200) NOT NULL,
  `estado` varchar(30) NOT NULL,
  `fecha_creacion` datetime(6) NOT NULL,
  `propiedad_horizontal_id` int(11) NOT NULL,
  `cantidad_minima` int(10) unsigned NOT NULL CHECK (`cantidad_minima` >= 0),
  PRIMARY KEY (`id_item`),
  KEY `inventario_iteminven_propiedad_horizontal_3f4e2a6d_fk_residente` (`propiedad_horizontal_id`),
  CONSTRAINT `inventario_iteminven_propiedad_horizontal_3f4e2a6d_fk_residente` FOREIGN KEY (`propiedad_horizontal_id`) REFERENCES `residentes_propiedadhorizontal` (`id_ph`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `inventario_movimientoinventario` (
  `id_movimiento` int(11) NOT NULL AUTO_INCREMENT,
  `tipo` varchar(10) NOT NULL,
  `cantidad` int(10) unsigned NOT NULL CHECK (`cantidad` >= 0),
  `cantidad_antes` int(10) unsigned NOT NULL CHECK (`cantidad_antes` >= 0),
  `cantidad_despues` int(10) unsigned NOT NULL CHECK (`cantidad_despues` >= 0),
  `ubicacion_origen` varchar(200) NOT NULL,
  `ubicacion_destino` varchar(200) NOT NULL,
  `motivo` varchar(200) NOT NULL,
  `responsable` varchar(150) NOT NULL,
  `observaciones` longtext NOT NULL,
  `fecha` datetime(6) NOT NULL,
  `documento_firmado` varchar(100) NOT NULL,
  `documento_cargado` datetime(6) DEFAULT NULL,
  `item_id` int(11) NOT NULL,
  `registrado_por_id` int(11) DEFAULT NULL,
  `salida_relacionada_id` int(11) DEFAULT NULL,
  PRIMARY KEY (`id_movimiento`),
  KEY `inventario_movimient_item_id_71c4e9a3_fk_inventari` (`item_id`),
  KEY `inventario_movimient_registrado_por_id_a05b3d18_fk_auth_user` (`registrado_por_id`),
  KEY `inventario_movimient_salida_relacionada_i_4f92c6e7_fk_inventari` (`salida_relacionada_id`),
  CONSTRAINT `inventario_movimient_item_id_71c4e9a3_fk_inventari` FOREIGN KEY (`item_id`) REFERENCES `inventario_iteminventario` (`id_item`),
  CONSTRAINT `inventario_movimient_registrado_por_id_a05b3d18_fk_auth_user` FOREIGN KEY (`registrado_por_id`) REFERENCES `auth_user` (`id`),
  CONSTRAINT `inventario_movimient_salida_relacionada_i_4f92c6e7_fk_inventari` FOREIGN KEY (`salida_relacionada_id`) REFERENCES `inventario_movimientoinventario` (`id_movimiento`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `notificaciones_notificacion` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `tipo` varchar(30) NOT NULL,
  `mensaje` longtext NOT NULL,
  `enlace` varchar(500) NOT NULL,
  `leida` tinyint(1) NOT NULL,
  `fecha` datetime(6) NOT NULL,
  `propiedad_horizontal_id` int(11) NOT NULL,
  `usuario_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `notificaciones_notif_propiedad_horizontal_beba47ac_fk_residente` (`propiedad_horizontal_id`),
  KEY `notif_user_read_date_idx` (`usuario_id`,`leida`,`fecha` DESC),
  CONSTRAINT `notificaciones_notif_propiedad_horizontal_beba47ac_fk_residente` FOREIGN KEY (`propiedad_horizontal_id`) REFERENCES `residentes_propiedadhorizontal` (`id_ph`),
  CONSTRAINT `notificaciones_notificacion_usuario_id_4bc090a3_fk_auth_user_id` FOREIGN KEY (`usuario_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `pqrs_pqr` (
  `id_pqr` int(11) NOT NULL AUTO_INCREMENT,
  `tipo` varchar(20) NOT NULL,
  `asunto` varchar(160) NOT NULL,
  `descripcion` longtext NOT NULL,
  `respuesta` longtext NOT NULL,
  `estado` varchar(20) NOT NULL,
  `fecha_creacion` datetime(6) NOT NULL,
  `fecha_actualizacion` datetime(6) NOT NULL,
  `residencia_id` int(11) NOT NULL,
  PRIMARY KEY (`id_pqr`),
  KEY `pqrs_pqr_residencia_id_bb806930_fk_residente` (`residencia_id`),
  CONSTRAINT `pqrs_pqr_residencia_id_bb806930_fk_residente` FOREIGN KEY (`residencia_id`) REFERENCES `residentes_residencia` (`id_residencia`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `proveedores_proveedor` (
  `id_proveedor` int(11) NOT NULL AUTO_INCREMENT,
  `nombre` varchar(150) NOT NULL,
  `nit` varchar(30) NOT NULL,
  `servicio` varchar(150) NOT NULL,
  `telefono` varchar(20) NOT NULL,
  `estado` varchar(20) NOT NULL,
  `fecha_creacion` datetime(6) NOT NULL,
  `propiedad_horizontal_id` int(11) NOT NULL,
  PRIMARY KEY (`id_proveedor`),
  UNIQUE KEY `proveedor_nit_por_propiedad_unico` (`propiedad_horizontal_id`,`nit`),
  CONSTRAINT `proveedores_proveedo_propiedad_horizontal_c24d8022_fk_residente` FOREIGN KEY (`propiedad_horizontal_id`) REFERENCES `residentes_propiedadhorizontal` (`id_ph`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `reservas_reserva` (
  `id_reserva` int(11) NOT NULL AUTO_INCREMENT,
  `fecha` date NOT NULL,
  `hora_inicio` time(6) NOT NULL,
  `hora_fin` time(6) NOT NULL,
  `observaciones` varchar(255) NOT NULL,
  `estado` varchar(20) NOT NULL,
  `creada` datetime(6) NOT NULL,
  `id_residencia` int(11) NOT NULL,
  `id_zona` int(11) NOT NULL,
  `comprobante` varchar(100) NOT NULL,
  `estado_pago` varchar(20) NOT NULL,
  `fecha_verificacion` datetime(6) DEFAULT NULL,
  `motivo_rechazo` longtext NOT NULL,
  `valor_a_pagar` int(10) unsigned NOT NULL CHECK (`valor_a_pagar` >= 0),
  `verificado_por_id` int(11) DEFAULT NULL,
  PRIMARY KEY (`id_reserva`),
  KEY `reservas_reserva_id_residencia_32086148_fk_residente` (`id_residencia`),
  KEY `reserva_zona_fecha_idx` (`id_zona`,`fecha`),
  KEY `reservas_reserva_verificado_por_id_011418e3_fk_auth_user_id` (`verificado_por_id`),
  CONSTRAINT `reservas_reserva_id_residencia_32086148_fk_residente` FOREIGN KEY (`id_residencia`) REFERENCES `residentes_residencia` (`id_residencia`),
  CONSTRAINT `reservas_reserva_id_zona_14b6f55e_fk_reservas_zonacomun_id_zona` FOREIGN KEY (`id_zona`) REFERENCES `reservas_zonacomun` (`id_zona`),
  CONSTRAINT `reservas_reserva_verificado_por_id_011418e3_fk_auth_user_id` FOREIGN KEY (`verificado_por_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `reservas_zonacomun` (
  `id_zona` int(11) NOT NULL AUTO_INCREMENT,
  `nombre` varchar(100) NOT NULL,
  `descripcion` varchar(255) NOT NULL,
  `capacidad` int(10) unsigned NOT NULL CHECK (`capacidad` >= 0),
  `costo_reserva` int(10) unsigned NOT NULL CHECK (`costo_reserva` >= 0),
  `estado` varchar(20) NOT NULL,
  `propiedad_horizontal_id` int(11) NOT NULL,
  PRIMARY KEY (`id_zona`),
  UNIQUE KEY `zona_nombre_por_propiedad_unico` (`propiedad_horizontal_id`,`nombre`),
  CONSTRAINT `reservas_zonacomun_propiedad_horizontal_c22cd429_fk_residente` FOREIGN KEY (`propiedad_horizontal_id`) REFERENCES `residentes_propiedadhorizontal` (`id_ph`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `residentes_accesopropiedad` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `creado` datetime(6) NOT NULL,
  `propiedad_horizontal_id` int(11) NOT NULL,
  `usuario_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `acceso_usuario_propiedad_unico` (`usuario_id`,`propiedad_horizontal_id`),
  KEY `residentes_accesopro_propiedad_horizontal_b0ce0cc4_fk_residente` (`propiedad_horizontal_id`),
  CONSTRAINT `residentes_accesopro_propiedad_horizontal_b0ce0cc4_fk_residente` FOREIGN KEY (`propiedad_horizontal_id`) REFERENCES `residentes_propiedadhorizontal` (`id_ph`),
  CONSTRAINT `residentes_accesopropiedad_usuario_id_33da85eb_fk_auth_user_id` FOREIGN KEY (`usuario_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `residentes_persona` (
  `id_persona` int(11) NOT NULL AUTO_INCREMENT,
  `numero_documento` varchar(20) NOT NULL,
  `nombre` varchar(150) NOT NULL,
  `telefono` varchar(20) NOT NULL,
  `email` varchar(254) NOT NULL,
  PRIMARY KEY (`id_persona`),
  UNIQUE KEY `numero_documento` (`numero_documento`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `residentes_persona_propiedades` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `persona_id` int(11) NOT NULL,
  `propiedadhorizontal_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `residentes_persona_propi_persona_id_propiedadhori_18084417_uniq` (`persona_id`,`propiedadhorizontal_id`),
  KEY `residentes_persona_p_propiedadhorizontal__68aeb37d_fk_residente` (`propiedadhorizontal_id`),
  CONSTRAINT `residentes_persona_p_persona_id_e12f0cb1_fk_residente` FOREIGN KEY (`persona_id`) REFERENCES `residentes_persona` (`id_persona`),
  CONSTRAINT `residentes_persona_p_propiedadhorizontal__68aeb37d_fk_residente` FOREIGN KEY (`propiedadhorizontal_id`) REFERENCES `residentes_propiedadhorizontal` (`id_ph`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `residentes_propiedadhorizontal` (
  `id_ph` int(11) NOT NULL AUTO_INCREMENT,
  `nombre` varchar(150) NOT NULL,
  `nit` varchar(30) NOT NULL,
  PRIMARY KEY (`id_ph`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `residentes_residencia` (
  `id_residencia` int(11) NOT NULL AUTO_INCREMENT,
  `rol` varchar(20) NOT NULL,
  `fecha_inicio` date NOT NULL,
  `activo` tinyint(1) NOT NULL,
  `id_persona` int(11) NOT NULL,
  `id_unidad` int(11) NOT NULL,
  PRIMARY KEY (`id_residencia`),
  KEY `residentes_residenci_id_persona_48bdf6b2_fk_residente` (`id_persona`),
  KEY `residentes_residenci_id_unidad_6fb387b8_fk_residente` (`id_unidad`),
  CONSTRAINT `residentes_residenci_id_persona_48bdf6b2_fk_residente` FOREIGN KEY (`id_persona`) REFERENCES `residentes_persona` (`id_persona`),
  CONSTRAINT `residentes_residenci_id_unidad_6fb387b8_fk_residente` FOREIGN KEY (`id_unidad`) REFERENCES `residentes_unidadresidencial` (`id_unidad`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `residentes_unidadresidencial` (
  `id_unidad` int(11) NOT NULL AUTO_INCREMENT,
  `numero_unidad` varchar(20) NOT NULL,
  `tipo_unidad` varchar(20) NOT NULL,
  `id_ph` int(11) NOT NULL,
  PRIMARY KEY (`id_unidad`),
  UNIQUE KEY `residentes_unidadresidencial_numero_unidad_id_ph_12864019_uniq` (`numero_unidad`,`id_ph`),
  KEY `residentes_unidadres_id_ph_a5347150_fk_residente` (`id_ph`),
  CONSTRAINT `residentes_unidadres_id_ph_a5347150_fk_residente` FOREIGN KEY (`id_ph`) REFERENCES `residentes_propiedadhorizontal` (`id_ph`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `seguridad_autorizacionvisita` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `nombre_visitante` varchar(150) NOT NULL,
  `documento` varchar(30) NOT NULL,
  `placa` varchar(20) NOT NULL,
  `valido_desde` datetime(6) NOT NULL,
  `valido_hasta` datetime(6) NOT NULL,
  `token` varchar(128) NOT NULL,
  `estado` varchar(20) NOT NULL,
  `creada` datetime(6) NOT NULL,
  `creada_por_id` int(11) DEFAULT NULL,
  `residencia_id` int(11) NOT NULL,
  `visita_id` int(11) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `token` (`token`),
  KEY `qr_res_estado_idx` (`residencia_id`,`estado`),
  KEY `seguridad_autorizaci_creada_por_id_a346fe06_fk_auth_user` (`creada_por_id`),
  KEY `seguridad_autorizaci_visita_id_348a3b01_fk_seguridad` (`visita_id`),
  CONSTRAINT `seguridad_autorizaci_creada_por_id_a346fe06_fk_auth_user` FOREIGN KEY (`creada_por_id`) REFERENCES `auth_user` (`id`),
  CONSTRAINT `seguridad_autorizaci_residencia_id_47b1eaa5_fk_residente` FOREIGN KEY (`residencia_id`) REFERENCES `residentes_residencia` (`id_residencia`),
  CONSTRAINT `seguridad_autorizaci_visita_id_348a3b01_fk_seguridad` FOREIGN KEY (`visita_id`) REFERENCES `seguridad_visitante` (`id_visita`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `seguridad_camara` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `ubicacion` varchar(150) NOT NULL,
  `estado` varchar(20) NOT NULL,
  `zona_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `seguridad_camara_zona_id_39b04afa_fk_reservas_zonacomun_id_zona` (`zona_id`),
  CONSTRAINT `seguridad_camara_zona_id_39b04afa_fk_reservas_zonacomun_id_zona` FOREIGN KEY (`zona_id`) REFERENCES `reservas_zonacomun` (`id_zona`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `seguridad_intentovalidacionqr` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `huella_token` varchar(64) NOT NULL,
  `resultado` varchar(30) NOT NULL,
  `fecha` datetime(6) NOT NULL,
  `autorizacion_id` bigint(20) DEFAULT NULL,
  `propiedad_horizontal_id` int(11) NOT NULL,
  `usuario_id` int(11) DEFAULT NULL,
  `tipo` varchar(12) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `seguridad_intentoval_autorizacion_id_0766bbca_fk_seguridad` (`autorizacion_id`),
  KEY `seguridad_intentoval_propiedad_horizontal_c54cc1ba_fk_residente` (`propiedad_horizontal_id`),
  KEY `seguridad_intentoval_usuario_id_678a194c_fk_auth_user` (`usuario_id`),
  KEY `seguridad_intentovalidacionqr_huella_token_4a2fec4a` (`huella_token`),
  CONSTRAINT `seguridad_intentoval_autorizacion_id_0766bbca_fk_seguridad` FOREIGN KEY (`autorizacion_id`) REFERENCES `seguridad_autorizacionvisita` (`id`),
  CONSTRAINT `seguridad_intentoval_propiedad_horizontal_c54cc1ba_fk_residente` FOREIGN KEY (`propiedad_horizontal_id`) REFERENCES `residentes_propiedadhorizontal` (`id_ph`),
  CONSTRAINT `seguridad_intentoval_usuario_id_678a194c_fk_auth_user` FOREIGN KEY (`usuario_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `seguridad_politicavisitas` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `hora_inicio_generacion` time(6) NOT NULL,
  `hora_fin_generacion` time(6) NOT NULL,
  `max_qr_activos_por_unidad` smallint(5) unsigned NOT NULL CHECK (`max_qr_activos_por_unidad` >= 0),
  `antelacion_maxima_horas` smallint(5) unsigned NOT NULL CHECK (`antelacion_maxima_horas` >= 0),
  `duracion_maxima_horas` smallint(5) unsigned NOT NULL CHECK (`duracion_maxima_horas` >= 0),
  `propiedad_horizontal_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `propiedad_horizontal_id` (`propiedad_horizontal_id`),
  CONSTRAINT `seguridad_politicavi_propiedad_horizontal_40e8590b_fk_residente` FOREIGN KEY (`propiedad_horizontal_id`) REFERENCES `residentes_propiedadhorizontal` (`id_ph`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `seguridad_vehiculo` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `placa` varchar(6) NOT NULL,
  `tipo` varchar(20) NOT NULL,
  `residencia_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `placa` (`placa`),
  KEY `seguridad_vehiculo_residencia_id_5ea3066e_fk_residente` (`residencia_id`),
  CONSTRAINT `seguridad_vehiculo_residencia_id_5ea3066e_fk_residente` FOREIGN KEY (`residencia_id`) REFERENCES `residentes_residencia` (`id_residencia`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `seguridad_vigilante` (
  `id_vigilante` int(11) NOT NULL AUTO_INCREMENT,
  `nombre` varchar(150) NOT NULL,
  `documento` varchar(30) NOT NULL,
  `telefono` varchar(20) NOT NULL,
  `turno` varchar(20) NOT NULL,
  `estado` varchar(20) NOT NULL,
  `fecha_creacion` datetime(6) NOT NULL,
  `propiedad_horizontal_id` int(11) NOT NULL,
  PRIMARY KEY (`id_vigilante`),
  UNIQUE KEY `vigilante_documento_por_propiedad_unico` (`propiedad_horizontal_id`,`documento`),
  CONSTRAINT `seguridad_vigilante_propiedad_horizontal_2bcc3da1_fk_residente` FOREIGN KEY (`propiedad_horizontal_id`) REFERENCES `residentes_propiedadhorizontal` (`id_ph`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `seguridad_visitante` (
  `id_visita` int(11) NOT NULL AUTO_INCREMENT,
  `nombre` varchar(150) NOT NULL,
  `documento` varchar(30) NOT NULL,
  `motivo` varchar(200) NOT NULL,
  `placa_vehiculo` varchar(20) NOT NULL,
  `fecha` date NOT NULL,
  `hora_ingreso` datetime(6) NOT NULL,
  `hora_salida` datetime(6) DEFAULT NULL,
  `estado` varchar(20) NOT NULL,
  `residencia_id` int(11) NOT NULL,
  `vigilante_id` int(11) DEFAULT NULL,
  `origen` varchar(10) NOT NULL,
  `registrado_por_id` int(11) DEFAULT NULL,
  PRIMARY KEY (`id_visita`),
  KEY `seguridad_visitante_residencia_id_9e7fc8bf_fk_residente` (`residencia_id`),
  KEY `seguridad_visitante_registrado_por_id_1f71762c_fk_auth_user_id` (`registrado_por_id`),
  KEY `seguridad_visitante_vigilante_id_43058b6e_fk_seguridad` (`vigilante_id`),
  CONSTRAINT `seguridad_visitante_registrado_por_id_1f71762c_fk_auth_user_id` FOREIGN KEY (`registrado_por_id`) REFERENCES `auth_user` (`id`),
  CONSTRAINT `seguridad_visitante_residencia_id_9e7fc8bf_fk_residente` FOREIGN KEY (`residencia_id`) REFERENCES `residentes_residencia` (`id_residencia`),
  CONSTRAINT `seguridad_visitante_vigilante_id_43058b6e_fk_seguridad` FOREIGN KEY (`vigilante_id`) REFERENCES `seguridad_vigilante` (`id_vigilante`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `token_blacklist_blacklistedtoken` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `blacklisted_at` datetime(6) NOT NULL,
  `token_id` bigint(20) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `token_id` (`token_id`),
  CONSTRAINT `token_blacklist_blacklistedtoken_token_id_3cc7fe56_fk` FOREIGN KEY (`token_id`) REFERENCES `token_blacklist_outstandingtoken` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `token_blacklist_outstandingtoken` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `token` longtext NOT NULL,
  `created_at` datetime(6) DEFAULT NULL,
  `expires_at` datetime(6) NOT NULL,
  `user_id` int(11) DEFAULT NULL,
  `jti` varchar(255) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `token_blacklist_outstandingtoken_jti_hex_d9bdf6f7_uniq` (`jti`),
  KEY `token_blacklist_outs_user_id_83bc629a_fk_auth_user` (`user_id`),
  CONSTRAINT `token_blacklist_outs_user_id_83bc629a_fk_auth_user` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `usuarios_perfilusuario` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `rol` varchar(20) NOT NULL,
  `creado` datetime(6) NOT NULL,
  `persona_id` int(11) DEFAULT NULL,
  `user_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `user_id` (`user_id`),
  UNIQUE KEY `persona_id` (`persona_id`),
  CONSTRAINT `usuarios_perfilusuar_persona_id_982c121f_fk_residente` FOREIGN KEY (`persona_id`) REFERENCES `residentes_persona` (`id_persona`),
  CONSTRAINT `usuarios_perfilusuario_user_id_f03197c5_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

