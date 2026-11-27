from datetime import timedelta
from io import BytesIO

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
import qrcode

from residentes.access import filtrar_por_propiedad, propiedades_accesibles
from residentes.models import Residencia
from usuarios.decorators import rol_requerido
from usuarios.models import ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_RESIDENTE, ROL_VIGILANTE
from usuarios.permisos import obtener_rol

from .forms import (
    AutorizacionVisitaForm,
    CamaraForm,
    PoliticaVisitasForm,
    VehiculoForm,
    VigilanteForm,
    VisitanteForm,
)
from .models import (
    AutorizacionVisita,
    Camara,
    IntentoValidacionQR,
    PoliticaVisitas,
    Vehiculo,
    Vigilante,
    Visitante,
)
from .services import (
    cancelar_autorizacion_visita,
    crear_autorizacion_visita,
    crear_vigilante,
    guardar_politica_visitas,
    registrar_ingreso,
    registrar_salida,
    registrar_intento_generacion_fuera_horario,
    describir_rechazo,
    validar_autorizacion_visita,
)


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_VIGILANTE, ROL_RESIDENTE)
def lista_vigilantes(request):
    rol = obtener_rol(request.user)
    vigilantes = filtrar_por_propiedad(Vigilante.objects.all(), request.user)
    pagina = Paginator(vigilantes, 20).get_page(request.GET.get('page'))
    return render(request, 'seguridad/lista_vigilantes.html', {
        'vigilantes': pagina,
        'pagina': pagina,
        'rol': rol,
        'es_admin': rol in (ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO),
    })


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def crear_vigilante_view(request):
    form = VigilanteForm(request.POST or None, usuario=request.user)
    if request.method == 'POST' and form.is_valid():
        try:
            vigilante = crear_vigilante(
                nombre=form.cleaned_data['nombre'],
                documento=form.cleaned_data['documento'],
                propiedad_horizontal=form.cleaned_data['propiedad_horizontal'],
                telefono=form.cleaned_data['telefono'],
                turno=form.cleaned_data['turno'],
                estado=form.cleaned_data['estado'],
            )
            messages.success(request, f'Vigilante "{vigilante.nombre}" creado correctamente.')
            return redirect('seguridad:vigilantes')
        except ValueError as exc:
            form.add_error(None, str(exc))
    return render(request, 'seguridad/vigilante_form.html', {'form': form})


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_VIGILANTE, ROL_RESIDENTE)
def lista_visitantes(request):
    rol = obtener_rol(request.user)
    visitantes = filtrar_por_propiedad(
        Visitante.objects.select_related(
            'residencia__persona', 'residencia__unidad', 'vigilante', 'registrado_por',
        ),
        request.user,
        'residencia__unidad__propiedad_horizontal',
    )
    if rol == ROL_RESIDENTE:
        # Privacidad: el residente solo ve las visitas de la(s) unidad(es) donde
        # vive (cédulas y nombres de visitantes de otras unidades no se exponen).
        persona = getattr(getattr(request.user, 'perfil', None), 'persona', None)
        if persona is None:
            visitantes = visitantes.none()
        else:
            mis_unidades = Residencia.objects.filter(
                persona=persona, activo=True,
            ).values('unidad_id')
            visitantes = visitantes.filter(residencia__unidad_id__in=mis_unidades)
    pagina = Paginator(visitantes, 20).get_page(request.GET.get('page'))
    return render(
        request,
        'seguridad/lista_visitantes.html',
        {
            'visitantes': pagina,
            'pagina': pagina,
            'rol': rol,
            'es_admin': rol in (ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO),
            'es_vigilante': rol == ROL_VIGILANTE,
            'es_residente': rol == ROL_RESIDENTE,
        },
    )


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_VIGILANTE)
def registrar_ingreso_view(request):
    form = VisitanteForm(request.POST or None, usuario=request.user)
    if request.method == 'POST' and form.is_valid():
        try:
            visita = registrar_ingreso(
                nombre=form.cleaned_data['nombre'],
                documento=form.cleaned_data['documento'],
                residencia=form.cleaned_data['residencia'],
                vigilante=form.cleaned_data['vigilante'],
                motivo=form.cleaned_data['motivo'],
                placa_vehiculo=form.cleaned_data['placa_vehiculo'],
                registrado_por=request.user,
            )
            messages.success(request, f'Ingreso registrado para {visita.nombre}.')
            return redirect('seguridad:visitantes')
        except ValueError as exc:
            form.add_error(None, str(exc))
    return render(request, 'seguridad/ingreso_form.html', {'form': form})


