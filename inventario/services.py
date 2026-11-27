from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum

from .models import ItemInventario, MovimientoInventario


def crear_item(
    nombre,
    categoria,
    cantidad,
    propiedad_horizontal,
    ubicacion='',
    estado=ItemInventario.ESTADO_BUENO,
    cantidad_minima=0,
):
    if not nombre or not nombre.strip():
        raise ValueError('El nombre es obligatorio.')
    if not categoria or not categoria.strip():
        raise ValueError('La categoría es obligatoria.')
    if cantidad is None or cantidad < 0:
        raise ValueError('La cantidad debe ser un número mayor o igual a cero.')

    item = ItemInventario(
        nombre=nombre.strip(),
        categoria=categoria.strip(),
        cantidad=int(cantidad),
        cantidad_minima=int(cantidad_minima),
        propiedad_horizontal=propiedad_horizontal,
        ubicacion=ubicacion.strip() if ubicacion else '',
        estado=estado,
    )
    try:
        item.full_clean()
    except ValidationError as exc:
        raise ValueError('; '.join(msg for messages in exc.message_dict.values() for msg in messages)) from exc
    item.save()
    return item


def actualizar_cantidad(item, cantidad):
    if cantidad is None or cantidad < 0:
        raise ValueError('La cantidad debe ser un número mayor o igual a cero.')
    item.cantidad = int(cantidad)
    item.save(update_fields=['cantidad'])
    return item


def actualizar_estado(item, estado):
    item.estado = estado
    try:
        item.full_clean()
    except ValidationError as exc:
        raise ValueError('; '.join(msg for messages in exc.message_dict.values() for msg in messages)) from exc
    item.save(update_fields=['estado'])
    return item


# ---------------------------------------------------------------------------
# Movimientos de inventario: salidas, retornos, ingresos y correcciones.
# Cada operación bloquea la fila del ítem para que dos personas no saquen o
# devuelvan las mismas unidades a la vez, y deja un MovimientoInventario.
# ---------------------------------------------------------------------------

CAMPOS_CORREGIBLES = ('nombre', 'categoria', 'cantidad', 'cantidad_minima', 'ubicacion', 'estado')


def _entero_positivo(valor, nombre='La cantidad'):
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        raise ValueError(f'{nombre} debe ser un número entero.') from None
    if numero <= 0:
        raise ValueError(f'{nombre} debe ser mayor que cero.')
    return numero


def _texto_obligatorio(valor, nombre, maximo):
    texto = (valor or '').strip()
    if not texto:
        raise ValueError(f'{nombre} es obligatorio.')
    if len(texto) > maximo:
        raise ValueError(f'{nombre} no puede superar {maximo} caracteres.')
    return texto


def _bloquear_item(item_id):
    return ItemInventario.objects.select_for_update().get(pk=item_id)


def registrar_salida(item, cantidad, destino, motivo, responsable, *, usuario=None, observaciones=''):
    """Saca unidades de la ubicación base del ítem hacia otra ubicación."""
    cantidad = _entero_positivo(cantidad)
    destino = _texto_obligatorio(destino, 'El destino', 200)
    motivo = _texto_obligatorio(motivo, 'El motivo o evento', 200)
    responsable = _texto_obligatorio(responsable, 'La persona que recibe', 150)
    with transaction.atomic():
        item_bloqueado = _bloquear_item(item.pk)
        origen = item_bloqueado.ubicacion or 'Sin ubicación'
        if destino.casefold() == origen.casefold():
            raise ValueError('El destino debe ser distinto de la ubicación de origen.')
        if cantidad > item_bloqueado.cantidad:
            raise ValueError(
                f'Solo hay {item_bloqueado.cantidad} disponibles en {origen}.'
            )
        antes = item_bloqueado.cantidad
        item_bloqueado.cantidad = antes - cantidad
        item_bloqueado.save(update_fields=['cantidad'])
        return MovimientoInventario.objects.create(
            item=item_bloqueado,
            tipo=MovimientoInventario.TIPO_SALIDA,
            cantidad=cantidad,
            cantidad_antes=antes,
            cantidad_despues=item_bloqueado.cantidad,
            ubicacion_origen=origen,
            ubicacion_destino=destino,
            motivo=motivo,
            responsable=responsable,
            observaciones=(observaciones or '').strip(),
            registrado_por=usuario,
        )


