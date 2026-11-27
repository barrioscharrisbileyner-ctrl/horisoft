import hashlib
import re
import unicodedata
from datetime import timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from residentes.access import propiedades_accesibles
from residentes.models import PropiedadHorizontal, Residencia, UnidadResidencial
from usuarios.models import (
    ROL_ADMINISTRADOR,
    ROL_ADMINISTRATIVO,
    ROL_RESIDENTE,
    ROL_VIGILANTE,
)
from usuarios.permisos import obtener_rol
from .models import (
    AutorizacionVisita,
    IntentoValidacionQR,
    PoliticaVisitas,
    Vigilante,
    Visitante,
)


def crear_vigilante(
    nombre,
    documento,
    propiedad_horizontal,
    telefono='',
    turno=None,
    estado=Vigilante.ESTADO_ACTIVO,
):
    if not nombre or not nombre.strip():
        raise ValueError('El nombre es obligatorio.')
    if not documento or not documento.strip():
        raise ValueError('El documento es obligatorio.')
    if turno is None:
        raise ValueError('El turno es obligatorio.')

    vigilante = Vigilante(
        nombre=nombre.strip(),
        documento=documento.strip(),
        propiedad_horizontal=propiedad_horizontal,
        telefono=telefono.strip() if telefono else '',
        turno=turno,
        estado=estado,
    )
    try:
        vigilante.full_clean()
    except ValidationError as exc:
        raise ValueError('; '.join(msg for messages in exc.message_dict.values() for msg in messages)) from exc
    vigilante.save()
    return vigilante


def actualizar_estado_vigilante(vigilante, estado):
    vigilante.estado = estado
    try:
        vigilante.full_clean()
    except ValidationError as exc:
        raise ValueError('; '.join(msg for messages in exc.message_dict.values() for msg in messages)) from exc
    vigilante.save(update_fields=['estado'])
    return vigilante


def registrar_ingreso(
    nombre,
    documento,
    residencia,
    vigilante=None,
    motivo='',
    placa_vehiculo='',
    registrado_por=None,
    origen=Visitante.ORIGEN_MANUAL,
):
    if not nombre or not nombre.strip():
        raise ValueError('El nombre del visitante es obligatorio.')
    if not documento or not documento.strip():
        raise ValueError('El documento del visitante es obligatorio.')
    if not residencia:
        raise ValueError('Debe indicar la residencia.')
    if vigilante and vigilante.estado != Vigilante.ESTADO_ACTIVO:
        raise ValueError(f'El vigilante "{vigilante.nombre}" no está activo en este turno.')
    if (
        vigilante
        and vigilante.propiedad_horizontal_id != residencia.unidad.propiedad_horizontal_id
    ):
        raise ValueError('El vigilante y la residencia deben pertenecer a la misma copropiedad.')

    propiedad_id = residencia.unidad.propiedad_horizontal_id
    with transaction.atomic():
        PropiedadHorizontal.objects.select_for_update().get(pk=propiedad_id)
        if Visitante.objects.filter(
            documento=documento.strip(),
            estado=Visitante.ESTADO_EN_INSTALACION,
            residencia__unidad__propiedad_horizontal_id=propiedad_id,
        ).exists():
            raise ValueError('Este visitante ya tiene un ingreso activo sin salida registrada en esta copropiedad.')

        visita = Visitante(
            nombre=nombre.strip(),
            documento=documento.strip(),
            residencia=residencia,
            vigilante=vigilante,
            registrado_por=registrado_por,
            origen=origen,
            motivo=motivo.strip() if motivo else '',
            placa_vehiculo=placa_vehiculo.strip() if placa_vehiculo else '',
        )
        try:
            visita.full_clean()
        except ValidationError as exc:
            raise ValueError('; '.join(msg for messages in exc.message_dict.values() for msg in messages)) from exc
        visita.save()
        return visita


