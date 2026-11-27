from time import sleep

from django.core.exceptions import ValidationError
from django.db import OperationalError, transaction
from django.urls import reverse
from django.utils import timezone

from .models import Reserva, ZonaComun
from residentes.models import Residencia


MENSAJE_CRUCE = 'Ya existe una reserva activa para esa zona y horario.'


def _hay_cruce_despues_de_error(datos, excluir_pk=None):
    for intento in range(5):
        try:
            return Reserva.hay_cruce(
                datos['zona'],
                datos['fecha'],
                datos['hora_inicio'],
                datos['hora_fin'],
                excluir_pk=excluir_pk,
            )
        except OperationalError:
            if intento == 4:
                raise
            sleep(0.05)
    return False


def guardar_reserva(datos, *, instancia=None):
    return _guardar_reserva_transaccional(datos, instancia=instancia)


def _guardar_reserva_transaccional(datos, *, instancia=None):
    reserva = instancia or Reserva()
    comprobante = datos.get('comprobante')
    archivo_nuevo = comprobante and not getattr(comprobante, '_committed', False)
    nombre_anterior = reserva.comprobante.name if reserva.comprobante else ''
    try:
        with transaction.atomic():
            if reserva.pk:
                reserva = Reserva.objects.select_for_update().get(pk=reserva.pk)
            zona_ids = {datos['zona'].pk}
            if reserva.pk:
                zona_ids.add(reserva.zona_id)
            zonas = {
                zona.pk: zona
                for zona in ZonaComun.objects.select_for_update().filter(
                    pk__in=sorted(zona_ids),
                ).order_by('pk')
            }
            zona = zonas.get(datos['zona'].pk)
            if zona is None:
                raise ValidationError('La zona seleccionada ya no está disponible.')
            if zona.estado != ZonaComun.ESTADO_DISPONIBLE:
                raise ValidationError('La zona seleccionada ya no está disponible.')

            residencia = Residencia.objects.select_for_update().get(pk=datos['residencia'].pk)
            if not residencia.activo:
                raise ValidationError('La residencia seleccionada ya no está activa.')
            if zona.propiedad_horizontal_id != residencia.unidad.propiedad_horizontal_id:
                raise ValidationError('La zona y la residencia deben pertenecer a la misma copropiedad.')
            if Reserva.hay_cruce(
                zona,
                datos['fecha'],
                datos['hora_inicio'],
                datos['hora_fin'],
                excluir_pk=reserva.pk,
            ):
                raise ValidationError(MENSAJE_CRUCE)

            valor_nuevo = zona.costo_reserva
            if (
                reserva.pk
                and valor_nuevo != reserva.valor_a_pagar
                and reserva.estado_pago != Reserva.PAGO_NO_APLICA
            ):
                raise ValidationError(
                    'No se puede cambiar a una zona con un costo distinto después de reportar el pago.',
                )
            if valor_nuevo > 0 and not archivo_nuevo and not reserva.comprobante:
                raise ValidationError('Adjunta un comprobante para reservar esta zona de pago.')

            reserva.zona = zona
            reserva.residencia = residencia
            reserva.fecha = datos['fecha']
            reserva.hora_inicio = datos['hora_inicio']
            reserva.hora_fin = datos['hora_fin']
            reserva.observaciones = datos.get('observaciones', '')
            if archivo_nuevo:
                reserva.comprobante = comprobante
            if not reserva.pk or reserva.estado_pago == Reserva.PAGO_NO_APLICA:
                reserva.valor_a_pagar = valor_nuevo
                reserva.estado_pago = (
                    Reserva.PAGO_POR_VERIFICAR if valor_nuevo > 0 else Reserva.PAGO_NO_APLICA
                )
            elif archivo_nuevo and reserva.estado_pago == Reserva.PAGO_RECHAZADO:
                reserva.estado_pago = Reserva.PAGO_POR_VERIFICAR
                reserva.motivo_rechazo = ''
                reserva.verificado_por = None
                reserva.fecha_verificacion = None
            reserva.save()
            return reserva
    except OperationalError:
        if archivo_nuevo:
            nuevo_nombre = getattr(reserva.comprobante, 'name', '')
            if nuevo_nombre and nuevo_nombre != nombre_anterior:
                reserva.comprobante.storage.delete(nuevo_nombre)
        if _hay_cruce_despues_de_error(
            datos,
            excluir_pk=instancia.pk if instancia else None,
        ):
            raise ValidationError(MENSAJE_CRUCE)
        raise


