# Guion para la presentación final de Horisoft

**Duración objetivo:** 17–19 minutos. Sustituye los marcadores de datos y
capturas por evidencia de una base de pruebas; no muestres credenciales,
tokens ni datos de residentes. El recorrido cubre los cinco roles y diferencia
lo implementado de lo pendiente.

| Tiempo | Diapositiva | Contenido y narración | Demostración |
|---|---|---|---|
| 0:00–0:45 | 1. Horisoft | Presentar el sistema de administración de propiedad horizontal y el equipo. | Portada y objetivo. |
| 0:45–2:00 | 2. Problema y objetivo | Explicar la dispersión de residentes, reservas, solicitudes, finanzas y seguridad; mostrar el objetivo de centralizar la operación por copropiedad. | Ejemplo ficticio del proceso manual que se busca ordenar. |
| 2:00–3:15 | 3. Alcance y actores | Resumir módulos y roles: Administrador, Administrativo, Residente, Vigilante y Proveedor. Identificar Django como backend oficial. | Matriz de permisos por rol, sin nombres reales. |
| 3:15–4:30 | 4. Análisis | Presentar RF/RNF y criterios: acceso por rol, aislamiento, trazabilidad, integridad y reserva sin cruces. | Mostrar `docs/requisitos-y-casos-de-uso.md`. |
| 4:30–6:00 | 5. Diseño y arquitectura | Explicar interfaz Django, API REST/JWT, MySQL, aplicación Android y separación del prototipo Express. | Mostrar `docs/arquitectura.md` y el diagrama de componentes. |
| 6:00–7:15 | 6. Modelo de datos | Explicar copropiedad, persona, unidad, residencia y entidades relacionadas. | Mostrar el MER y diagrama de clases en `docs/modelo-datos.md`. |
| 7:15–8:15 | 7. Administrador | Mostrar gestión de usuarios y parámetros, la publicación de un comunicado (incluida una emergencia) y la política de visitas QR; explicar que los datos se filtran por copropiedad. | Iniciar con una cuenta ficticia de Administrador. |
| 8:15–9:15 | 8. Administrativo | Verificar un pago reportado y una reserva pagada con su comprobante (aprobar y rechazar con motivo) y validar un QR; aclarar las funciones reservadas al Administrador. | Usar registros ficticios de una copropiedad de prueba. |
| 9:15–11:00 | 9. Residente | Reportar un pago adjuntando comprobante, reservar una zona con costo adjuntando comprobante, generar un QR de visita dentro del horario permitido, leer comunicados y revisar Mis avisos (aprobación o rechazo de su pago); demostrar que no puede operar sobre otra residencia. | Cuenta ficticia; Android solo cubre login, zonas y reservas. |
| 11:00–12:15 | 10. Vigilante | Validar un QR con cámara o código manual, comprobar que el ingreso queda en Visitantes con origen QR y que un segundo escaneo se rechaza. | Recorrido con datos sintéticos. |
| 12:15–13:00 | 11. Proveedor | Mostrar su acceso acotado y la ausencia de acciones de administración no autorizadas. | Cuenta ficticia o captura obtenida en una prueba real. |
| 13:00–15:00 | 12. Construcción y calidad | Explicar apps por dominio, migraciones, permisos, auditoría, bloqueos transaccionales, validación de archivos, CI y pruebas automatizadas. | Ejecutar `manage.py test` y `npm test` y mostrar el resultado real; no mostrar `.env`. |
| 15:00–16:30 | 13. Resultados y limitaciones | Informar pruebas completadas; separar evidencia automatizada de validación visual. Indicar pendientes de Docker/MySQL/emulador si continúan. | Plan de pruebas y estado real de pendientes. |
| 16:30–18:00 | 14. Aprendizajes y cierre | Resumir decisiones de diseño, seguridad, trabajo en equipo y próximos pasos. | Cerrar con repositorio/enlace solo después de confirmar permisos públicos. |

## Preparación antes de exponer

1. Ensayar el guion para mantenerse bajo 20 minutos.
2. Crear o restaurar una base aislada con datos ficticios y cuentas para los
   cinco roles. No reutilizar la base poblada.
3. Probar todos los recorridos, permisos y navegación; tener capturas reales
   de respaldo por si falla la red o el emulador.
4. Confirmar que el repositorio y la carpeta de entrega no contienen `.env`,
   bases de datos, tokens, contraseñas ni datos personales.
5. Decir explícitamente qué verificaciones no se realizaron. No presentar
   wireframes, capturas de laboratorio o pruebas esperadas como resultados
   propios recién ejecutados.