@rol_requerido(ROL_RESIDENTE)
def mis_visitas(request):
    perfil = getattr(request.user, 'perfil', None)
    persona = perfil.persona if perfil else None
    queryset = AutorizacionVisita.objects.none()
    iniciales = {}
    if persona:
        queryset = AutorizacionVisita.objects.filter(
            residencia__persona=persona,
            residencia__unidad__propiedad_horizontal__in=propiedades_accesibles(request.user),
        ).select_related('residencia__unidad')
        desde = timezone.localtime().replace(second=0, microsecond=0)
        iniciales = {
            'valido_desde': desde,
            'valido_hasta': desde + timedelta(hours=2),
        }

    form = AutorizacionVisitaForm(
        request.POST or None,
        usuario=request.user,
        initial=iniciales if request.method == 'GET' else None,
    )
    if request.method == 'POST' and form.is_valid():
        try:
            autorizacion = crear_autorizacion_visita(
                residencia=form.cleaned_data['residencia'],
                usuario=request.user,
                nombre_visitante=form.cleaned_data['nombre_visitante'],
                documento=form.cleaned_data['documento'],
                placa=form.cleaned_data['placa'],
                valido_desde=form.cleaned_data['valido_desde'],
                valido_hasta=form.cleaned_data['valido_hasta'],
            )
            messages.success(request, f'Código QR creado para {autorizacion.nombre_visitante}.')
            return redirect('seguridad:mis_visitas')
        except ValidationError as exc:
            if exc.code == 'qr_fuera_horario':
                registrar_intento_generacion_fuera_horario(
                    form.cleaned_data['residencia'],
                    request.user,
                )
            form.add_error(None, '; '.join(exc.messages))
    return render(request, 'seguridad/mis_visitas.html', {
        'form': form,
        'autorizaciones': queryset,
        'tiene_residencia': bool(form.fields['residencia'].queryset.exists()),
    })


@rol_requerido(ROL_RESIDENTE)
@require_POST
def cancelar_visita_qr(request, pk):
    persona = getattr(getattr(request.user, 'perfil', None), 'persona', None)
    autorizacion = get_object_or_404(
        AutorizacionVisita.objects.filter(
            residencia__persona=persona,
            residencia__unidad__propiedad_horizontal__in=propiedades_accesibles(request.user),
        ),
        pk=pk,
    )
    try:
        cancelar_autorizacion_visita(autorizacion)
        messages.success(request, 'El código QR fue cancelado.')
    except ValidationError as exc:
        messages.error(request, '; '.join(exc.messages))
    return redirect('seguridad:mis_visitas')


@rol_requerido(ROL_RESIDENTE)
def imagen_visita_qr(request, pk):
    persona = getattr(getattr(request.user, 'perfil', None), 'persona', None)
    autorizacion = get_object_or_404(
        AutorizacionVisita.objects.filter(
            residencia__persona=persona,
            residencia__unidad__propiedad_horizontal__in=propiedades_accesibles(request.user),
        ),
        pk=pk,
    )
    imagen = qrcode.make(autorizacion.token)
    salida = BytesIO()
    imagen.save(salida, format='PNG')
    respuesta = HttpResponse(salida.getvalue(), content_type='image/png')
    modo = 'attachment' if request.GET.get('descargar') == '1' else 'inline'
    respuesta['Content-Disposition'] = f'{modo}; filename="codigo-visita-{autorizacion.pk}.png"'
    respuesta['Cache-Control'] = 'no-store'
    respuesta['X-Content-Type-Options'] = 'nosniff'
    return respuesta


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_VIGILANTE)
def validar_visita_qr(request):
    propiedades = propiedades_accesibles(request.user)
    propiedad_id = request.POST.get('propiedad') if request.method == 'POST' else request.GET.get('propiedad')
    propiedad = propiedades.filter(pk=propiedad_id).first() if propiedad_id else propiedades.first()
    if request.method == 'POST':
        if propiedad is None:
            messages.error(request, 'Selecciona una copropiedad a la que tengas acceso.')
        else:
            try:
                visita, resultado = validar_autorizacion_visita(
                    token=request.POST.get('token', ''),
                    propiedad=propiedad,
                    usuario=request.user,
                )
            except ValidationError as exc:
                messages.error(request, '; '.join(exc.messages))
            else:
                if visita:
                    messages.success(
                        request,
                        f'Ingreso autorizado: {visita.nombre} · documento {visita.documento} · '
                        f'Unidad {visita.residencia.unidad.numero_unidad}.',
                    )
                else:
                    messages.error(
                        request,
                        describir_rechazo(token=request.POST.get('token', ''), resultado=resultado),
                    )
        destino = 'seguridad:validar_qr'
        if propiedad is not None:
            return redirect(f'{request.path}?propiedad={propiedad.pk}')
        return redirect(destino)

    return render(request, 'seguridad/validar_qr.html', {
        'propiedades': propiedades,
        'propiedad_seleccionada': propiedad,
    })


