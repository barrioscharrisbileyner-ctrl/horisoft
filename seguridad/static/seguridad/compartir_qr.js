document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('[data-compartir]').forEach((boton) => {
    boton.addEventListener('click', async () => {
      try {
        const respuesta = await fetch(boton.dataset.compartir, { credentials: 'same-origin' });
        if (!respuesta.ok) throw new Error('No fue posible descargar el código QR.');
        const archivo = new File(
          [await respuesta.blob()],
          boton.dataset.nombre,
          { type: 'image/png' },
        );
        if (navigator.canShare && navigator.canShare({ files: [archivo] })) {
          await navigator.share({ files: [archivo], title: 'Código QR de visita' });
          return;
        }
        const url = URL.createObjectURL(archivo);
        const enlace = document.createElement('a');
        enlace.href = url;
        enlace.download = archivo.name;
        enlace.click();
        window.setTimeout(() => URL.revokeObjectURL(url), 1000);
        boton.textContent = 'QR descargado';
      } catch (error) {
        if (error.name !== 'AbortError') {
          window.alert(error.message || 'No se pudo compartir el código QR.');
        }
      }
    });
  });
});
