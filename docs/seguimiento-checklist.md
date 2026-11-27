# Seguimiento de la lista de chequeo Horisoft

Estado local posterior a la revisión. **Cumplido** significa que existe
evidencia en el proyecto; **Parcial** indica que falta una acción o
verificación; **Externo** depende de una cuenta, dispositivo o servicio fuera
del repositorio. No se declaran como terminadas las tareas que no se
ejecutaron.

| Ítem | Estado | Evidencia / acción pendiente |
|---|---|---|
| 1.1 Drive público | Externo | Crear/compartir Drive y verificar enlace desde incógnito. |
| 1.2 Estructura | Parcial | Código, `docs/` y `evidencias/` están organizados en el proyecto; falta replicar la estructura acordada en Drive. |
| 1.3 Nomenclatura | Parcial | Los nuevos entregables usan nombres descriptivos; los manuales Word heredados conservan su convención anterior. |
| 2.1 Requisitos RF/RNF | Cumplido | [requisitos-y-casos-de-uso.md](requisitos-y-casos-de-uso.md). |
| 2.2 Casos de uso/historias | Cumplido | Historias con criterios en [requisitos-y-casos-de-uso.md](requisitos-y-casos-de-uso.md) y diagramas UML válidos de RQ01 a RQ12 con plantilla y estado frente al análisis en `Casos_de_Uso_Horisoft` (PDF y Word, 17/11/2026; `scripts/generar_casos_uso.py`). Reemplazar al entregar el PDF de casos de uso GA2. |
| 2.4 Diagrama de clases | Cumplido | `Diagrama_de_Clases_Horisoft` (PDF y Word, 24/11/2026): 30 clases leídas del código con atributos, métodos, multiplicidades, un diagrama por módulo y tabla de equivalencias con el diagrama de la guía GA4 (`scripts/generar_diagrama_clases.py`). Reemplazar al entregar el diagrama de la guía. |
| 2.5 MER/modelo relacional | Cumplido | MER general y por módulo generados desde la base migrada (`docs/diagramas/mer_*.png`), diccionario de datos de 30 tablas y scripts SQL en `docs/sql/`; todo está en el Manual Técnico. El MER gráfico antiguo de la guía (`diagrama_MER_3.png`) queda reemplazado. |
| 2.6 Prototipos | Cumplido como baja fidelidad | Wireframes en [prototipos.md](prototipos.md); el recorrido visual final aún debe comprobarse. |
| 2.7 Arquitectura | Cumplido | [arquitectura.md](arquitectura.md), ahora con diagrama de componentes. |
| 2.8 Repositorio público propio | Externo | Publicar en repositorio Horisoft propio; la carpeta local está dentro de otra raíz Git y no se creó ningún commit. |
| 2.9 Acceso backend/frontend | Parcial | Monorepo Django + plantillas + Android + prototipo Express explicado en README; publicar y comprobar permisos de lectura. |
| 2.10 Buenas prácticas | Cumplido en esta revisión | Pyflakes sin avisos en las apps modificadas; `npm audit --omit=dev` del lector QR con cero vulnerabilidades; migraciones sincronizadas. |
| 2.11 Plan funcional | Cumplido | Casos manuales CP-55 a CP-75 en [plan-de-pruebas.md](plan-de-pruebas.md), con estado Pendiente hasta el recorrido visual. |
| 2.12 Evidencias de pruebas | Parcial | Cuatro capturas reales previas en `evidencias/`; faltan recorridos/capturas nuevas por rol, Android y Docker. |
| 3.1 Manual de usuario | Cumplido | `Manual_Usuario_Horisoft.docx` y PDF, versión 1.1 (17/11/2026, 31 páginas) según la guía GA10-220501097-AA11-EV01: portada con instructor y control de versiones, procedimientos con objetivo, prerrequisito, pasos y resultado esperado, nueve capturas anotadas, solución de problemas por síntoma/causa/acción, glosario y soporte. El capítulo 11 incluye el correo de soporte y el repositorio (18/11/2026). Falta que otra persona lo pruebe. |
| 3.2 Manual técnico | Cumplido | `Manual_Tecnico_Horisoft.docx` y PDF con identificación, requisitos, diseño (componentes, casos de uso, secuencia, actividades), datos (MER, diccionario y scripts), instalación, operación y anexos. Falta la prueba de instalación por otra persona. |
| 3.3 Video | Por verificar | El aprendiz informa que la grabación está lista; falta subirla y comprobar duración (máx. 20 min), contenido y enlace. Guiones: [demostración](guion_video_demostracion.md) y [libreto final](presentacion-final.md). |
| 3.4 Presentación final | Parcial | [Libreto de 18 minutos](presentacion-final.md); video ya grabado según el aprendiz; faltan las diapositivas visuales en la carpeta de entrega. |
| 4.1 Documentación en Drive | Externo | Reunir documentos, código y evidencias en Drive sin `.env`, bases de datos ni datos personales. |
| 4.2 Funcionalidad | Parcial | 148 pruebas Django pasan en SQLite (3 omitidas) y en MariaDB 10.11 (148 de 148, con concurrencia); `check`, migraciones y Pyflakes limpios. Falta repetir en MySQL 8.4, el recorrido visual web/cámara, Android y Docker. |
| 4.3 Criterios de etapa lectiva | Externo | Verificar con el instructor la rúbrica específica de la etapa. |

## Estado de validación técnica

- Django: 148 pruebas completas pasaron en SQLite (3 omitidas) y en MariaDB 10.11;
  incluye pagos, avisos, comunicaciones, reservas pagadas, concurrencia y validación QR.
- Demo: el comando `crear_datos_demo` se ejecutó dentro de una prueba con
  almacenamiento temporal y creó una política QR y autorización de ejemplo.
- Dependencia de lector QR: `npm audit --omit=dev` reportó cero vulnerabilidades.
- Express: 72 aserciones pasaron; `npm audit` indicó cero vulnerabilidades
  tras el override compatible de `minimatch`.
- MySQL: las tres pruebas de concurrencia (`select_for_update`) pasan en MariaDB
  10.11; falta repetirlas en MySQL 8.4 y aplicar las migraciones al MySQL local.
- Cámara QR en navegador, Android, Docker, video, Drive y repositorio público:
  no validados en esta sesión.

Usa [plan-de-pruebas.md](plan-de-pruebas.md) para anotar resultados manuales.
