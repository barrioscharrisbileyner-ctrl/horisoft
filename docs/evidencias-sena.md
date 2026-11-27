# Evidencias técnicas para entrega SENA

Este documento describe cómo producir evidencias reproducibles sin incluir
credenciales, datos personales ni una copia de la base real.

## Evidencias de implementación

1. **Arquitectura:** explicar las apps y responsabilidades usando
   [arquitectura.md](arquitectura.md).
2. **Modelo de datos:** consultar los diagramas de clases y MER en
   [modelo-datos.md](modelo-datos.md); el esquema se deriva de modelos y
   migraciones. Sustituye datos reales por datos ficticios antes de compartir
   capturas.
3. **Reglas de negocio:** mostrar validaciones de reservas, PQR, pagos,
   proveedores y cargas documentales, junto con sus pruebas automatizadas.
4. **API:** guardar el JSON de `GET /api/v1/schema/` y documentar un ejemplo de
   login con tokens ficticios o redactados.
5. **Seguridad:** presentar controles de autenticación, permisos, throttling,
   auditoría y descarga privada descritos en [seguridad.md](seguridad.md).
6. **Despliegue:** capturar el estado de Docker Compose y Nginx solo cuando
   Docker esté instalado y configurado; no mostrar el contenido de `.env`.
7. **CI:** mostrar la ejecución de GitHub Actions y conservar el reporte de
   cobertura; no adjuntar logs que incluyan variables de entorno.

## Comandos de validación

Ejecuta desde la carpeta que contiene `manage.py`:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
coverage run manage.py test
coverage report --fail-under=55
```

Para validar la configuración de producción, define temporalmente variables
de entorno seguras en la sesión local y ejecuta:

```powershell
python manage.py check --deploy --fail-level WARNING
```

No uses capturas de la consola si muestran claves, URLs privadas o registros de
personas. Las evidencias deben provenir de una base de pruebas con datos
ficticios.

## Resultados de validación de esta iteración

| Componente | Evidencia ejecutada | Resultado | Estado / pendiente |
|---|---|---|---|
| Django | `.venv\Scripts\python.exe manage.py check` | Sin problemas | Cumple |
| Django | `makemigrations --check --dry-run` | No hay cambios de migración pendientes; el historial de MySQL no se pudo consultar en esta sesión porque el servidor local no estaba disponible | Cumple en modelos; historial del servidor por verificar |
| Django | `manage.py test` | 148 pruebas, 0 fallidas en SQLite (3 omitidas) y en MariaDB 10.11 (148 ejecutadas) | Cumple |
| Laragon/MySQL | `migrate --plan` sobre la base configurada | No se pudo consultar en esta iteración; las migraciones recientes de reservas y QR no se aplicaron al MySQL local | Pendiente |
| MySQL vacío | Crear base temporal aislada, ejecutar todas las migraciones, contar tablas y eliminarla | 36 tablas creadas; migraciones completas; base temporal eliminada | Cumple |
| Comandos de instalación | `crear_administrador`, `crear_datos_demo` y `runserver` en la base temporal | Comandos terminaron correctamente; `/api/v1/health/` respondió HTTP 200; base eliminada | Cumple |
| Laragon/MySQL real | Migraciones aplicadas en fases anteriores tras respaldos previos | Evidencia histórica; falta aplicar/verificar las migraciones recientes en MySQL | Pendiente de nueva comprobación |
| Express | `npm test` | 72 aserciones, 0 fallidas | Cumple |
| Express | `npm audit --omit=dev` | 0 vulnerabilidades de producción | Cumple |
| Express | `npm audit` | 0 vulnerabilidades después de actualizar `minimatch` a una versión compatible | Cumple con Node.js 20 o 22+ |
| Python | Pyflakes en las apps y superficies modificadas | 0 avisos | Cumple |
| Android | `gradlew.bat assembleDebug` con SDK configurado | Build exitoso; APK debug generado | Cumple; no verificado visualmente |
| Docker | `docker compose config --quiet` con valores temporales de validación | Configuración válida | Cumple |
| Docker | `docker compose up --build` | No ejecutado: Docker Engine no está disponible | Pendiente del aprendiz |
| Documentación | README, requisitos e historias, UML/MER, wireframes, plan de pruebas y guion de presentación; manuales Word existentes | Entregables Markdown disponibles; manual de usuario incorpora tres capturas reales | Cumple en documentación local; completar tres capturas de usuario, MER en manual técnico, video y diapositivas visuales |
| Módulos Django | Pagos residentes, comunicados, reservas pagadas, disponibilidad y visitas QR | 20 pruebas de reservas, 15 pruebas de seguridad y 148 pruebas en la suite completa; `manage.py check` sin problemas | Cumple en pruebas automatizadas; revisión manual CRUD por rol aún pendiente |

Las migraciones reales anteriores se ejecutaron después de copias de seguridad
guardadas fuera del repositorio. Las migraciones nuevas requieren verificación
en MySQL antes de desplegar. No se incluyen dumps ni se agregan datos de
demostración a una base poblada.

## Pendientes que requieren el entorno del aprendiz

- Compartir la carpeta de Drive y el repositorio propio; verificar permisos
  desde una sesión incógnita y revisar archivos antes de hacerlos públicos.
- Grabar el video, crear las diapositivas visuales y completar las capturas
  faltantes de los manuales usando una base ficticia.
- Ejecutar recorrido web por los cinco roles, probar Android en emulador y
  desplegar Docker cuando esos servicios estén disponibles.
- Registrar los resultados observados para los casos marcados Pendiente en
  [plan-de-pruebas.md](plan-de-pruebas.md).
