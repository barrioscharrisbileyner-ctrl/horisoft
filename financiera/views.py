from pathlib import Path

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Sum
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from usuarios.decorators import rol_requerido
from usuarios.models import ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_RESIDENTE
from usuarios.permisos import obtener_rol

from residentes.access import filtrar_por_propiedad
from .forms import (
    ConvenioPagoForm,
    CuentaCobroForm,
    AnulacionCuentaForm,
    CorreccionCuentaForm,
    CuentaCobroMasivaForm,
    MarcarCuentaPagadaForm,
    MultaForm,
    PagoForm,
    ReportePagoForm,
)
from .models import ConvenioPago, CuentaCobro, Multa, Pago, ReportePago
from .services import (
    anular_cuenta,
    aprobar_reporte_pago,
    corregir_cuenta,
    crear_cuenta,
    crear_cuentas_masivas,
    marcar_cuenta_pagada,
    marcar_vencida,
    rechazar_reporte_pago,
    registrar_pago,
    reportar_pago,
    reabrir_como_pendiente,
)


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_RESIDENTE)
def lista_cuentas(request):
    cuentas = filtrar_por_propiedad(
        CuentaCobro.objects.select_related('residencia__persona', 'residencia__unidad'),
        request.user,
        'residencia__unidad__propiedad_horizontal',
    )
    if obtener_rol(request.user) == ROL_RESIDENTE:
        persona = getattr(getattr(request.user, 'perfil', None), 'persona', None)
        cuentas = cuentas.filter(residencia__persona=persona, activo=True) if persona else cuentas.none()
    pagina = Paginator(cuentas, 20).get_page(request.GET.get('page'))
    return render(request, 'financiera/cuentas_lista.html', {
        'cuentas': pagina,
        'pagina': pagina,
        'es_admin': obtener_rol(request.user) in (ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO),
        'es_administrador': obtener_rol(request.user) == ROL_ADMINISTRADOR,
    })


def _agregar_saldo_reportable(cuentas):
    for cuenta in cuentas:
        reportado = cuenta.reportes_pago.filter(
            estado=ReportePago.ESTADO_POR_VERIFICAR,
        ).aggregate(total=Sum('valor_reportado'))['total'] or 0
        cuenta.saldo_disponible_para_reportar = cuenta.saldo_pendiente - reportado
    return cuentas


@rol_requerido(ROL_RESIDENTE)
def mis_cuentas(request):
    persona = getattr(getattr(request.user, 'perfil', None), 'persona', None)
    cuentas = CuentaCobro.objects.filter(
        residencia__persona=persona,
        residencia__activo=True,
        activo=True,
        estado__in=[CuentaCobro.ESTADO_PENDIENTE, CuentaCobro.ESTADO_VENCIDA],
    ).select_related('residencia__unidad').order_by('fecha_vencimiento')
    cuentas = _agregar_saldo_reportable(list(cuentas))
    reportes = ReportePago.objects.filter(
        cuenta__residencia__persona=persona,
    ).select_related('cuenta').order_by('-creado')
    return render(request, 'financiera/mis_cuentas.html', {
        'cuentas': cuentas,
        'reportes': reportes,
        'reporte_form': ReportePagoForm(),
    })


@rol_requerido(ROL_RESIDENTE)
@require_POST
def reportar_pago_view(request, cuenta_pk):
    persona = getattr(getattr(request.user, 'perfil', None), 'persona', None)
    cuenta = get_object_or_404(
        CuentaCobro.objects.filter(
            residencia__persona=persona,
            residencia__activo=True,
            activo=True,
            estado__in=[CuentaCobro.ESTADO_PENDIENTE, CuentaCobro.ESTADO_VENCIDA],
        ),
        pk=cuenta_pk,
    )
    form = ReportePagoForm(request.POST, request.FILES)
    if form.is_valid():
        try:
            reportar_pago(cuenta, form.cleaned_data)
            messages.success(request, 'El reporte de pago fue enviado para verificación.')
            return redirect('financiera:mis_cuentas')
        except ValidationError as exc:
            form.add_error(None, exc.messages)
    return render(request, 'financiera/mis_cuentas.html', {
        'cuentas': _agregar_saldo_reportable([cuenta]),
        'reportes': ReportePago.objects.filter(cuenta__residencia__persona=persona),
        'reporte_form': form,
    })