def _registrar_intento_qr(
    propiedad,
    usuario,
    token,
    resultado,
    autorizacion=None,
    tipo=IntentoValidacionQR.TIPO_VALIDACION,
):
    return IntentoValidacionQR.objects.create(
        propiedad_horizontal=propiedad,
        autorizacion=autorizacion,
        usuario=usuario,
        huella_token=hashlib.sha256(token.encode('utf-8')).hexdigest(),
        resultado=resultado,
        tipo=tipo,
    )


# Margen para que un código generado "desde ahora" (hora redondeada al minuto) sirva de
# inmediato y no quede como "aún no vigente" por unos segundos de diferencia.
TOLERANCIA_INICIO_VIGENCIA = timedelta(minutes=5)

_PATRON_TOKEN = re.compile(r'[A-Za-z0-9_-]{20,128}')


def normalizar_token(valor):
    """Limpia lo que entrega el lector: espacios, saltos de línea, comillas, caracteres
    invisibles y, si el QR trae una URL o `token=...`, extrae el código."""
    texto = unicodedata.normalize('NFKC', valor or '')
    texto = ''.join(c for c in texto if c.isprintable() and not c.isspace()).strip('\'"')
    if any(c in texto for c in '/=?&:'):
        coincidencias = _PATRON_TOKEN.findall(texto)
        if coincidencias:
            texto = coincidencias[-1]
    return texto


def describir_rechazo(*, token, resultado):
    """Explica por qué se rechazó un código, con datos útiles para el vigilante."""
    base = f'Código rechazado: {resultado.lower()}.'
    token = normalizar_token(token)
    if resultado == IntentoValidacionQR.RESULTADO_NO_ENCONTRADO:
        return (
            f'{base} El texto leído ({len(token)} caracteres) no corresponde a ninguna autorización. '
            'Pide al residente que abra «Mis visitas», muestre el QR con estado Activa y vuelve a escanearlo.'
        )
    autorizacion = AutorizacionVisita.objects.filter(token=token).first() if token else None
    if autorizacion is None:
        return base
    desde = timezone.localtime(autorizacion.valido_desde).strftime('%d/%m/%Y %H:%M')
    hasta = timezone.localtime(autorizacion.valido_hasta).strftime('%d/%m/%Y %H:%M')
    detalles = {
        IntentoValidacionQR.RESULTADO_FUERA_VIGENCIA: f'Aún no está vigente: es válido desde {desde} hasta {hasta}.',
        IntentoValidacionQR.RESULTADO_VENCIDO: f'Su vigencia terminó el {hasta} (era válido desde {desde}).',
        IntentoValidacionQR.RESULTADO_USADO: 'Ya se usó para registrar un ingreso.',
        IntentoValidacionQR.RESULTADO_CANCELADO: 'El residente lo canceló.',
        IntentoValidacionQR.RESULTADO_OTRA_COPROPIEDAD: 'Pertenece a otra copropiedad.',
        IntentoValidacionQR.RESULTADO_DUPLICADO: 'El visitante ya tiene un ingreso activo sin salida registrada.',
    }
    detalle = detalles.get(resultado)
    return f'{base} {detalle}' if detalle else base


