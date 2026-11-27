document.addEventListener('DOMContentLoaded', () => {
  const lector = document.getElementById('lector-qr');
  const formulario = document.getElementById('form-validar-qr');
  const campoToken = document.getElementById('token-qr');
  const estado = document.getElementById('estado-lector');
  const botonAbrir = document.getElementById('abrir-camara');
  const botonCambiar = document.getElementById('cambiar-camara');
  if (!lector || !formulario || !campoToken) return;

  formulario.addEventListener('submit', (evento) => {
    if (!window.confirm('¿Validar el código y registrar el ingreso del visitante?')) {
      evento.preventDefault();
    }
  });

  const mostrar = (texto) => { if (estado) estado.textContent = texto; };

  if (typeof Html5Qrcode === 'undefined') {
    mostrar('El lector no está disponible en este navegador. Ingresa el código manualmente.');
    return;
  }
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    mostrar(
      'Este navegador no permite abrir la cámara en esta dirección. La cámara requiere una conexión '
      + 'segura (HTTPS) o localhost. Ingresa el código manualmente.',
    );
    return;
  }

  const escaner = new Html5Qrcode('lector-qr');
  const configuracion = {
    fps: 10,
    qrbox: (ancho, alto) => {
      const lado = Math.max(150, Math.floor(Math.min(ancho, alto) * 0.7));
      return { width: lado, height: lado };
    },
  };
  let camaras = [];
  let indiceCamara = -1;
  let activo = false;
  let ocupado = false;

  const alternarBotones = () => {
    if (botonAbrir) botonAbrir.hidden = activo;
    if (botonCambiar) botonCambiar.hidden = !(activo && camaras.length > 1);
  };

  const detener = async () => {
    if (!activo) return;
    try { await escaner.stop(); } catch (error) { /* ya estaba detenida */ }
    activo = false;
    alternarBotones();
  };

  const alLeer = async (texto) => {
    campoToken.value = String(texto || '').trim();
    await detener();
    if (botonAbrir) botonAbrir.textContent = 'Escanear otro código';
    alternarBotones();
    mostrar('Código leído. Confirma para registrar el ingreso.');
  };

  const intentar = async (camara) => {
    try {
      await escaner.start(camara, configuracion, alLeer, () => {});
      activo = true;
      alternarBotones();
      mostrar('Cámara abierta. Apunta al código QR del visitante.');
      return null;
    } catch (error) {
      return error;
    }
  };

  const describirError = (error) => {
    const nombre = error && (error.name || '');
    const texto = String(error || '');
    if (nombre === 'NotAllowedError' || /permission|denied|NotAllowed/i.test(texto)) {
      return 'No se concedió permiso para usar la cámara. Actívalo en el navegador y pulsa "Abrir cámara".';
    }
    if (nombre === 'NotFoundError' || /NotFound|no camera|requested device not found/i.test(texto)) {
      return 'Este dispositivo no tiene una cámara disponible. Ingresa el código manualmente.';
    }
    if (nombre === 'NotReadableError' || /NotReadable|in use/i.test(texto)) {
      return 'La cámara está siendo usada por otra aplicación. Ciérrala y pulsa "Abrir cámara".';
    }
    return 'No se pudo abrir la cámara. Pulsa "Abrir cámara" para reintentar o ingresa el código manualmente.';
  };

  const abrirCamara = async () => {
    if (ocupado || activo) return;
    ocupado = true;
    mostrar('Abriendo la cámara…');
    // Primero la cámara trasera (celulares y tablets); si no existe, cualquier cámara disponible.
    let error = await intentar({ facingMode: 'environment' });
    if (error) {
      try {
        camaras = await Html5Qrcode.getCameras();
      } catch (errorCamaras) {
        camaras = [];
        error = errorCamaras;
      }
      if (camaras.length) {
        indiceCamara = 0;
        error = await intentar(camaras[0].id);
      }
    } else {
      try { camaras = await Html5Qrcode.getCameras(); } catch (errorCamaras) { camaras = []; }
      alternarBotones();
    }
    if (error) {
      mostrar(describirError(error));
      alternarBotones();
    }
    ocupado = false;
  };

  const cambiarCamara = async () => {
    if (ocupado || camaras.length < 2) return;
    ocupado = true;
    await detener();
    indiceCamara = (indiceCamara + 1) % camaras.length;
    const error = await intentar(camaras[indiceCamara].id);
    if (error) mostrar(describirError(error));
    ocupado = false;
  };

  if (botonAbrir) botonAbrir.addEventListener('click', abrirCamara);
  if (botonCambiar) botonCambiar.addEventListener('click', cambiarCamara);
  window.addEventListener('pagehide', () => { detener(); });

  // La cámara se abre sola al entrar a la pantalla.
  abrirCamara();
});