def cambiar_estado_reserva(reserva, nuevo_estado):
    with transaction.atomic():
        reserva_lock = Reserva.objects.select_for_update().get(pk=reserva.pk)
        ZonaComun.objects.select_for_update().get(pk=reserva_lock.zona_id)
        if nuevo_estado == Reserva.ESTADO_CONFIRMADA and (
            reserva_lock.valor_a_pagar > 0
            and reserva_lock.estado_pago != Reserva.PAGO_VERIFICADO
        ):
            raise ValidationError('El pago debe verificarse antes de confirmar la reserva.')
        if (
            reserva_lock.esta_cancelada
            and nuevo_estado != Reserva.ESTADO_CANCELADA
            and Reserva.hay_cruce(
                reserva_lock.zona,
                reserva_lock.fecha,
                reserva_lock.hora_inicio,
                reserva_lock.hora_fin,
                excluir_pk=reserva_lock.pk,
            )
        ):
            raise ValidationError('No se puede reactivar: ya existe otra reserva activa en ese horario.')
        reserva_lock.estado = nuevo_estado
        reserva_lock.save(update_fields=['estado'])
        return reserva_lock


def verificar_pago_reserva(reserva, usuario, *, motivo_rechazo=''):
    motivo_rechazo = (motivo_rechazo or '').strip()
    with transaction.atomic():
        reserva_lock = Reserva.objects.select_for_update().get(pk=reserva.pk)
        ZonaComun.objects.select_for_update().get(pk=reserva_lock.zona_id)
        if (
            reserva_lock.estado == Reserva.ESTADO_CANCELADA
            or reserva_lock.estado_pago != Reserva.PAGO_POR_VERIFICAR
        ):
            raise ValidationError('Esta reserva no tiene un pago pendiente de verificación.')
        reserva_lock.verificado_por = usuario
        reserva_lock.fecha_verificacion = timezone.now()
        if motivo_rechazo:
            reserva_lock.estado_pago = Reserva.PAGO_RECHAZADO
            reserva_lock.motivo_rechazo = motivo_rechazo.strip()
            reserva_lock.estado = Reserva.ESTADO_CANCELADA
        else:
            reserva_lock.estado_pago = Reserva.PAGO_VERIFICADO
            reserva_lock.motivo_rechazo = ''
            reserva_lock.estado = Reserva.ESTADO_CONFIRMADA
        reserva_lock.save(update_fields=[
            'estado_pago', 'motivo_rechazo', 'verificado_por',
            'fecha_verificacion', 'estado',
        ])
        from notificaciones.models import Notificacion
        from notificaciones.services import notificar_residencia

        if motivo_rechazo:
            tipo = Notificacion.TIPO_RESERVA_RECHAZADA
            mensaje = (
                f'El pago de tu reserva para "{reserva_lock.zona.nombre}" del '
                f'{reserva_lock.fecha:%d/%m/%Y} fue rechazado. Motivo: {motivo_rechazo}'
            )
        else:
            tipo = Notificacion.TIPO_RESERVA_VERIFICADA
            mensaje = (
                f'El pago de tu reserva para "{reserva_lock.zona.nombre}" del '
                f'{reserva_lock.fecha:%d/%m/%Y} fue verificado.'
            )
        notificar_residencia(
            reserva_lock.residencia,
            tipo=tipo,
            mensaje=mensaje,
            enlace=reverse('reservas:lista'),
        )
        return reserva_lock


def eliminar_reserva(reserva):
    with transaction.atomic():
        reserva_lock = Reserva.objects.select_for_update().get(pk=reserva.pk)
        ZonaComun.objects.select_for_update().get(pk=reserva_lock.zona_id)
        archivo = reserva_lock.comprobante
        if archivo:
            storage = archivo.storage
            nombre = archivo.name
            transaction.on_commit(lambda: storage.delete(nombre))
        reserva_lock.delete()
