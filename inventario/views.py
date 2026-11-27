from pathlib import Path

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import F, IntegerField, Sum
from django.db.models.functions import Coalesce
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from usuarios.decorators import rol_requerido
from usuarios.models import ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_VIGILANTE, ROL_RESIDENTE
from usuarios.permisos import obtener_rol

from residentes.access import filtrar_por_propiedad
from .forms import (
    CorreccionItemForm,
    DocumentoFirmadoForm,
    IngresoInventarioForm,
    ItemInventarioForm,
    RetornoInventarioForm,
    SalidaInventarioForm,
)
from .models import ItemInventario, MovimientoInventario
from .services import (
    ajustar_cantidad,
    actualizar_estado,
    cantidades_fuera,
    corregir_item,
    crear_item,
    registrar_ingreso,
    registrar_retorno,
    registrar_salida,
)

GESTION = (ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)


def _items_visibles(usuario):
    return filtrar_por_propiedad(ItemInventario.objects.all(), usuario)


def _movimientos_visibles(usuario):
    return filtrar_por_propiedad(
        MovimientoInventario.objects.select_related(
            'item', 'item__propiedad_horizontal', 'registrado_por', 'salida_relacionada',
        ),
        usuario,
        'item__propiedad_horizontal',
    )


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_VIGILANTE, ROL_RESIDENTE)
def lista_inventario(request):
    rol = obtener_rol(request.user)
    items = _items_visibles(request.user)
    pagina = Paginator(items, 20).get_page(request.GET.get('page'))
    fuera = cantidades_fuera([item.pk for item in pagina])
    for item in pagina:
        item.fuera = fuera.get(item.pk, 0)
        item.total = item.cantidad + item.fuera
    return render(request, 'inventario/lista.html', {
        'items': pagina,
        'pagina': pagina,
        'rol': rol,
        'es_admin': rol in GESTION,
        'es_administrador': rol == ROL_ADMINISTRADOR,
    })


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def crear_item_view(request):
    form = ItemInventarioForm(request.POST or None, usuario=request.user)
    if request.method == 'POST' and form.is_valid():
        try:
            item = crear_item(
                nombre=form.cleaned_data['nombre'],
                categoria=form.cleaned_data['categoria'],
                cantidad=form.cleaned_data['cantidad'],
                cantidad_minima=form.cleaned_data['cantidad_minima'],
                propiedad_horizontal=form.cleaned_data['propiedad_horizontal'],
                ubicacion=form.cleaned_data['ubicacion'],
                estado=form.cleaned_data['estado'],
            )
            messages.success(request, f'Ítem "{item.nombre}" creado correctamente.')
            return redirect('inventario:inventario')
        except ValueError as exc:
            form.add_error(None, str(exc))
    return render(request, 'inventario/form.html', {'form': form})


@rol_requerido(ROL_ADMINISTRADOR)
@require_POST
def actualizar_cantidad_view(request, pk):
    """Corrección rápida de cantidad: solo Administrador y siempre con motivo (queda un Ajuste)."""
    item = get_object_or_404(_items_visibles(request.user), pk=pk)
    try:
        ajustar_cantidad(
            item, request.POST.get('cantidad'), request.POST.get('motivo'), usuario=request.user,
        )
        messages.success(request, 'Cantidad corregida y registrada como ajuste.')
    except ValueError as exc:
        messages.error(request, str(exc))
    return redirect('inventario:inventario')


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def actualizar_estado_view(request, pk):
    item = get_object_or_404(_items_visibles(request.user), pk=pk)
    if request.method == 'POST':
        estado = request.POST.get('estado')
        try:
            actualizar_estado(item, estado)
            messages.success(request, 'Estado actualizado.')
        except ValueError as exc:
            messages.error(request, str(exc))
    return redirect('inventario:inventario')


