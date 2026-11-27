from django.core.paginator import Paginator
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from residentes.access import propiedades_accesibles
from usuarios.decorators import rol_requerido
from usuarios.models import (
    ROL_ADMINISTRADOR,
    ROL_ADMINISTRATIVO,
    ROL_PROVEEDOR,
    ROL_RESIDENTE,
    ROL_VIGILANTE,
)

from .models import Notificacion

ROLES_NOTIFICACIONES = (
    ROL_ADMINISTRADOR,
    ROL_ADMINISTRATIVO,
    ROL_RESIDENTE,
    ROL_VIGILANTE,
    ROL_PROVEEDOR,
)


def _notificaciones_usuario(usuario):
    return Notificacion.objects.filter(
        usuario=usuario,
        propiedad_horizontal__in=propiedades_accesibles(usuario),
    )


@rol_requerido(*ROLES_NOTIFICACIONES)
def lista_notificaciones(request):
    notificaciones = _notificaciones_usuario(request.user)
    pagina = Paginator(notificaciones, 20).get_page(request.GET.get('page'))
    return render(request, 'notificaciones/lista.html', {
        'notificaciones': pagina,
        'pagina': pagina,
    })


@rol_requerido(*ROLES_NOTIFICACIONES)
@require_POST
def marcar_leida(request, pk):
    with transaction.atomic():
        notificacion = get_object_or_404(
            _notificaciones_usuario(request.user).select_for_update(),
            pk=pk,
        )
        if notificacion.enlace and url_has_allowed_host_and_scheme(
            notificacion.enlace,
            allowed_hosts=None,
            require_https=False,
        ):
            destino = notificacion.enlace
        else:
            destino = reverse('notificaciones:lista')
        if not notificacion.leida:
            notificacion.leida = True
            notificacion.save(update_fields=['leida'])
    return redirect(destino)