@rol_requerido(ROL_ADMINISTRADOR)
def politicas_visitas(request):
    propiedades = propiedades_accesibles(request.user)
    propiedad_id = (
        request.POST.get('propiedad_horizontal')
        if request.method == 'POST'
        else request.GET.get('propiedad')
    )
    propiedad = propiedades.filter(pk=propiedad_id).first() if propiedad_id else propiedades.first()
    politica = (
        PoliticaVisitas.objects.filter(propiedad_horizontal=propiedad).first()
        if propiedad else None
    )
    instancia = politica or (PoliticaVisitas(propiedad_horizontal=propiedad) if propiedad else None)
    form = PoliticaVisitasForm(
        request.POST or None,
        instance=instancia,
        usuario=request.user,
    )
    if request.method == 'POST' and form.is_valid():
        try:
            politica = guardar_politica_visitas(
                form.cleaned_data['propiedad_horizontal'],
                request.user,
                form.cleaned_data,
            )
            messages.success(request, 'La política de visitas fue actualizada.')
            return redirect(f'{request.path}?propiedad={politica.propiedad_horizontal_id}')
        except ValidationError as exc:
            form.add_error(None, '; '.join(exc.messages))
    return render(request, 'seguridad/politicas_visitas.html', {
        'form': form,
        'propiedades': propiedades,
    })


@rol_requerido(ROL_ADMINISTRADOR)
def intentos_qr(request):
    intentos = filtrar_por_propiedad(
        IntentoValidacionQR.objects.select_related(
            'propiedad_horizontal', 'autorizacion', 'usuario',
        ),
        request.user,
    )
    return render(request, 'seguridad/intentos_qr.html', {
        'intentos': Paginator(intentos, 30).get_page(request.GET.get('page')),
    })


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_VIGILANTE)
def registrar_salida_view(request, pk):
    visita = get_object_or_404(
        filtrar_por_propiedad(
            Visitante.objects.all(), request.user,
            'residencia__unidad__propiedad_horizontal',
        ),
        pk=pk,
    )
    if request.method == 'POST':
        try:
            registrar_salida(visita)
            messages.success(request, 'Salida registrada correctamente.')
        except ValueError as exc:
            messages.error(request, str(exc))
    return redirect('seguridad:visitantes')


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


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_VIGILANTE, ROL_RESIDENTE)
def lista_camaras(request):
    camaras = filtrar_por_propiedad(Camara.objects.select_related('zona'), request.user, 'zona__propiedad_horizontal')
    pagina = Paginator(camaras, 20).get_page(request.GET.get('page'))
    return render(request, 'seguridad/camaras_lista.html', {
        'camaras': pagina,
        'pagina': pagina,
        'puede_gestionar': obtener_rol(request.user) in (ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO),
    })


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def camara_crear(request):
    return _formulario_modelo(
        request, CamaraForm, 'residentes/crud_form.html', 'seguridad:camaras', 'Registrar cámara',
    )


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def camara_editar(request, pk):
    camara = get_object_or_404(
        filtrar_por_propiedad(Camara.objects.all(), request.user, 'zona__propiedad_horizontal'),
        pk=pk,
    )
    return _formulario_modelo(
        request, CamaraForm, 'residentes/crud_form.html', 'seguridad:camaras', 'Editar cámara', camara,
    )


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def camara_eliminar(request, pk):
    camara = get_object_or_404(
        filtrar_por_propiedad(Camara.objects.all(), request.user, 'zona__propiedad_horizontal'),
        pk=pk,
    )
    return _confirmar_eliminacion(request, camara, 'Cámara', 'seguridad:camaras')


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_VIGILANTE, ROL_RESIDENTE)
def lista_vehiculos(request):
    vehiculos = filtrar_por_propiedad(
        Vehiculo.objects.select_related('residencia__persona', 'residencia__unidad'),
        request.user,
        'residencia__unidad__propiedad_horizontal',
    )
    rol = obtener_rol(request.user)
    if rol == ROL_RESIDENTE:
        persona = getattr(getattr(request.user, 'perfil', None), 'persona', None)
        vehiculos = vehiculos.filter(residencia__persona=persona) if persona else vehiculos.none()
    pagina = Paginator(vehiculos, 20).get_page(request.GET.get('page'))
    return render(request, 'seguridad/vehiculos_lista.html', {
        'vehiculos': pagina,
        'pagina': pagina,
        'puede_gestionar': rol in (ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO),
        'es_residente': rol == ROL_RESIDENTE,
    })


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_RESIDENTE)
def vehiculo_crear(request):
    return _formulario_modelo(
        request, VehiculoForm, 'residentes/crud_form.html', 'seguridad:vehiculos', 'Registrar vehículo',
    )


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def vehiculo_editar(request, pk):
    vehiculo = get_object_or_404(
        filtrar_por_propiedad(
            Vehiculo.objects.all(), request.user,
            'residencia__unidad__propiedad_horizontal',
        ),
        pk=pk,
    )
    return _formulario_modelo(
        request, VehiculoForm, 'residentes/crud_form.html', 'seguridad:vehiculos', 'Editar vehículo', vehiculo,
    )


@rol_requerido(ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO)
def vehiculo_eliminar(request, pk):
    vehiculo = get_object_or_404(
        filtrar_por_propiedad(
            Vehiculo.objects.all(), request.user,
            'residencia__unidad__propiedad_horizontal',
        ),
        pk=pk,
    )
    return _confirmar_eliminacion(request, vehiculo, 'Vehículo', 'seguridad:vehiculos')