@rol_requerido(ROL_ADMINISTRADOR)
def editar_item_view(request, pk):
    item = get_object_or_404(_items_visibles(request.user), pk=pk)
    form = CorreccionItemForm(request.POST or None, instance=item)
    if request.method == 'POST' and form.is_valid():
        datos = {campo: form.cleaned_data[campo] for campo in form.Meta.fields}
        try:
            corregir_item(
                item, datos, usuario=request.user, motivo=form.cleaned_data['motivo_correccion'],
            )
        except ValueError as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, f'Ítem "{datos["nombre"]}" corregido.')
            return redirect('inventario:inventario')
    return render(request, 'inventario/item_editar.html', {'form': form, 'item': item})


def _renderizar_movimiento_form(request, form, item, titulo, accion, info):
    return render(request, 'inventario/movimiento_form.html', {
        'form': form, 'item': item, 'titulo': titulo, 'accion': accion, 'info': info,
    })


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def registrar_salida_view(request, pk):
    item = get_object_or_404(_items_visibles(request.user), pk=pk)
    form = SalidaInventarioForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            movimiento = registrar_salida(
                item,
                form.cleaned_data['cantidad'],
                form.cleaned_data['ubicacion_destino'],
                form.cleaned_data['motivo'],
                form.cleaned_data['responsable'],
                usuario=request.user,
                observaciones=form.cleaned_data['observaciones'],
            )
        except ValueError as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(
                request,
                f'Salida {movimiento.numero_documento} registrada. Imprime el documento, '
                'hazlo firmar y adjunta el archivo firmado.',
            )
            return redirect('inventario:movimiento', pk=movimiento.pk)
    return _renderizar_movimiento_form(
        request, form, item, f'Registrar salida de «{item.nombre}»', 'Registrar salida',
        f'Disponible en {item.ubicacion or "Sin ubicación"}: {item.cantidad}',
    )


