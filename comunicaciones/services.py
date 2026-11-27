from django.db.models import Q
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db import transaction
from django.urls import reverse

from residentes.access import propiedades_accesibles
from usuarios.models import (
    ROL_ADMINISTRADOR,
    ROL_ADMINISTRATIVO,
    ROL_PROVEEDOR,
    ROL_RESIDENTE,
    ROL_VIGILANTE,
)
from usuarios.permisos import obtener_rol

from .models import Comunicado


def crear_comunicado(
    titulo,
    contenido,
    dirigido_a,
    autor,
    propiedad_horizontal,
    tipo=Comunicado.TIPO_OTRO,
    fecha_evento=None,
    vigencia_hasta=None,
):
    if not titulo or not titulo.strip():
        raise ValueError('El título es obligatorio.')
    if not contenido or not contenido.strip():
        raise ValueError('El contenido es obligatorio.')
    if not dirigido_a:
        raise ValueError('Debe indicar un destinatario válido.')
    if not autor:
        raise ValueError('Debe indicar el autor del comunicado.')

    with transaction.atomic():
        comunicado = Comunicado(
            titulo=titulo.strip(),
            contenido=contenido.strip(),
            tipo=tipo,
            fecha_evento=fecha_evento,
            vigencia_hasta=vigencia_hasta,
            dirigido_a=dirigido_a,
            autor=autor,
            propiedad_horizontal=propiedad_horizontal,
        )
        try:
            comunicado.full_clean()
        except ValidationError as exc:
            raise ValueError('; '.join(msg for messages in exc.message_dict.values() for msg in messages)) from exc
        comunicado.save()
        if comunicado.tipo == Comunicado.TIPO_EMERGENCIA:
            from notificaciones.models import Notificacion
            from notificaciones.services import notificar_residentes

            notificar_residentes(
                propiedad_horizontal,
                tipo=Notificacion.TIPO_EMERGENCIA,
                mensaje=f'Emergencia: {comunicado.titulo}. {comunicado.contenido}',
                enlace=reverse('comunicaciones:comunicados'),
            )
    return comunicado


def archivar_comunicado(comunicado):
    if comunicado.estado == Comunicado.ESTADO_ARCHIVADO:
        raise ValueError('El comunicado ya está archivado.')
    comunicado.estado = Comunicado.ESTADO_ARCHIVADO
    comunicado.save(update_fields=['estado', 'fecha_actualizacion'])
    return comunicado


def listar_comunicados_para_usuario(user):
    if not user or not user.is_authenticated:
        return Comunicado.objects.none()
    rol = obtener_rol(user)
    qs = Comunicado.objects.filter(propiedad_horizontal__in=propiedades_accesibles(user))
    if rol in {ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO}:
        return qs
    if rol in {ROL_RESIDENTE, ROL_VIGILANTE, ROL_PROVEEDOR}:
        return qs.filter(
            estado=Comunicado.ESTADO_PUBLICADO,
        ).filter(
            Q(vigencia_hasta__isnull=True) | Q(vigencia_hasta__gte=timezone.localdate()),
        )
    return qs.none()


def comunicados_urgentes_para_usuario(user):
    if not user or not user.is_authenticated:
        return Comunicado.objects.none()
    return Comunicado.objects.filter(
        estado=Comunicado.ESTADO_PUBLICADO,
        tipo=Comunicado.TIPO_EMERGENCIA,
        propiedad_horizontal__in=propiedades_accesibles(user),
    ).filter(
        Q(vigencia_hasta__isnull=True) | Q(vigencia_hasta__gte=timezone.localdate()),
    ).order_by('-fecha_publicacion')
