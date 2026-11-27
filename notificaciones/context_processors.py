from residentes.access import propiedades_accesibles

from .models import Notificacion


def notificaciones_no_leidas(request):
    usuario = getattr(request, 'user', None)
    if usuario is None or not usuario.is_authenticated:
        return {'notificaciones_no_leidas': 0}
    total = Notificacion.objects.filter(
        usuario=usuario,
        leida=False,
        propiedad_horizontal__in=propiedades_accesibles(usuario),
    ).count()
    return {'notificaciones_no_leidas': total}