@rol_requerido(ROL_ADMINISTRADOR)
def registrar_ingreso_view(request, pk):
    item = get_object_or_404(_items_visibles(request.user), pk=pk)
    form = IngresoInventarioForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            movimiento = registrar_ingreso(
                item,
                form.cleaned_data['cantidad'],
                form.cleaned_data['motivo'],
                usuario=request.user,
                responsable=form.cleaned_data['responsable'],
                observaciones=form.cleaned_data['observaciones'],
            )
        except ValueError as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, f'Ingreso {movimiento.numero_documento} registrado.')
            return redirect('inventario:movimiento', pk=movimiento.pk)
    return _renderizar_movimiento_form(
        request, form, item, f'Registrar ingreso de «{item.nombre}»', 'Registrar ingreso',
        f'Disponible en {item.ubicacion or "Sin ubicación"}: {item.cantidad}',
    )


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def registrar_retorno_view(request, pk):
    salida = get_object_or_404(
        _movimientos_visibles(request.user), pk=pk, tipo=MovimientoInventario.TIPO_SALIDA,
    )
    pendiente = salida.cantidad_pendiente
    if pendiente <= 0:
        messages.info(request, 'Esta salida ya fue devuelta por completo.')
        return redirect('inventario:movimiento', pk=salida.pk)
    form = RetornoInventarioForm(
        request.POST or None, initial={'cantidad': pendiente, 'responsable': salida.responsable},
    )
    if request.method == 'POST' and form.is_valid():
        try:
            movimiento = registrar_retorno(
                salida,
                form.cleaned_data['cantidad'],
                form.cleaned_data['responsable'],
                usuario=request.user,
                observaciones=form.cleaned_data['observaciones'],
            )
        except ValueError as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(
                request,
                f'Retorno {movimiento.numero_documento} registrado. Imprime el documento de '
                'entrada, hazlo firmar y adjunta el archivo firmado.',
            )
            return redirect('inventario:movimiento', pk=movimiento.pk)
    return _renderizar_movimiento_form(
        request, form, salida.item,
        f'Registrar retorno de la salida {salida.numero_documento}', 'Registrar retorno',
        f'Pendiente de retornar: {pendiente} de {salida.cantidad} · '
        f'regresan a {salida.ubicacion_origen}',
    )


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def movimientos_lista(request):
    movimientos = _movimientos_visibles(request.user).annotate(
        retornado_total=Coalesce(Sum('retornos__cantidad'), 0, output_field=IntegerField()),
    ).order_by('-fecha', '-pk')
    item_id = request.GET.get('item')
    item_filtrado = None
    if item_id and item_id.isdigit():
        item_filtrado = _items_visibles(request.user).filter(pk=item_id).first()
        movimientos = movimientos.filter(item=item_filtrado) if item_filtrado else movimientos.none()
    tipo = request.GET.get('tipo', '')
    if tipo in dict(MovimientoInventario.TIPOS):
        movimientos = movimientos.filter(tipo=tipo)
    else:
        tipo = ''
    solo_pendientes = request.GET.get('pendientes') == '1'
    if solo_pendientes:
        movimientos = movimientos.filter(
            tipo=MovimientoInventario.TIPO_SALIDA, cantidad__gt=F('retornado_total'),
        )
    pagina = Paginator(movimientos, 20).get_page(request.GET.get('page'))
    for movimiento in pagina:
        movimiento.pendiente = (
            movimiento.cantidad - movimiento.retornado_total
            if movimiento.tipo == MovimientoInventario.TIPO_SALIDA else None
        )
    return render(request, 'inventario/movimientos_lista.html', {
        'movimientos': pagina,
        'pagina': pagina,
        'tipos': MovimientoInventario.TIPOS,
        'tipo_filtro': tipo,
        'solo_pendientes': solo_pendientes,
        'item_filtrado': item_filtrado,
    })


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def movimiento_detalle(request, pk):
    movimiento = get_object_or_404(_movimientos_visibles(request.user), pk=pk)
    rol = obtener_rol(request.user)
    return render(request, 'inventario/movimiento_detalle.html', {
        'movimiento': movimiento,
        'retornos': movimiento.retornos.select_related('registrado_por'),
        'form_documento': DocumentoFirmadoForm(),
        'puede_adjuntar': not movimiento.documento_firmado or rol == ROL_ADMINISTRADOR,
    })


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def documento_movimiento(request, pk):
    movimiento = get_object_or_404(_movimientos_visibles(request.user), pk=pk)
    return render(request, 'inventario/documento.html', {
        'movimiento': movimiento,
        'copropiedad': movimiento.item.propiedad_horizontal,
        'firma_entrega': movimiento.firmas[0],
        'firma_recibe': movimiento.firmas[1],
    })


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
@require_POST
def adjuntar_documento_view(request, pk):
    movimiento = get_object_or_404(_movimientos_visibles(request.user), pk=pk)
    if movimiento.documento_firmado and obtener_rol(request.user) != ROL_ADMINISTRADOR:
        messages.error(request, 'Este movimiento ya tiene documento firmado; solo el Administrador puede reemplazarlo.')
        return redirect('inventario:movimiento', pk=movimiento.pk)
    form = DocumentoFirmadoForm(request.POST, request.FILES)
    if form.is_valid():
        if movimiento.documento_firmado:
            movimiento.documento_firmado.delete(save=False)
        movimiento.documento_firmado = form.cleaned_data['documento']
        movimiento.documento_cargado = timezone.now()
        movimiento.save(update_fields=['documento_firmado', 'documento_cargado'])
        messages.success(request, 'Documento firmado adjuntado.')
    else:
        messages.error(request, '; '.join(msg for errores in form.errors.values() for msg in errores))
    return redirect('inventario:movimiento', pk=movimiento.pk)


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def descargar_documento_view(request, pk):
    movimiento = get_object_or_404(_movimientos_visibles(request.user), pk=pk)
    try:
        archivo = movimiento.documento_firmado.open('rb')
    except (FileNotFoundError, ValueError) as exc:
        raise Http404('El documento no está disponible.') from exc
    respuesta = FileResponse(
        archivo,
        as_attachment=True,
        filename=f'{movimiento.numero_documento}-firmado{Path(movimiento.documento_firmado.name).suffix}',
    )
    respuesta['X-Content-Type-Options'] = 'nosniff'
    return respuesta