def _reportes_pago_visibles(usuario):
    reportes = filtrar_por_propiedad(
        ReportePago.objects.select_related(
            'cuenta__residencia__persona',
            'cuenta__residencia__unidad',
            'revisado_por',
        ),
        usuario,
        'cuenta__residencia__unidad__propiedad_horizontal',
    )
    if obtener_rol(usuario) == ROL_RESIDENTE:
        persona = getattr(getattr(usuario, 'perfil', None), 'persona', None)
        reportes = reportes.filter(cuenta__residencia__persona=persona) if persona else reportes.none()
    return reportes


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def pagos_por_verificar(request):
    reportes = _reportes_pago_visibles(request.user)
    estado = request.GET.get('estado', ReportePago.ESTADO_POR_VERIFICAR)
    if estado in dict(ReportePago.ESTADOS):
        reportes = reportes.filter(estado=estado)
    else:
        estado = ''
    pagina = Paginator(reportes, 20).get_page(request.GET.get('page'))
    return render(request, 'financiera/pagos_verificar.html', {
        'reportes': pagina,
        'pagina': pagina,
        'estados': ReportePago.ESTADOS,
        'estado_filtro': estado,
    })


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_RESIDENTE)
def descargar_comprobante_pago(request, pk):
    reporte = get_object_or_404(_reportes_pago_visibles(request.user), pk=pk)
    try:
        archivo = reporte.comprobante.open('rb')
    except (FileNotFoundError, ValueError) as exc:
        raise Http404('El comprobante no está disponible.') from exc
    response = FileResponse(
        archivo,
        as_attachment=True,
        filename=f'comprobante-pago-{reporte.pk}{Path(reporte.comprobante.name).suffix}',
    )
    response['X-Content-Type-Options'] = 'nosniff'
    return response


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def crear_cuentas_masivas_view(request):
    form = CuentaCobroMasivaForm(request.POST or None, usuario=request.user)
    if request.method == 'POST' and form.is_valid():
        datos = form.cleaned_data
        try:
            resultado = crear_cuentas_masivas(
                propiedad=datos['propiedad_horizontal'],
                concepto=datos['concepto'],
                valor=datos['valor'],
                fecha_vencimiento=datos['fecha_vencimiento'],
            )
        except ValidationError as exc:
            form.add_error(None, exc.messages)
        else:
            messages.success(
                request,
                f'Se generaron {resultado["creadas"]} cuentas de cobro '
                f'para \"{datos["concepto"]}\".',
            )
            if resultado['omitidas_duplicadas']:
                messages.warning(
                    request,
                    f'{resultado["omitidas_duplicadas"]} unidades ya tenían esa misma cuenta '
                    'y se omitieron para no cobrar dos veces.',
                )
            if resultado['sin_residente']:
                messages.warning(
                    request,
                    f'{resultado["sin_residente"]} unidades no tienen residente activo '
                    'y no se facturaron.',
                )
            return redirect('financiera:cuentas')
    return render(request, 'financiera/cuentas_masivas_form.html', {'form': form})


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
@require_POST
def aprobar_reporte_pago_view(request, pk):
    reporte = get_object_or_404(_reportes_pago_visibles(request.user), pk=pk)
    try:
        aprobar_reporte_pago(reporte, request.user)
        messages.success(request, 'Pago aprobado y aplicado a la cuenta.')
    except ValidationError as exc:
        messages.error(request, '; '.join(exc.messages))
    return redirect('financiera:pagos_verificar')


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
@require_POST
def rechazar_reporte_pago_view(request, pk):
    reporte = get_object_or_404(_reportes_pago_visibles(request.user), pk=pk)
    try:
        rechazar_reporte_pago(reporte, request.user, request.POST.get('motivo'))
        messages.success(request, 'Reporte rechazado.')
    except ValidationError as exc:
        messages.error(request, '; '.join(exc.messages))
    return redirect('financiera:pagos_verificar')


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def marcar_pagada_view(request, pk):
    cuenta = get_object_or_404(
        filtrar_por_propiedad(
            CuentaCobro.objects.all(), request.user,
            'residencia__unidad__propiedad_horizontal',
        ),
        pk=pk,
    )
    form = MarcarCuentaPagadaForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            marcar_cuenta_pagada(
                cuenta,
                form.cleaned_data['metodo_pago'],
                form.cleaned_data['nota'],
                usuario=request.user,
            )
            messages.success(request, 'Se registró el pago del saldo pendiente.')
            return redirect('financiera:cuentas')
        except ValidationError as exc:
            form.add_error(None, '; '.join(exc.messages))
    return render(request, 'financiera/marcar_pagada_form.html', {
        'form': form,
        'cuenta': cuenta,
    })


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
@require_POST
def reabrir_cuenta_view(request, pk):
    cuenta = get_object_or_404(
        filtrar_por_propiedad(
            CuentaCobro.objects.all(), request.user,
            'residencia__unidad__propiedad_horizontal',
        ),
        pk=pk,
    )
    try:
        reabrir_como_pendiente(cuenta)
        messages.success(request, 'La cuenta volvió al estado Pendiente.')
    except ValidationError as exc:
        messages.error(request, '; '.join(exc.messages))
    return redirect('financiera:cuentas')


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def crear_cuenta_view(request):
    form = CuentaCobroForm(request.POST or None, usuario=request.user)
    if request.method == 'POST' and form.is_valid():
        cuenta = crear_cuenta(form.cleaned_data, residencia=form.cleaned_data['residencia'])
        messages.success(request, f'Cuenta {cuenta.concepto} creada correctamente.')
        return redirect('financiera:cuentas')
    return render(request, 'financiera/cuenta_form.html', {'form': form, 'titulo': 'Nueva cuenta de cobro'})


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
@require_POST
def marcar_vencida_view(request, pk):
    cuenta = get_object_or_404(
        filtrar_por_propiedad(
            CuentaCobro.objects.all(), request.user,
            'residencia__unidad__propiedad_horizontal',
        ),
        pk=pk,
    )
    try:
        marcar_vencida(cuenta)
        messages.success(request, 'Cuenta marcada como vencida.')
    except ValidationError as exc:
        messages.error(request, '; '.join(exc.messages))
    return redirect('financiera:cuentas')


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_RESIDENTE)
def lista_pagos(request):
    pagos = filtrar_por_propiedad(
        Pago.objects.select_related('cuenta__residencia__persona', 'cuenta__residencia__unidad'),
        request.user,
        'cuenta__residencia__unidad__propiedad_horizontal',
    )
    if obtener_rol(request.user) == ROL_RESIDENTE:
        persona = getattr(getattr(request.user, 'perfil', None), 'persona', None)
        pagos = pagos.filter(cuenta__residencia__persona=persona) if persona else pagos.none()
    pagina = Paginator(pagos, 20).get_page(request.GET.get('page'))
    return render(request, 'financiera/pagos_lista.html', {'pagos': pagina, 'pagina': pagina})


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def registrar_pago_view(request):
    form = PagoForm(request.POST or None, usuario=request.user)
    if request.method == 'POST' and form.is_valid():
        cuenta = form.cleaned_data['cuenta']
        try:
            pago = registrar_pago(
                cuenta,
                form.cleaned_data['valor_pagado'],
                form.cleaned_data['metodo_pago'],
                usuario=request.user,
            )
            messages.success(request, f'Pago registrado por {pago.valor_pagado}.')
            return redirect('financiera:pagos')
        except ValidationError as exc:
            form.add_error(None, str(exc))
    return render(request, 'financiera/pago_form.html', {'form': form, 'titulo': 'Registrar pago'})


