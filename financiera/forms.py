from decimal import Decimal

from django import forms

from residentes.access import propiedades_accesibles
from residentes.models import PropiedadHorizontal, Residencia
from usuarios.models import ROL_RESIDENTE
from usuarios.permisos import obtener_rol

from .models import ConvenioPago, CuentaCobro, Multa, Pago


class CuentaCobroForm(forms.ModelForm):
    class Meta:
        model = CuentaCobro
        fields = ['residencia', 'concepto', 'valor', 'fecha_vencimiento']
        widgets = {
            'residencia': forms.Select(attrs={'class': 'form-select'}),
            'concepto': forms.TextInput(attrs={'class': 'form-control'}),
            'valor': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01'}),
            'fecha_vencimiento': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        residencias = Residencia.objects.filter(activo=True).select_related('persona', 'unidad')
        if usuario is not None:
            residencias = residencias.filter(unidad__propiedad_horizontal__in=propiedades_accesibles(usuario))
        if usuario is not None and obtener_rol(usuario) == ROL_RESIDENTE:
            persona = getattr(getattr(usuario, 'perfil', None), 'persona', None)
            residencias = residencias.filter(persona=persona) if persona else residencias.none()
        self.fields['residencia'].queryset = residencias


class CuentaCobroMasivaForm(forms.Form):
    propiedad_horizontal = forms.ModelChoiceField(
        label='Copropiedad',
        queryset=PropiedadHorizontal.objects.none(),
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    concepto = forms.CharField(
        label='Concepto',
        max_length=200,
        initial='Cuota de administración',
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    valor = forms.DecimalField(
        label='Valor por unidad',
        min_value=Decimal('0.01'),
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01'}),
    )
    fecha_vencimiento = forms.DateField(
        label='Fecha de vencimiento',
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
    )
    confirmar = forms.BooleanField(
        label='Confirmo que se generará esta cuenta de cobro para todas las unidades con residente activo',
    )

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        propiedades = propiedades_accesibles(usuario)
        self.fields['propiedad_horizontal'].queryset = propiedades
        if propiedades.count() == 1:
            self.fields['propiedad_horizontal'].initial = propiedades.first().pk
            self.fields['propiedad_horizontal'].empty_label = None


class PagoForm(forms.ModelForm):
    class Meta:
        model = Pago
        fields = ['cuenta', 'valor_pagado', 'metodo_pago']
        widgets = {
            'cuenta': forms.Select(attrs={'class': 'form-select'}),
            'valor_pagado': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01'}),
            'metodo_pago': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        cuentas = CuentaCobro.objects.filter(activo=True).select_related('residencia__persona', 'residencia__unidad')
        if usuario is not None:
            cuentas = cuentas.filter(residencia__unidad__propiedad_horizontal__in=propiedades_accesibles(usuario))
        if usuario is not None and obtener_rol(usuario) == ROL_RESIDENTE:
            persona = getattr(getattr(usuario, 'perfil', None), 'persona', None)
            cuentas = cuentas.filter(residencia__persona=persona) if persona else cuentas.none()
        self.fields['cuenta'].queryset = cuentas


class MarcarCuentaPagadaForm(forms.Form):
    metodo_pago = forms.ChoiceField(
        label='Método de pago',
        choices=Pago.METODOS,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    nota = forms.CharField(
        label='Nota administrativa obligatoria',
        min_length=3,
        max_length=100,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
    )


class ReportePagoForm(forms.Form):
    valor_reportado = forms.DecimalField(
        label='Valor reportado',
        min_value=0.01,
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01',
            'min': '0.01',
        }),
    )
    fecha_pago = forms.DateField(
        label='Fecha del pago',
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
    )
    metodo_pago = forms.ChoiceField(
        label='Método de pago',
        choices=[
            (Pago.METODO_TRANSFERENCIA, 'Transferencia'),
            (Pago.METODO_CONSIGNACION, 'Consignación'),
            (Pago.METODO_APP_BANCARIA, 'App bancaria'),
            (Pago.METODO_EFECTIVO, 'Efectivo'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    referencia = forms.CharField(
        label='Referencia',
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    comprobante = forms.FileField(
        label='Comprobante (JPG, PNG o PDF; máximo 5 MB)',
        widget=forms.ClearableFileInput(attrs={'class': 'form-control'}),
    )


class MultaForm(forms.ModelForm):
    class Meta:
        model = Multa
        fields = ['residencia', 'concepto', 'valor', 'fecha', 'estado']
        widgets = {
            'residencia': forms.Select(attrs={'class': 'form-select'}),
            'concepto': forms.TextInput(attrs={'class': 'form-control'}),
            'valor': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01'}),
            'fecha': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'estado': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        residencias = Residencia.objects.filter(activo=True).select_related('persona', 'unidad')
        if usuario is not None:
            residencias = residencias.filter(unidad__propiedad_horizontal__in=propiedades_accesibles(usuario))
            if obtener_rol(usuario) == ROL_RESIDENTE:
                persona = getattr(getattr(usuario, 'perfil', None), 'persona', None)
                residencias = residencias.filter(persona=persona) if persona else residencias.none()
        self.fields['residencia'].queryset = residencias


class ConvenioPagoForm(forms.ModelForm):
    class Meta:
        model = ConvenioPago
        fields = ['cuenta', 'cuotas', 'valor_cuota', 'estado']
        widgets = {
            'cuenta': forms.Select(attrs={'class': 'form-select'}),
            'cuotas': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'valor_cuota': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01'}),
            'estado': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        cuentas = CuentaCobro.objects.filter(activo=True).select_related(
            'residencia__persona', 'residencia__unidad',
        )
        if usuario is not None:
            cuentas = cuentas.filter(residencia__unidad__propiedad_horizontal__in=propiedades_accesibles(usuario))
            if obtener_rol(usuario) == ROL_RESIDENTE:
                persona = getattr(getattr(usuario, 'perfil', None), 'persona', None)
                cuentas = cuentas.filter(residencia__persona=persona) if persona else cuentas.none()
        self.fields['cuenta'].queryset = cuentas


class CorreccionCuentaForm(forms.Form):
    concepto = forms.CharField(
        label='Concepto', max_length=200,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    valor = forms.DecimalField(
        label='Valor', min_value=Decimal('0.01'), max_digits=12, decimal_places=2,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01'}),
    )
    fecha_vencimiento = forms.DateField(
        label='Fecha de vencimiento',
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
    )
    observacion = forms.CharField(
        label='Observación obligatoria (qué se corrige y por qué)',
        min_length=10, max_length=500,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
    )


class AnulacionCuentaForm(forms.Form):
    observacion = forms.CharField(
        label='Observación obligatoria (por qué se anula, p. ej. cuenta duplicada)',
        min_length=10, max_length=500,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
    )