def registrar_retorno(salida, cantidad, responsable, *, usuario=None, observaciones=''):
    """Devuelve (total o parcialmente) lo sacado en una salida a su ubicación inicial."""
    cantidad = _entero_positivo(cantidad)
    responsable = _texto_obligatorio(responsable, 'La persona que entrega', 150)
    with transaction.atomic():
        item_bloqueado = _bloquear_item(salida.item_id)
        salida_actual = MovimientoInventario.objects.get(pk=salida.pk)
        if salida_actual.tipo != MovimientoInventario.TIPO_SALIDA:
            raise ValueError('Solo se puede registrar el retorno de una salida.')
        pendiente = salida_actual.cantidad_pendiente
        if pendiente <= 0:
            raise ValueError('Esta salida ya fue devuelta por completo.')
        if cantidad > pendiente:
            raise ValueError(f'Solo quedan {pendiente} por retornar de esta salida.')
        antes = item_bloqueado.cantidad
        item_bloqueado.cantidad = antes + cantidad
        item_bloqueado.save(update_fields=['cantidad'])
        return MovimientoInventario.objects.create(
            item=item_bloqueado,
            tipo=MovimientoInventario.TIPO_RETORNO,
            cantidad=cantidad,
            cantidad_antes=antes,
            cantidad_despues=item_bloqueado.cantidad,
            ubicacion_origen=salida_actual.ubicacion_destino,
            ubicacion_destino=salida_actual.ubicacion_origen,
            motivo=f'Retorno: {salida_actual.motivo}'[:200],
            responsable=responsable,
            observaciones=(observaciones or '').strip(),
            salida_relacionada=salida_actual,
            registrado_por=usuario,
        )


def registrar_ingreso(item, cantidad, motivo, *, usuario=None, responsable='', observaciones=''):
    """Suma unidades nuevas al ítem (compra, donación, reposición)."""
    cantidad = _entero_positivo(cantidad)
    motivo = _texto_obligatorio(motivo, 'El motivo del ingreso', 200)
    with transaction.atomic():
        item_bloqueado = _bloquear_item(item.pk)
        antes = item_bloqueado.cantidad
        item_bloqueado.cantidad = antes + cantidad
        item_bloqueado.save(update_fields=['cantidad'])
        return MovimientoInventario.objects.create(
            item=item_bloqueado,
            tipo=MovimientoInventario.TIPO_INGRESO,
            cantidad=cantidad,
            cantidad_antes=antes,
            cantidad_despues=item_bloqueado.cantidad,
            ubicacion_destino=item_bloqueado.ubicacion or 'Sin ubicación',
            motivo=motivo,
            responsable=(responsable or '').strip()[:150],
            observaciones=(observaciones or '').strip(),
            registrado_por=usuario,
        )


def corregir_item(item, datos, *, usuario=None, motivo=''):
    """Corrige datos del ítem. Si cambia la cantidad exige un motivo y deja un Ajuste."""
    motivo = (motivo or '').strip()
    with transaction.atomic():
        item_bloqueado = _bloquear_item(item.pk)
        antes = item_bloqueado.cantidad
        for campo in CAMPOS_CORREGIBLES:
            if campo not in datos:
                continue
            valor = datos[campo]
            if campo in ('cantidad', 'cantidad_minima'):
                try:
                    valor = int(valor)
                except (TypeError, ValueError):
                    raise ValueError('Las cantidades deben ser números enteros.') from None
            elif campo in ('nombre', 'categoria', 'ubicacion'):
                valor = (valor or '').strip()
            setattr(item_bloqueado, campo, valor)
        try:
            item_bloqueado.full_clean()
        except ValidationError as exc:
            raise ValueError('; '.join(exc.messages)) from exc
        diferencia = item_bloqueado.cantidad - antes
        if diferencia != 0 and not motivo:
            raise ValueError('Indica el motivo de la corrección de la cantidad.')
        item_bloqueado.save()
        if diferencia != 0:
            MovimientoInventario.objects.create(
                item=item_bloqueado,
                tipo=MovimientoInventario.TIPO_AJUSTE,
                cantidad=abs(diferencia),
                cantidad_antes=antes,
                cantidad_despues=item_bloqueado.cantidad,
                ubicacion_destino=item_bloqueado.ubicacion or 'Sin ubicación',
                motivo=motivo[:200],
                observaciones=(
                    'Corrección que aumenta la cantidad.' if diferencia > 0
                    else 'Corrección que disminuye la cantidad.'
                ),
                registrado_por=usuario,
            )
        return item_bloqueado


def ajustar_cantidad(item, nueva_cantidad, motivo, *, usuario=None):
    return corregir_item(item, {'cantidad': nueva_cantidad}, usuario=usuario, motivo=motivo)


def cantidades_fuera(item_ids):
    """Devuelve {item_id: unidades fuera de la ubicación base} (salidas menos retornos)."""
    item_ids = list(item_ids)
    if not item_ids:
        return {}

    def sumas(tipo):
        filas = (
            MovimientoInventario.objects.filter(item_id__in=item_ids, tipo=tipo)
            .order_by()
            .values_list('item_id')
            .annotate(total=Sum('cantidad'))
        )
        return dict(filas)

    salidas = sumas(MovimientoInventario.TIPO_SALIDA)
    retornos = sumas(MovimientoInventario.TIPO_RETORNO)
    return {i: salidas.get(i, 0) - retornos.get(i, 0) for i in item_ids}