def _formulario_modelo(request, form_class, template, lista_url, titulo, instance=None):
    form = form_class(request.POST or None, instance=instance, usuario=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'{titulo} guardado correctamente.')
        return redirect(lista_url)
    return render(request, template, {
        'form': form,
        'titulo': titulo,
        'cancel_url': lista_url,
    })


def _confirmar_eliminacion(request, objeto, etiqueta, lista_url):
    if request.method == 'POST':
        objeto.delete()
        messages.success(request, f'{etiqueta} eliminado correctamente.')
        return redirect(lista_url)
    return render(request, 'residentes/confirmar_eliminacion.html', {
        'objeto': objeto,
        'titulo': f'Eliminar {etiqueta.lower()}',
        'cancel_url': lista_url,
    })


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_RESIDENTE)
def lista_multas(request):
    multas = filtrar_por_propiedad(
        Multa.objects.select_related('residencia__persona', 'residencia__unidad'),
        request.user,
        'residencia__unidad__propiedad_horizontal',
    )
    if obtener_rol(request.user) == ROL_RESIDENTE:
        persona = getattr(getattr(request.user, 'perfil', None), 'persona', None)
        multas = multas.filter(residencia__persona=persona) if persona else multas.none()
    pagina = Paginator(multas, 20).get_page(request.GET.get('page'))
    return render(request, 'financiera/multas_lista.html', {
        'multas': pagina,
        'pagina': pagina,
        'puede_gestionar': obtener_rol(request.user) in (ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO),
    })


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def multa_crear(request):
    return _formulario_modelo(request, MultaForm, 'residentes/crud_form.html', 'financiera:multas',
                              'Registrar multa')


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def multa_editar(request, pk):
    multa = get_object_or_404(
        filtrar_por_propiedad(
            Multa.objects.all(), request.user,
            'residencia__unidad__propiedad_horizontal',
        ),
        pk=pk,
    )
    return _formulario_modelo(request, MultaForm, 'residentes/crud_form.html', 'financiera:multas',
                              'Editar multa', multa)


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def multa_eliminar(request, pk):
    multa = get_object_or_404(
        filtrar_por_propiedad(
            Multa.objects.all(), request.user,
            'residencia__unidad__propiedad_horizontal',
        ),
        pk=pk,
    )
    return _confirmar_eliminacion(request, multa, 'Multa', 'financiera:multas')


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_RESIDENTE)
def lista_convenios(request):
    convenios = filtrar_por_propiedad(
        ConvenioPago.objects.select_related('cuenta__residencia__persona', 'cuenta__residencia__unidad'),
        request.user,
        'cuenta__residencia__unidad__propiedad_horizontal',
    )
    if obtener_rol(request.user) == ROL_RESIDENTE:
        persona = getattr(getattr(request.user, 'perfil', None), 'persona', None)
        convenios = convenios.filter(cuenta__residencia__persona=persona) if persona else convenios.none()
    pagina = Paginator(convenios, 20).get_page(request.GET.get('page'))
    return render(request, 'financiera/convenios_lista.html', {
        'convenios': pagina,
        'pagina': pagina,
        'puede_gestionar': obtener_rol(request.user) in (ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO),
    })


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def convenio_crear(request):
    return _formulario_modelo(request, ConvenioPagoForm, 'residentes/crud_form.html',
                              'financiera:convenios', 'Crear convenio de pago')


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def convenio_editar(request, pk):
    convenio = get_object_or_404(
        filtrar_por_propiedad(
            ConvenioPago.objects.all(), request.user,
            'cuenta__residencia__unidad__propiedad_horizontal',
        ),
        pk=pk,
    )
    return _formulario_modelo(request, ConvenioPagoForm, 'residentes/crud_form.html',
                              'financiera:convenios', 'Editar convenio de pago', convenio)


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def convenio_eliminar(request, pk):
    convenio = get_object_or_404(
        filtrar_por_propiedad(
            ConvenioPago.objects.all(), request.user,
            'cuenta__residencia__unidad__propiedad_horizontal',
        ),
        pk=pk,
    )
    return _confirmar_eliminacion(request, convenio, 'Convenio de pago', 'financiera:convenios')


