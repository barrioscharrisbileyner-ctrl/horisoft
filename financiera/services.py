from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.urls import reverse
from django.utils import timezone

from residentes.models import Residencia, UnidadResidencial

from .models import CorreccionCuentaCobro, CuentaCobro, Pago, ReportePago


def _hay_duplicado(unidad_id, concepto, fecha_vencimiento, excluir_pk=None):
    """True si la unidad ya tiene una cuenta activa con ese concepto y vencimiento."""
    cuentas = CuentaCobro.objects.filter(
        residencia__unidad_id=unidad_id,
        concepto__iexact=concepto,
        fecha_vencimiento=fecha_vencimiento,
        activo=True,
    )
    if excluir_pk is not None:
        cuentas = cuentas.exclude(pk=excluir_pk)
    return cuentas.exists()


def crear_cuenta(datos, *, residencia):
    concepto = (datos.get('concepto') or '').strip()
    valor = datos.get('valor')
    fecha_vencimiento = datos.get('fecha_vencimiento')
    if not concepto or valor is None or not fecha_vencimiento:
        raise ValidationError('concepto, valor y fecha_vencimiento son obligatorios.')
    valor_decimal = Decimal(str(valor))
    if valor_decimal <= 0:
        raise ValidationError('El valor de la cuenta debe ser mayor que cero.')
    if _hay_duplicado(residencia.unidad_id, concepto, fecha_vencimiento):
        raise ValidationError(
            'Ya existe una cuenta activa de esta unidad con el mismo concepto y vencimiento. '
            'Si es un error, el Administrador puede corregirla o anularla.'
        )
    cuenta = CuentaCobro.objects.create(
        residencia=residencia,
        concepto=concepto,
        valor=valor_decimal,
        fecha_vencimiento=fecha_vencimiento,
    )
    return cuenta


def registrar_pago(cuenta, valor_pagado, metodo_pago, *, usuario=None, referencia=''):
    valor = Decimal(str(valor_pagado))
    if valor <= 0:
        raise ValidationError('valor_pagado debe ser mayor que cero.')
    if metodo_pago not in dict(Pago.METODOS):
        raise ValidationError('Método de pago no válido.')

    with transaction.atomic():
        cuenta_lock = CuentaCobro.objects.select_for_update().get(pk=cuenta.pk)
        if not cuenta_lock.activo:
            raise ValidationError('Esta cuenta está anulada y no admite pagos.')
        if cuenta_lock.estado == CuentaCobro.ESTADO_PAGADA:
            raise ValidationError('Esta cuenta ya se encuentra completamente pagada.')
        saldo = cuenta_lock.valor - cuenta_lock.valor_pagado
        if valor > saldo:
            raise ValidationError(f'El valor pagado excede el saldo pendiente ({saldo}).')
        pago = Pago.objects.create(
            cuenta=cuenta_lock,
            valor_pagado=valor,
            metodo_pago=metodo_pago,
            referencia=referencia,
            registrado_por=usuario,
        )
        return pago


def marcar_cuenta_pagada(cuenta, metodo_pago, nota, *, usuario):
    nota = (nota or '').strip()
    if metodo_pago not in dict(Pago.METODOS):
        raise ValidationError('Método de pago no válido.')
    if not nota:
        raise ValidationError('La nota administrativa es obligatoria.')
    if len(nota) > 100:
        raise ValidationError('La nota administrativa no puede superar 100 caracteres.')

    with transaction.atomic():
        cuenta_lock = CuentaCobro.objects.select_for_update().get(pk=cuenta.pk)
        saldo = cuenta_lock.saldo_pendiente
        if saldo <= 0:
            raise ValidationError('Esta cuenta no tiene saldo pendiente.')
        return registrar_pago(
            cuenta_lock,
            saldo,
            metodo_pago,
            usuario=usuario,
            referencia=nota,
        )


def reportar_pago(cuenta, datos):
    valor = Decimal(str(datos['valor_reportado']))
    with transaction.atomic():
        cuenta_lock = CuentaCobro.objects.select_for_update().get(pk=cuenta.pk)
        if not cuenta_lock.activo or cuenta_lock.saldo_pendiente <= 0:
            raise ValidationError('Esta cuenta no tiene saldo pendiente para reportar.')
        reportes_pendientes = cuenta_lock.reportes_pago.filter(
            estado=ReportePago.ESTADO_POR_VERIFICAR,
        ).aggregate(total=Sum('valor_reportado'))['total'] or Decimal('0.00')
        disponible = cuenta_lock.saldo_pendiente - reportes_pendientes
        if valor > disponible:
            raise ValidationError(
                f'El valor reportado excede el saldo disponible para reportar ({disponible}).',
            )
        reporte = ReportePago(
            cuenta=cuenta_lock,
            valor_reportado=valor,
            fecha_pago=datos['fecha_pago'],
            metodo_pago=datos['metodo_pago'],
            referencia=(datos.get('referencia') or '').strip(),
            comprobante=datos['comprobante'],
        )
        reporte.full_clean()
        reporte.save()
        return reporte


