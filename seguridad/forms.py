from django import forms

from reservas.models import ZonaComun
from residentes.access import propiedades_accesibles
from residentes.models import Residencia
from residentes.forms import PropiedadScopedFormMixin
from usuarios.models import ROL_RESIDENTE, ROL_VIGILANTE
from usuarios.permisos import obtener_rol

from .models import (
    AutorizacionVisita,
    Camara,
    PoliticaVisitas,
    Vehiculo,
    Vigilante,
    Visitante,
)


class VigilanteForm(PropiedadScopedFormMixin, forms.ModelForm):
    class Meta:
        model = Vigilante
        fields = ['nombre', 'documento', 'telefono', 'turno', 'estado', 'propiedad_horizontal']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'documento': forms.TextInput(attrs={'class': 'form-control'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control'}),
            'turno': forms.Select(attrs={'class': 'form-select'}),
            'estado': forms.Select(attrs={'class': 'form-select'}),
            'propiedad_horizontal': forms.Select(attrs={'class': 'form-select'}),
        }


class VisitanteForm(forms.ModelForm):
    class Meta:
        model = Visitante
        fields = ['nombre', 'documento', 'residencia', 'vigilante', 'motivo', 'placa_vehiculo']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'documento': forms.TextInput(attrs={'class': 'form-control'}),
            'residencia': forms.Select(attrs={'class': 'form-select'}),
            'vigilante': forms.Select(attrs={'class': 'form-select'}),
            'motivo': forms.TextInput(attrs={'class': 'form-control'}),
            'placa_vehiculo': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        propiedades = propiedades_accesibles(usuario) if usuario is not None else None
        residencias = Residencia.objects.filter(activo=True).select_related('persona', 'unidad')
        vigilantes = Vigilante.objects.filter(estado=Vigilante.ESTADO_ACTIVO)
        if propiedades is not None:
            residencias = residencias.filter(unidad__propiedad_horizontal__in=propiedades)
            vigilantes = vigilantes.filter(propiedad_horizontal__in=propiedades)
        self.fields['residencia'].queryset = residencias
        self.fields['vigilante'].queryset = vigilantes
        if usuario is not None:
            rol = obtener_rol(usuario)
            self.fields['vigilante'].required = rol == ROL_VIGILANTE

    def clean(self):
        cleaned = super().clean()
        residencia = cleaned.get('residencia')
        vigilante = cleaned.get('vigilante')
        if (
            residencia
            and vigilante
            and residencia.unidad.propiedad_horizontal_id != vigilante.propiedad_horizontal_id
        ):
            raise forms.ValidationError('El vigilante y la residencia deben pertenecer a la misma copropiedad.')
        return cleaned


class AutorizacionVisitaForm(forms.ModelForm):
    class Meta:
        model = AutorizacionVisita
        fields = ['residencia', 'nombre_visitante', 'documento', 'placa', 'valido_desde', 'valido_hasta']
        widgets = {
            'residencia': forms.Select(attrs={'class': 'form-select'}),
            'nombre_visitante': forms.TextInput(attrs={'class': 'form-control'}),
            'documento': forms.TextInput(attrs={'class': 'form-control'}),
            'placa': forms.TextInput(attrs={'class': 'form-control'}),
            'valido_desde': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M',
                attrs={'class': 'form-control', 'type': 'datetime-local'},
            ),
            'valido_hasta': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M',
                attrs={'class': 'form-control', 'type': 'datetime-local'},
            ),
        }

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        residencias = Residencia.objects.filter(activo=True).select_related('persona', 'unidad')
        if usuario is not None:
            residencias = residencias.filter(unidad__propiedad_horizontal__in=propiedades_accesibles(usuario))
            perfil = getattr(usuario, 'perfil', None)
            persona = perfil.persona if perfil else None
            residencias = residencias.filter(persona=persona) if persona else residencias.none()
        self.fields['residencia'].queryset = residencias
        self.fields['residencia'].label_from_instance = (
            lambda r: f'Unidad {r.unidad.numero_unidad} · {r.rol}')
        self.fields['valido_desde'].input_formats = ['%Y-%m-%dT%H:%M']
        self.fields['valido_desde'].help_text = (
            'Déjalo en la hora actual para que el código sirva de inmediato; '
            'si pones una hora futura, el vigilante lo rechazará hasta que llegue esa hora.'
        )
        self.fields['valido_hasta'].input_formats = ['%Y-%m-%dT%H:%M']


class PoliticaVisitasForm(forms.ModelForm):
    class Meta:
        model = PoliticaVisitas
        fields = [
            'propiedad_horizontal',
            'hora_inicio_generacion',
            'hora_fin_generacion',
            'max_qr_activos_por_unidad',
            'antelacion_maxima_horas',
            'duracion_maxima_horas',
        ]
        widgets = {
            'propiedad_horizontal': forms.Select(attrs={'class': 'form-select'}),
            'hora_inicio_generacion': forms.TimeInput(format='%H:%M', attrs={'class': 'form-control', 'type': 'time'}),
            'hora_fin_generacion': forms.TimeInput(format='%H:%M', attrs={'class': 'form-control', 'type': 'time'}),
            'max_qr_activos_por_unidad': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'antelacion_maxima_horas': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'duracion_maxima_horas': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
        }

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        if usuario is not None:
            self.fields['propiedad_horizontal'].queryset = propiedades_accesibles(usuario)


class CamaraForm(forms.ModelForm):
    class Meta:
        model = Camara
        fields = ['ubicacion', 'estado', 'zona']
        widgets = {
            'ubicacion': forms.TextInput(attrs={'class': 'form-control'}),
            'estado': forms.Select(attrs={'class': 'form-select'}),
            'zona': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        zonas = ZonaComun.objects.all()
        if usuario is not None:
            zonas = zonas.filter(propiedad_horizontal__in=propiedades_accesibles(usuario))
        self.fields['zona'].queryset = zonas


class VehiculoForm(forms.ModelForm):
    class Meta:
        model = Vehiculo
        fields = ['placa', 'tipo', 'residencia']
        widgets = {
            'placa': forms.TextInput(attrs={'class': 'form-control', 'maxlength': 6}),
            'tipo': forms.Select(attrs={'class': 'form-select'}),
            'residencia': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        residencias = Residencia.objects.filter(activo=True).select_related('persona', 'unidad')
        if usuario is not None:
            residencias = residencias.filter(unidad__propiedad_horizontal__in=propiedades_accesibles(usuario))
            if obtener_rol(usuario) == ROL_RESIDENTE:
                perfil = getattr(usuario, 'perfil', None)
                persona = perfil.persona if perfil else None
                residencias = residencias.filter(persona=persona) if persona else residencias.none()
        self.fields['residencia'].queryset = residencias
