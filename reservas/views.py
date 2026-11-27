"""
Vistas de Zonas Comunes y Reservas.

Mismo patrón del módulo Residentes (lista paginada de 10, crear/editar que
comparten plantilla, eliminar solo por POST), más control de acceso por rol:

  - Administrador / Administrativo: gestionan zonas y todas las reservas.
  - Residente: ve zonas y SUS reservas; reserva a nombre de sus residencias y
    puede cancelar las suyas.
  - Vigilante: solo consulta (zonas y reservas).
"""
from datetime import date, time
from pathlib import Path

from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import ProtectedError
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from usuarios.decorators import rol_requerido
from usuarios.models import ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_RESIDENTE
from usuarios.permisos import ESCRIBIR_RESERVAS, GESTION, USO_RESERVAS, obtener_rol

from residentes.access import filtrar_por_propiedad
from .forms import ReservaForm, ZonaComunForm
from .models import Reserva, ZonaComun
from .services import (
    cambiar_estado_reserva,
    eliminar_reserva as eliminar_reserva_servicio,
    guardar_reserva,
    verificar_pago_reserva,
)


def _reservas_visibles(usuario):
    """Todas las reservas, salvo para un Residente: solo las de sus residencias."""
    reservas = filtrar_por_propiedad(
        Reserva.objects.select_related('zona', 'residencia__persona', 'residencia__unidad'),
        usuario,
        'zona__propiedad_horizontal',
    )
    if obtener_rol(usuario) == ROL_RESIDENTE:
        perfil = getattr(usuario, 'perfil', None)
        persona = perfil.persona if perfil else None
        return reservas.filter(residencia__persona=persona) if persona else reservas.none()
    return reservas


# ----------------------------------------------------------------------
# ZONAS COMUNES
# ----------------------------------------------------------------------
@rol_requerido(*USO_RESERVAS)
def lista_zonas(request):
    pagina = Paginator(
        filtrar_por_propiedad(ZonaComun.objects.all(), request.user), 10,
    ).get_page(request.GET.get('page'))
    return render(request, 'reservas/zonas_lista.html', {
        'seccion': 'zonas', 'zonas': pagina,
        'puede_reservar': obtener_rol(request.user) in ESCRIBIR_RESERVAS,
    })


