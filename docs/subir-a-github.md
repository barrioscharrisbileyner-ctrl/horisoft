# Subir Horisoft a GitHub (Windows)

Repositorio: https://github.com/barrioscharrisbileyner-ctrl/horisoft

1. Instala Git para Windows y abre PowerShell. Configura tu identidad una sola vez:
   `git config --global user.name "Tu nombre"` y `git config --global user.email "tu-correo@ejemplo.com"`.
2. Clona el repositorio en una carpeta nueva (fuera de la carpeta del proyecto):
   `git clone https://github.com/barrioscharrisbileyner-ctrl/horisoft.git horisoft-repo`
3. Descomprime `horisoft-kit-entrega_v11_revisado.zip` en una carpeta temporal y copia **su contenido** dentro de `horisoft-repo`, aceptando reemplazar archivos. No uses una copia espejo que borre lo que ya está en el repositorio.
4. Revisa antes de confirmar: `cd horisoft-repo`, luego `git status`. No deben aparecer `.env`, `.venv`, `db.sqlite3`, `node_modules`, `.coverage` ni `private_media`; el `.gitignore` los excluye. Si aparece alguno, no hagas commit y avísame.
5. Confirma y sube:
   `git add .`, `git commit -m "Horisoft v11: pagos, reservas, QR, inventario, manuales y pruebas"`, `git push origin main`
   (si tu rama principal se llama `master`, usa `git push origin master`; lo ves con `git branch`).
6. GitHub no acepta contraseña en `git push`: abre el inicio de sesión del navegador que ofrece Git, o crea un Personal Access Token con permiso `repo` y úsalo como contraseña. Otra opción es GitHub Desktop.
7. Comprueba en una ventana de incógnito que https://github.com/barrioscharrisbileyner-ctrl/horisoft abre sin iniciar sesión (Settings > General > Danger Zone > Change visibility, si está privado) y que la pestaña Actions muestra el flujo «Django CI».
8. Si alguna vez publicaste un `.env` o una contraseña en el repositorio, cámbiala; borrar el archivo no elimina el historial.
