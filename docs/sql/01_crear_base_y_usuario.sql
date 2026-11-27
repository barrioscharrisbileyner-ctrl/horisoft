-- Horisoft · Paso 1: base de datos y usuario de aplicación (MySQL 8.x)
-- Ejecutar con un usuario administrador de MySQL:  mysql -u root -p < docs/sql/01_crear_base_y_usuario.sql
-- Antes de ejecutar, reemplace CLAVE_LARGA_Y_ALEATORIA por una contraseña propia. No la guarde en el repositorio.

CREATE DATABASE IF NOT EXISTS horisoft_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

-- Usuario dedicado con permisos mínimos (no usar root desde la aplicación).
CREATE USER IF NOT EXISTS 'horisoft_app'@'127.0.0.1' IDENTIFIED BY 'CLAVE_LARGA_Y_ALEATORIA';
CREATE USER IF NOT EXISTS 'horisoft_app'@'localhost' IDENTIFIED BY 'CLAVE_LARGA_Y_ALEATORIA';

GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES
  ON horisoft_db.* TO 'horisoft_app'@'127.0.0.1';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES
  ON horisoft_db.* TO 'horisoft_app'@'localhost';

FLUSH PRIVILEGES;