@rol_requerido(*GESTION)
def crear_zona(request):
    form = ZonaComunForm(request.POST or None, usuario=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Zona común creada correctamente.')
        return redirect('reservas:zonas')
    return render(request, 'reservas/zona_form.html', {
        'seccion': 'zonas', 'form': form, 'titulo': 'Nueva zona común'})


@rol_requerido(*GESTION)
def editar_zona(request, pk):
    zona = get_object_or_404(
        filtrar_por_propiedad(ZonaComun.objects.all(), request.user), pk=pk,
    )
    form = ZonaComunForm(request.POST or None, instance=zona, usuario=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Zona común actualizada correctamente.')
        return redirect('reservas:zonas')
    return render(request, 'reservas/zona_form.html', {
        'seccion': 'zonas', 'form': form, 'titulo': f'Editar zona: {zona.nombre}'})


@rol_requerido(*GESTION)
def eliminar_zona(request, pk):
    zona = get_object_or_404(
        filtrar_por_propiedad(ZonaComun.objects.all(), request.user), pk=pk,
    )
    if request.method == 'POST':
        try:
            zona.delete()
            messages.success(request, f'Zona "{zona.nombre}" eliminada.')
        except ProtectedError:
            messages.error(
                request,
                f'No se puede eliminar "{zona.nombre}": tiene reservas. Márcala como Inactiva.')
    return redirect('reservas:zonas')


# ----------------------------------------------------------------------
# RESERVAS
# ----------------------------------------------------------------------
@rol_requerido(*USO_RESERVAS)
def lista_reservas(request):
    reservas = _reservas_visibles(request.user)

    estado = request.GET.get('estado', '').strip()
    zona = request.GET.get('zona', '').strip()
    fecha = request.GET.get('fecha', '').strip()
    if estado:
        reservas = reservas.filter(estado=estado)
    if zona.isdigit():
        reservas = reservas.filter(zona_id=int(zona))
    if fecha:
        reservas = reservas.filter(fecha=fecha)

    pagina = Paginator(reservas, 10).get_page(request.GET.get('page'))
    rol = obtener_rol(request.user)
    return render(request, 'reservas/reservas_lista.html', {
        'seccion': 'reservas', 'reservas': pagina,
        'estado_filtro': estado, 'zona_filtro': zona,
        'fecha_filtro': fecha,
        'estados': Reserva.ESTADO_CHOICES,
        'zonas': filtrar_por_propiedad(ZonaComun.objects.all(), request.user),
        'puede_reservar': rol in ESCRIBIR_RESERVAS,
        'puede_gestionar': rol in GESTION,
        'puede_eliminar': rol == ROL_ADMINISTRADOR,
        'reservas_por_verificar': (
            _reservas_pago_visibles(request.user).count() if rol in GESTION else 0
        ),
    })


@rol_requerido(*ESCRIBIR_RESERVAS)
def crear_reserva(request):
    inicial = {'zona': request.GET.get('zona')} if request.method == 'GET' else None
    form = ReservaForm(
        request.POST or None,
        request.FILES or None,
        usuario=request.user,
        initial=inicial,
    )
    if request.method == 'POST' and form.is_valid():
        try:
            reserva = guardar_reserva(form.cleaned_data)
            if reserva.estado_pago == Reserva.PAGO_POR_VERIFICAR:
                messages.success(
                    request,
                    'La reserva quedó apartada y su comprobante está pendiente de verificación.',
                )
            else:
                messages.success(request, 'Reserva creada correctamente (queda Pendiente de confirmación).')
            return redirect('reservas:lista')
        except ValidationError as exc:
            form.add_error(None, '; '.join(exc.messages))

    # Un Residente sin residencia activa no puede reservar: se le explica por qué.
    sin_residencia = not form.fields['residencia'].queryset.exists()
    return render(request, 'reservas/reserva_form.html', {
        'seccion': 'reservas', 'form': form, 'titulo': 'Nueva reserva',
        'sin_residencia': sin_residencia})


@rol_requerido(*GESTION)
def editar_reserva(request, pk):
    reserva = get_object_or_404(_reservas_visibles(request.user), pk=pk)
    form = ReservaForm(
        request.POST or None,
        request.FILES or None,
        instance=reserva,
        usuario=request.user,
    )
    if request.method == 'POST' and form.is_valid():
        try:
            guardar_reserva(form.cleaned_data, instancia=reserva)
            messages.success(request, 'Reserva actualizada correctamente.')
            return redirect('reservas:lista')
        except ValidationError as exc:
            form.add_error(None, '; '.join(exc.messages))
    return render(request, 'reservas/reserva_form.html', {
        'seccion': 'reservas', 'form': form, 'titulo': 'Editar reserva', 'sin_residencia': False})


@rol_requerido(*ESCRIBIR_RESERVAS)
@require_POST
def cambiar_estado(request, pk):
    # Para un Residente, _reservas_visibles solo incluye las suyas: una ajena da 404.
    reserva = get_object_or_404(_reservas_visibles(request.user), pk=pk)
    nuevo = request.POST.get('estado', '')

    if nuevo not in dict(Reserva.ESTADO_CHOICES):
        messages.error(request, 'Estado no válido.')
        return redirect('reservas:lista')
    # Un Residente solo puede cancelar; confirmar es del personal administrativo.
    if obtener_rol(request.user) == ROL_RESIDENTE and nuevo != Reserva.ESTADO_CANCELADA:
        raise PermissionDenied
    try:
        cambiar_estado_reserva(reserva, nuevo)
    except ValidationError as exc:
        messages.error(request, '; '.join(exc.messages))
        return redirect('reservas:lista')
    messages.success(request, f'La reserva quedó {nuevo.lower()}.')
    return redirect('reservas:lista')


@rol_requerido(ROL_ADMINISTRADOR)
@require_POST
def eliminar_reserva(request, pk):
    reserva = get_object_or_404(_reservas_visibles(request.user), pk=pk)
    eliminar_reserva_servicio(reserva)
    messages.success(request, 'Reserva eliminada.')
    return redirect('reservas:lista')


@rol_requerido(*USO_RESERVAS)
def disponibilidad_reserva(request):
    zona_id = request.GET.get('zona')
    fecha_raw = request.GET.get('fecha')
    if not zona_id or not fecha_raw:
        return JsonResponse({'error': 'Indica la zona y la fecha.'}, status=400)
    try:
        fecha = date.fromisoformat(fecha_raw)
    except ValueError:
        return JsonResponse({'error': 'La fecha no es válida.'}, status=400)
    zona = get_object_or_404(
        filtrar_por_propiedad(ZonaComun.objects.all(), request.user),
        pk=zona_id,
    )
    inicio_raw = request.GET.get('hora_inicio')
    fin_raw = request.GET.get('hora_fin')
    if bool(inicio_raw) != bool(fin_raw):
        return JsonResponse({'error': 'Indica la hora de inicio y fin.'}, status=400)
    inicio = fin = None
    if inicio_raw:
        try:
            inicio = time.fromisoformat(inicio_raw)
            fin = time.fromisoformat(fin_raw)
        except ValueError:
            return JsonResponse({'error': 'La franja horaria no es válida.'}, status=400)
        if fin <= inicio:
            return JsonResponse({'error': 'La hora de fin debe ser posterior a la de inicio.'}, status=400)

    reservas = Reserva.objects.filter(
        zona=zona,
        fecha=fecha,
    ).exclude(estado=Reserva.ESTADO_CANCELADA).order_by('hora_inicio')
    intervalos = [
        {
            'hora_inicio': reserva.hora_inicio.strftime('%H:%M'),
            'hora_fin': reserva.hora_fin.strftime('%H:%M'),
            'estado': 'Ocupado',
        }
        for reserva in reservas
    ]
    ocupado = (
        Reserva.hay_cruce(zona, fecha, inicio, fin)
        if inicio and fin
        else bool(intervalos)
    )
    return JsonResponse({
        'fecha': fecha.isoformat(),
        'estado': 'Ocupado' if ocupado else 'Libre',
        'intervalos': intervalos,
    })


def _reservas_pago_visibles(usuario):
    return filtrar_por_propiedad(
        Reserva.objects.select_related(
            'zona',
            'residencia__persona',
            'residencia__unidad',
            'verificado_por',
        ).filter(
            estado_pago=Reserva.PAGO_POR_VERIFICAR,
        ).exclude(estado=Reserva.ESTADO_CANCELADA),
        usuario,
        'zona__propiedad_horizontal',
    )


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def reservas_por_verificar(request):
    reservas = _reservas_pago_visibles(request.user)
    return render(request, 'reservas/pagos_verificar.html', {
        'reservas': Paginator(reservas, 20).get_page(request.GET.get('page')),
    })


@rol_requerido(*USO_RESERVAS)
def descargar_comprobante_reserva(request, pk):
    reserva = get_object_or_404(_reservas_visibles(request.user), pk=pk)
    if not reserva.comprobante:
        raise Http404('Esta reserva no tiene comprobante.')
    try:
        archivo = reserva.comprobante.open('rb')
    except (FileNotFoundError, ValueError) as exc:
        raise Http404('El comprobante no está disponible.') from exc
    response = FileResponse(
        archivo,
        as_attachment=True,
        filename=f'comprobante-reserva-{reserva.pk}{Path(reserva.comprobante.name).suffix}',
    )
    response['X-Content-Type-Options'] = 'nosniff'
    return response


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
@require_POST
def verificar_reserva_view(request, pk):
    reserva = get_object_or_404(_reservas_pago_visibles(request.user), pk=pk)
    try:
        verificar_pago_reserva(reserva, request.user)
        messages.success(request, 'Comprobante verificado; la reserva quedó confirmada.')
    except ValidationError as exc:
        messages.error(request, '; '.join(exc.messages))
    return redirect('reservas:pagos_verificar')


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
@require_POST
def rechazar_reserva_view(request, pk):
    reserva = get_object_or_404(_reservas_pago_visibles(request.user), pk=pk)
    motivo = (request.POST.get('motivo') or '').strip()
    if not motivo:
        messages.error(request, 'El motivo del rechazo es obligatorio.')
        return redirect('reservas:pagos_verificar')
    try:
        verificar_pago_reserva(reserva, request.user, motivo_rechazo=motivo)
        messages.success(request, 'Comprobante rechazado y horario liberado.')
    except ValidationError as exc:
        messages.error(request, '; '.join(exc.messages))
    return redirect('reservas:pagos_verificar')