def aprobar_reporte_pago(reporte, usuario):
    with transaction.atomic():
        reporte_lock = ReportePago.objects.select_for_update().get(pk=reporte.pk)
        if reporte_lock.estado != ReportePago.ESTADO_POR_VERIFICAR:
            raise ValidationError('Este reporte ya fue revisado.')
        cuenta = CuentaCobro.objects.select_for_update().get(pk=reporte_lock.cuenta_id)
        if not cuenta.activo:
            raise ValidationError('La cuenta fue anulada; este reporte ya no se puede aprobar.')
        if reporte_lock.valor_reportado > cuenta.saldo_pendiente:
            raise ValidationError('El saldo de la cuenta cambió y ya no cubre este reporte.')
        pago = Pago.objects.create(
            cuenta=cuenta,
            valor_pagado=reporte_lock.valor_reportado,
            metodo_pago=reporte_lock.metodo_pago,
            referencia=reporte_lock.referencia,
            registrado_por=usuario,
        )
        reporte_lock.estado = ReportePago.ESTADO_APROBADO
        reporte_lock.revisado_por = usuario
        reporte_lock.fecha_revision = timezone.now()
        reporte_lock.save(update_fields=['estado', 'revisado_por', 'fecha_revision'])
        from notificaciones.models import Notificacion
        from notificaciones.services import notificar_residencia

        notificar_residencia(
            cuenta.residencia,
            tipo=Notificacion.TIPO_PAGO_APROBADO,
            mensaje=(
                f'Tu reporte de pago por ${reporte_lock.valor_reportado} para '
                f'"{cuenta.concepto}" fue aprobado.'
            ),
            enlace=reverse('financiera:mis_cuentas'),
        )
        return pago


def rechazar_reporte_pago(reporte, usuario, motivo):
    motivo = (motivo or '').strip()
    if not motivo:
        raise ValidationError('El motivo del rechazo es obligatorio.')
    with transaction.atomic():
        reporte_lock = ReportePago.objects.select_for_update().get(pk=reporte.pk)
        if reporte_lock.estado != ReportePago.ESTADO_POR_VERIFICAR:
            raise ValidationError('Este reporte ya fue revisado.')
        reporte_lock.estado = ReportePago.ESTADO_RECHAZADO
        reporte_lock.motivo_rechazo = motivo
        reporte_lock.revisado_por = usuario
        reporte_lock.fecha_revision = timezone.now()
        reporte_lock.save(update_fields=[
            'estado', 'motivo_rechazo', 'revisado_por', 'fecha_revision',
        ])
        from notificaciones.models import Notificacion
        from notificaciones.services import notificar_residencia

        cuenta = reporte_lock.cuenta
        notificar_residencia(
            cuenta.residencia,
            tipo=Notificacion.TIPO_PAGO_RECHAZADO,
            mensaje=(
                f'Tu reporte de pago por ${reporte_lock.valor_reportado} para '
                f'"{cuenta.concepto}" fue rechazado. Motivo: {motivo}'
            ),
            enlace=reverse('financiera:mis_cuentas'),
        )
        return reporte_lock


def marcar_vencida(cuenta):
    with transaction.atomic():
        cuenta_lock = CuentaCobro.objects.select_for_update().get(pk=cuenta.pk)
        if not cuenta_lock.activo:
            raise ValidationError('Esta cuenta está anulada.')
        if cuenta_lock.estado == CuentaCobro.ESTADO_PAGADA:
            raise ValidationError('No se puede marcar como vencida una cuenta ya pagada.')
        cuenta_lock.estado = CuentaCobro.ESTADO_VENCIDA
        cuenta_lock.save(update_fields=['estado'])
        return cuenta_lock


def reabrir_como_pendiente(cuenta):
    with transaction.atomic():
        cuenta_lock = CuentaCobro.objects.select_for_update().get(pk=cuenta.pk)
        if not cuenta_lock.activo:
            raise ValidationError('Esta cuenta está anulada.')
        if cuenta_lock.estado != CuentaCobro.ESTADO_VENCIDA or cuenta_lock.saldo_pendiente <= 0:
            raise ValidationError('Solo se puede reabrir una cuenta vencida con saldo pendiente.')
        cuenta_lock.estado = CuentaCobro.ESTADO_PENDIENTE
        cuenta_lock.save(update_fields=['estado'])
        return cuenta_lock