def _cuenta_visible_o_404(request, pk):
    return get_object_or_404(
        filtrar_por_propiedad(
            CuentaCobro.objects.select_related('residencia__persona', 'residencia__unidad'),
            request.user,
            'residencia__unidad__propiedad_horizontal',
        ),
        pk=pk,
    )


@rol_requerido(ROL_ADMINISTRADOR)
def corregir_cuenta_view(request, pk):
    cuenta = _cuenta_visible_o_404(request, pk)
    if not cuenta.activo:
        messages.error(request, 'La cuenta está anulada y no se puede editar.')
        return redirect('financiera:cuenta_historial', pk=cuenta.pk)
    inicial = {
        'concepto': cuenta.concepto,
        'valor': cuenta.valor,
        'fecha_vencimiento': cuenta.fecha_vencimiento,
    }
    form = CorreccionCuentaForm(request.POST or None, initial=inicial)
    if request.method == 'POST' and form.is_valid():
        try:
            corregir_cuenta(
                cuenta,
                concepto=form.cleaned_data['concepto'],
                valor=form.cleaned_data['valor'],
                fecha_vencimiento=form.cleaned_data['fecha_vencimiento'],
                observacion=form.cleaned_data['observacion'],
                usuario=request.user,
            )
        except ValidationError as exc:
            form.add_error(None, '; '.join(exc.messages))
        else:
            messages.success(request, 'Cuenta corregida. Se registró el cambio y se avisó al residente.')
            return redirect('financiera:cuentas')
    return render(request, 'financiera/cuenta_corregir_form.html', {
        'form': form, 'cuenta': cuenta, 'modo': 'corregir',
        'correcciones': cuenta.correcciones.select_related('realizado_por'),
    })


@rol_requerido(ROL_ADMINISTRADOR)
def anular_cuenta_view(request, pk):
    cuenta = _cuenta_visible_o_404(request, pk)
    if not cuenta.activo:
        messages.error(request, 'La cuenta ya está anulada.')
        return redirect('financiera:cuenta_historial', pk=cuenta.pk)
    form = AnulacionCuentaForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            anular_cuenta(cuenta, observacion=form.cleaned_data['observacion'], usuario=request.user)
        except ValidationError as exc:
            form.add_error(None, '; '.join(exc.messages))
        else:
            messages.success(request, 'Cuenta anulada. Se registró la observación y se avisó al residente.')
            return redirect('financiera:cuentas')
    return render(request, 'financiera/cuenta_corregir_form.html', {
        'form': form, 'cuenta': cuenta, 'modo': 'anular',
        'correcciones': cuenta.correcciones.select_related('realizado_por'),
    })


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def historial_cuenta_view(request, pk):
    cuenta = _cuenta_visible_o_404(request, pk)
    return render(request, 'financiera/cuenta_historial.html', {
        'cuenta': cuenta,
        'correcciones': cuenta.correcciones.select_related('realizado_por'),
    })
