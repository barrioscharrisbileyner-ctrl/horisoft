from django.core.exceptions import ValidationError

from residentes.models import Residencia
from usuarios.models import PerfilUsuario, ROL_RESIDENTE

from .models import Notificacion


def _validar_enlace(enlace):
    if enlace and (not enlace.startswith('/') or enlace.startswith('//')):
        raise ValidationError('El enlace de la notificación debe ser una ruta interna.')


def crear_notificacion(*, usuario, propiedad_horizontal, tipo, mensaje, enlace=''):
    _validar_enlace(enlace)
    notificacion = Notificacion(
        usuario=usuario,
        propiedad_horizontal=propiedad_horizontal,
        tipo=tipo,
        mensaje=mensaje.strip(),
        enlace=enlace,
    )
    notificacion.full_clean()
    notificacion.save()
    return notificacion


def notificar_residencia(residencia, *, tipo, mensaje, enlace=''):
    if not isinstance(residencia, Residencia):
        raise ValidationError('La notificación requiere una residencia válida.')
    perfil = PerfilUsuario.objects.filter(
        persona_id=residencia.persona_id,
        rol=ROL_RESIDENTE,
        user__is_active=True,
    ).select_related('user').first()
    if perfil is None:
        return None
    return crear_notificacion(
        usuario=perfil.user,
        propiedad_horizontal=residencia.unidad.propiedad_horizontal,
        tipo=tipo,
        mensaje=mensaje,
        enlace=enlace,
    )


def notificar_residentes(propiedad_horizontal, *, tipo, mensaje, enlace=''):
    _validar_enlace(enlace)
    perfiles = PerfilUsuario.objects.filter(
        rol=ROL_RESIDENTE,
        user__is_active=True,
        persona__residencias__activo=True,
        persona__residencias__unidad__propiedad_horizontal=propiedad_horizontal,
    ).select_related('user').distinct()
    notificaciones = [
        Notificacion(
            usuario=perfil.user,
            propiedad_horizontal=propiedad_horizontal,
            tipo=tipo,
            mensaje=mensaje.strip(),
            enlace=enlace,
        )
        for perfil in perfiles
    ]
    for notificacion in notificaciones:
        notificacion.full_clean()
    return Notificacion.objects.bulk_create(notificaciones)