# A quién se le cobra cuando una unidad tiene varias residencias activas.
_PRIORIDAD_COBRO = {
    Residencia.ROL_PROPIETARIO: 0,
    Residencia.ROL_ARRENDATARIO: 1,
    Residencia.ROL_FAMILIAR: 2,
}


def crear_cuentas_masivas(*, propiedad, concepto, valor, fecha_vencimiento):
    """
    Genera la misma cuenta de cobro (p. ej. la cuota de administración) para
    TODAS las unidades de una copropiedad en una sola operación.

    - Se factura una sola vez por unidad, a la residencia activa con mayor
      prioridad: Propietario, luego Arrendatario, luego Familiar.
    - Las unidades sin residencia activa no se facturan (se informan).
    - Si una unidad ya tiene una cuenta activa con el mismo concepto y la misma
      fecha de vencimiento, se omite para no cobrar dos veces.
    - Todo ocurre en una transacción: o se crean todas o ninguna.

    Devuelve un dict con: creadas, omitidas_duplicadas, sin_residente.
    Las cuentas individuales (cuota diferencial) siguen usando crear_cuenta().
    """
    concepto = (concepto or '').strip()
    if not concepto or valor is None or not fecha_vencimiento:
        raise ValidationError('concepto, valor y fecha_vencimiento son obligatorios.')
    valor_decimal = Decimal(str(valor))
    if valor_decimal <= 0:
        raise ValidationError('El valor de la cuenta debe ser mayor que cero.')

    residencias = Residencia.objects.filter(
        unidad__propiedad_horizontal=propiedad, activo=True,
    ).order_by('unidad_id', 'pk')
    por_unidad = {}
    for residencia in residencias:
        actual = por_unidad.get(residencia.unidad_id)
        if actual is None or (
            _PRIORIDAD_COBRO.get(residencia.rol, 9) < _PRIORIDAD_COBRO.get(actual.rol, 9)
        ):
            por_unidad[residencia.unidad_id] = residencia

    total_unidades = UnidadResidencial.objects.filter(propiedad_horizontal=propiedad).count()
    sin_residente = total_unidades - len(por_unidad)

    with transaction.atomic():
        ya_cobradas = set(
            CuentaCobro.objects.filter(
                residencia__unidad__propiedad_horizontal=propiedad,
                concepto__iexact=concepto,
                fecha_vencimiento=fecha_vencimiento,
                activo=True,
            ).values_list('residencia__unidad_id', flat=True)
        )
        nuevas = [
            CuentaCobro(
                residencia=residencia,
                concepto=concepto,
                valor=valor_decimal,
                fecha_vencimiento=fecha_vencimiento,
            )
            for unidad_id, residencia in por_unidad.items()
            if unidad_id not in ya_cobradas
        ]
        CuentaCobro.objects.bulk_create(nuevas, batch_size=500)

    return {
        'creadas': len(nuevas),
        'omitidas_duplicadas': len(por_unidad) - len(nuevas),
        'sin_residente': sin_residente,
    }


# ---------------------------------------------------------------------------
# Correcciones de cuentas de cobro (solo Administrador): editar o anular una
# cuenta, p. ej. una duplicada por cobro masivo + cobro manual. Siempre con
# observación obligatoria, rastro en CorreccionCuentaCobro y aviso al residente.
# ---------------------------------------------------------------------------

OBSERVACION_MIN_CARACTERES = 10


def _observacion_obligatoria(observacion):
    texto = (observacion or '').strip()
    if len(texto) < OBSERVACION_MIN_CARACTERES:
        raise ValidationError(
            f'La observación es obligatoria (mínimo {OBSERVACION_MIN_CARACTERES} caracteres).'
        )
    if len(texto) > 500:
        raise ValidationError('La observación no puede superar 500 caracteres.')
    return texto


def _datos_cuenta(cuenta):
    return {
        'concepto': cuenta.concepto,
        'valor': f'{Decimal(str(cuenta.valor)):.2f}',
        'fecha_vencimiento': cuenta.fecha_vencimiento.isoformat(),
        'estado': cuenta.estado,
        'activa': cuenta.activo,
    }