def crear_autorizacion_visita(
    *,
    residencia,
    usuario,
    nombre_visitante,
    documento,
    placa,
    valido_desde,
    valido_hasta,
    ahora=None,
):
    ahora = ahora or timezone.now()
    with transaction.atomic():
        unidad = UnidadResidencial.objects.select_for_update().get(pk=residencia.unidad_id)
        residencia = Residencia.objects.select_related('persona').get(pk=residencia.pk)
        if not residencia.activo:
            raise ValidationError('Solo puedes generar códigos para una residencia activa.')
        perfil = getattr(usuario, 'perfil', None)
        if (
            not perfil
            or perfil.rol != ROL_RESIDENTE
            or perfil.persona_id != residencia.persona_id
        ):
            raise ValidationError('La residencia no pertenece a tu usuario.')

        politica = PoliticaVisitas.objects.filter(
            propiedad_horizontal_id=unidad.propiedad_horizontal_id,
        ).first() or PoliticaVisitas(propiedad_horizontal_id=unidad.propiedad_horizontal_id)
        hora_local = timezone.localtime(ahora).time().replace(second=0, microsecond=0)
        if not politica.hora_inicio_generacion <= hora_local < politica.hora_fin_generacion:
            raise ValidationError(
                'La generación de códigos QR está habilitada entre '
                f'{politica.hora_inicio_generacion:%H:%M} y {politica.hora_fin_generacion:%H:%M}.',
                code='qr_fuera_horario',
            )
        if valido_desde < ahora - TOLERANCIA_INICIO_VIGENCIA:
            raise ValidationError('La vigencia no puede comenzar en el pasado.')
        if valido_desde > ahora + timedelta(hours=politica.antelacion_maxima_horas):
            raise ValidationError('La fecha supera la antelación máxima permitida.')
        if valido_hasta <= valido_desde:
            raise ValidationError('La fecha final debe ser posterior a la inicial.')
        if valido_hasta - valido_desde > timedelta(hours=politica.duracion_maxima_horas):
            raise ValidationError('La vigencia supera la duración máxima permitida.')

        AutorizacionVisita.objects.filter(
            residencia__unidad_id=unidad.pk,
            estado=AutorizacionVisita.ESTADO_ACTIVA,
            valido_hasta__lte=ahora,
        ).update(estado=AutorizacionVisita.ESTADO_VENCIDA)
        activas = AutorizacionVisita.objects.filter(
            residencia__unidad_id=unidad.pk,
            estado=AutorizacionVisita.ESTADO_ACTIVA,
            valido_hasta__gt=ahora,
        ).count()
        if activas >= politica.max_qr_activos_por_unidad:
            raise ValidationError('La unidad ya alcanzó el máximo de códigos QR activos.')

        autorizacion = AutorizacionVisita(
            residencia=residencia,
            nombre_visitante=nombre_visitante.strip(),
            documento=documento.strip(),
            placa=placa.strip(),
            valido_desde=valido_desde,
            valido_hasta=valido_hasta,
            creada_por=usuario,
        )
        autorizacion.full_clean()
        autorizacion.save()
        return autorizacion


def registrar_intento_generacion_fuera_horario(residencia, usuario):
    with transaction.atomic():
        residencia = Residencia.objects.select_related('unidad').get(pk=residencia.pk)
        propiedad = PropiedadHorizontal.objects.select_for_update().get(
            pk=residencia.unidad.propiedad_horizontal_id,
        )
        return _registrar_intento_qr(
            propiedad,
            usuario,
            '',
            IntentoValidacionQR.RESULTADO_FUERA_HORARIO,
            tipo=IntentoValidacionQR.TIPO_GENERACION,
        )


def cancelar_autorizacion_visita(autorizacion):
    with transaction.atomic():
        autorizacion = AutorizacionVisita.objects.select_for_update().get(pk=autorizacion.pk)
        if autorizacion.estado != AutorizacionVisita.ESTADO_ACTIVA:
            raise ValidationError('Solo se pueden cancelar códigos QR activos.')
        autorizacion.estado = AutorizacionVisita.ESTADO_CANCELADA
        autorizacion.save(update_fields=['estado'])
        return autorizacion


