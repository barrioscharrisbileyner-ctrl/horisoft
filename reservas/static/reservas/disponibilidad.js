document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('[data-disponibilidad]').forEach((panel) => {
    const zona = document.querySelector(panel.dataset.zona);
    const fecha = document.querySelector(panel.dataset.fecha);
    const inicio = panel.dataset.inicio ? document.querySelector(panel.dataset.inicio) : null;
    const fin = panel.dataset.fin ? document.querySelector(panel.dataset.fin) : null;
    const salida = panel.querySelector('[data-disponibilidad-resultado]');

    const consultar = async () => {
      if (!zona?.value || !fecha?.value) {
        salida.textContent = 'Selecciona una zona y una fecha para consultar la disponibilidad.';
        return;
      }

      const parametros = new URLSearchParams({ zona: zona.value, fecha: fecha.value });
      if (inicio?.value && fin?.value) {
        parametros.set('hora_inicio', inicio.value);
        parametros.set('hora_fin', fin.value);
      }
      try {
        const respuesta = await fetch(`${panel.dataset.endpoint}?${parametros}`, {
          credentials: 'same-origin',
          headers: { Accept: 'application/json' },
        });
        const datos = await respuesta.json();
        if (!respuesta.ok) {
          throw new Error(datos.error || 'No se pudo consultar la disponibilidad.');
        }

        const estado = document.createElement('p');
        estado.className = datos.estado === 'Ocupado' ? 'text-danger mb-2' : 'text-success mb-2';
        estado.textContent = inicio?.value && fin?.value
          ? `Horario seleccionado: ${datos.estado}.`
          : datos.estado === 'Ocupado'
            ? 'La zona tiene horarios ocupados en esta fecha.'
            : 'No hay horarios ocupados en esta fecha.';
        const lista = document.createElement('ul');
        lista.className = 'mb-0';
        datos.intervalos.forEach((intervalo) => {
          const item = document.createElement('li');
          item.textContent = `${intervalo.hora_inicio}–${intervalo.hora_fin}: ${intervalo.estado}`;
          lista.append(item);
        });
        salida.replaceChildren(estado, lista);
      } catch (error) {
        salida.textContent = error.message || 'No se pudo consultar la disponibilidad.';
        salida.className = 'small text-danger';
      }
    };

    [zona, fecha, inicio, fin].filter(Boolean).forEach((campo) => {
      campo.addEventListener('change', consultar);
      campo.addEventListener('input', consultar);
    });
    consultar();
    window.setInterval(consultar, 12000);
  });
});