def corregir_cuenta(cuenta, *, concepto, valor, fecha_vencimiento, observacion, usuario):
    observacion = _observacion_obligatoria(observacion)
    concepto = (concepto or '').strip()
    if not concepto or valor is None or not fecha_vencimiento:
        raise ValidationError('concepto, valor y fecha_vencimiento son obligatorios.')
    valor_decimal = Decimal(str(valor))
    if valor_decimal <= 0:
        raise ValidationError('El valor de la cuenta debe ser mayor que cero.')

    with transaction.atomic():
        cuenta_lock = CuentaCobro.objects.select_for_update().select_related(
            'residencia__unidad__propiedad_horizontal',
        ).get(pk=cuenta.pk)
        if not cuenta_lock.activo:
            raise ValidationError('La cuenta está anulada y no se puede editar.')
        antes = _datos_cuenta(cuenta_lock)
        valor_anterior = cuenta_lock.valor
        vencimiento_anterior = cuenta_lock.fecha_vencimiento
        concepto_anterior = cuenta_lock.concepto
        if (
            concepto == concepto_anterior
            and valor_decimal == valor_anterior
            and fecha_vencimiento == vencimiento_anterior
        ):
            raise ValidationError('No hay cambios que guardar.')
        if _hay_duplicado(
            cuenta_lock.residencia.unidad_id, concepto, fecha_vencimiento, excluir_pk=cuenta_lock.pk,
        ):
            raise ValidationError(
                'Ya existe otra cuenta activa de esta unidad con el mismo concepto y vencimiento. '
                'Anula la duplicada en lugar de editar esta.'
            )
        cuenta_lock.concepto = concepto
        cuenta_lock.valor = valor_decimal
        cuenta_lock.fecha_vencimiento = fecha_vencimiento
        cuenta_lock.save()
        CorreccionCuentaCobro.objects.create(
            cuenta=cuenta_lock,
            accion=CorreccionCuentaCobro.ACCION_EDICION,
            observacion=observacion,
            datos_anteriores=antes,
            datos_nuevos=_datos_cuenta(cuenta_lock),
            realizado_por=usuario,
        )

        cambios = []
        if concepto != concepto_anterior:
            cambios.append(f'concepto "{concepto_anterior}" → "{concepto}"')
        if valor_decimal != valor_anterior:
            cambios.append(f'valor ${valor_anterior:.2f} → ${valor_decimal:.2f}')
        if fecha_vencimiento != vencimiento_anterior:
            cambios.append(
                f'vencimiento {vencimiento_anterior:%d/%m/%Y} → {fecha_vencimiento:%d/%m/%Y}'
            )
        from notificaciones.models import Notificacion
        from notificaciones.services import notificar_residencia

        notificar_residencia(
            cuenta_lock.residencia,
            tipo=Notificacion.TIPO_CUENTA_CORREGIDA,
            mensaje=(
                f'La administración corrigió tu cuenta de cobro "{concepto_anterior}": '
                f'{"; ".join(cambios)}. Observación: {observacion}'
            ),
            enlace=reverse('financiera:mis_cuentas'),
        )
        return cuenta_lock


def anular_cuenta(cuenta, *, observacion, usuario):
    """Anula (no borra) una cuenta: queda inactiva y con su historial."""
    observacion = _observacion_obligatoria(observacion)
    with transaction.atomic():
        cuenta_lock = CuentaCobro.objects.select_for_update().select_related(
            'residencia__unidad__propiedad_horizontal',
        ).get(pk=cuenta.pk)
        if not cuenta_lock.activo:
            raise ValidationError('La cuenta ya está anulada.')
        if cuenta_lock.valor_pagado > 0 or cuenta_lock.pagos.exists():
            raise ValidationError(
                'La cuenta tiene pagos registrados y no se puede anular. '
                'Regístralo como ajuste o corrige el valor si corresponde.'
            )
        if cuenta_lock.reportes_pago.filter(estado=ReportePago.ESTADO_POR_VERIFICAR).exists():
            raise ValidationError(
                'La cuenta tiene un reporte de pago por verificar. Apruébalo o recházalo antes de anularla.'
            )
        antes = _datos_cuenta(cuenta_lock)
        cuenta_lock.activo = False
        cuenta_lock.save()
        CorreccionCuentaCobro.objects.create(
            cuenta=cuenta_lock,
            accion=CorreccionCuentaCobro.ACCION_ANULACION,
            observacion=observacion,
            datos_anteriores=antes,
            datos_nuevos=_datos_cuenta(cuenta_lock),
            realizado_por=usuario,
        )
        from notificaciones.models import Notificacion
        from notificaciones.services import notificar_residencia

        notificar_residencia(
            cuenta_lock.residencia,
            tipo=Notificacion.TIPO_CUENTA_ANULADA,
            mensaje=(
                f'La administración anuló tu cuenta de cobro "{cuenta_lock.concepto}" '
                f'por ${cuenta_lock.valor} (vencía el {cuenta_lock.fecha_vencimiento:%d/%m/%Y}). '
                f'Observación: {observacion}'
            ),
            enlace=reverse('financiera:mis_cuentas'),
        )
        return cuenta_lock