def validar_autorizacion_visita(*, token, propiedad, usuario, ahora=None):
    token = normalizar_token(token)
    if not token:
        raise ValidationError('Ingresa o escanea un código QR.')
    if obtener_rol(usuario) not in (ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_VIGILANTE):
        raise PermissionDenied
    if not propiedades_accesibles(usuario).filter(pk=propiedad.pk).exists():
        raise PermissionDenied
    ahora = ahora or timezone.now()
    with transaction.atomic():
        propiedad = PropiedadHorizontal.objects.select_for_update().get(pk=propiedad.pk)
        autorizacion = (
            AutorizacionVisita.objects.select_for_update()
            .select_related('residencia__persona', 'residencia__unidad', 'residencia__unidad__propiedad_horizontal')
            .filter(token=token)
            .first()
        )
        if autorizacion is None:
            _registrar_intento_qr(
                propiedad, usuario, token, IntentoValidacionQR.RESULTADO_NO_ENCONTRADO,
            )
            return None, IntentoValidacionQR.RESULTADO_NO_ENCONTRADO

        if autorizacion.residencia.unidad.propiedad_horizontal_id != propiedad.pk:
            resultado = IntentoValidacionQR.RESULTADO_OTRA_COPROPIEDAD
        elif autorizacion.estado == AutorizacionVisita.ESTADO_USADA:
            resultado = IntentoValidacionQR.RESULTADO_USADO
        elif autorizacion.estado == AutorizacionVisita.ESTADO_CANCELADA:
            resultado = IntentoValidacionQR.RESULTADO_CANCELADO
        elif autorizacion.estado == AutorizacionVisita.ESTADO_VENCIDA:
            resultado = IntentoValidacionQR.RESULTADO_VENCIDO
        elif ahora < autorizacion.valido_desde:
            resultado = IntentoValidacionQR.RESULTADO_FUERA_VIGENCIA
        elif ahora >= autorizacion.valido_hasta:
            autorizacion.estado = AutorizacionVisita.ESTADO_VENCIDA
            autorizacion.save(update_fields=['estado'])
            resultado = IntentoValidacionQR.RESULTADO_VENCIDO
        else:
            try:
                visita = registrar_ingreso(
                    nombre=autorizacion.nombre_visitante,
                    documento=autorizacion.documento,
                    residencia=autorizacion.residencia,
                    vigilante=None,
                    placa_vehiculo=autorizacion.placa,
                    registrado_por=usuario,
                    origen=Visitante.ORIGEN_QR,
                )
            except ValueError as exc:
                if 'ingreso activo' not in str(exc):
                    raise
                _registrar_intento_qr(
                    propiedad,
                    usuario,
                    token,
                    IntentoValidacionQR.RESULTADO_DUPLICADO,
                    autorizacion,
                )
                return None, IntentoValidacionQR.RESULTADO_DUPLICADO
            autorizacion.estado = AutorizacionVisita.ESTADO_USADA
            autorizacion.visita = visita
            autorizacion.save(update_fields=['estado', 'visita'])
            _registrar_intento_qr(
                propiedad, usuario, token, IntentoValidacionQR.RESULTADO_VALIDO, autorizacion,
            )
            return visita, IntentoValidacionQR.RESULTADO_VALIDO

        autorizacion_log = (
            None
            if resultado == IntentoValidacionQR.RESULTADO_OTRA_COPROPIEDAD
            else autorizacion
        )
        _registrar_intento_qr(propiedad, usuario, token, resultado, autorizacion_log)
        return None, resultado


def guardar_politica_visitas(propiedad, usuario, datos):
    if obtener_rol(usuario) != ROL_ADMINISTRADOR:
        raise PermissionDenied
    if not propiedades_accesibles(usuario).filter(pk=propiedad.pk).exists():
        raise PermissionDenied
    with transaction.atomic():
        propiedad = PropiedadHorizontal.objects.select_for_update().get(pk=propiedad.pk)
        politica, _ = PoliticaVisitas.objects.select_for_update().get_or_create(
            propiedad_horizontal=propiedad,
        )
        for campo in (
            'hora_inicio_generacion',
            'hora_fin_generacion',
            'max_qr_activos_por_unidad',
            'antelacion_maxima_horas',
            'duracion_maxima_horas',
        ):
            setattr(politica, campo, datos[campo])
        politica.full_clean()
        politica.save()
        return politica


def registrar_salida(visita):
    with transaction.atomic():
        visita = Visitante.objects.select_for_update().get(pk=visita.pk)
        if visita.estado != Visitante.ESTADO_EN_INSTALACION:
            raise ValueError('Esta visita ya tiene una salida registrada.')
        visita.hora_salida = timezone.now()
        visita.estado = Visitante.ESTADO_FINALIZADA
        visita.save(update_fields=['estado', 'hora_salida'])
        return visita
