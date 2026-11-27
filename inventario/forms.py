from django import forms

from horisoft.file_validation import validate_private_document
from residentes.forms import PropiedadScopedFormMixin

from .models import ItemInventario


class ItemInventarioForm(PropiedadScopedFormMixin, forms.ModelForm):
    cantidad_minima = forms.IntegerField(
        required=False,
        initial=0,
        min_value=0,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
    )

    class Meta:
        model = ItemInventario
        fields = ['nombre', 'categoria', 'cantidad', 'cantidad_minima', 'ubicacion', 'estado', 'propiedad_horizontal']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'categoria': forms.TextInput(attrs={'class': 'form-control'}),
            'cantidad': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'cantidad_minima': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'ubicacion': forms.TextInput(attrs={'class': 'form-control'}),
            'estado': forms.Select(attrs={'class': 'form-select'}),
            'propiedad_horizontal': forms.Select(attrs={'class': 'form-select'}),
        }

    def clean_cantidad_minima(self):
        return self.cleaned_data.get('cantidad_minima') or 0


_CTRL = {'class': 'form-control'}


class SalidaInventarioForm(forms.Form):
    cantidad = forms.IntegerField(
        label='Cantidad a sacar', min_value=1,
        widget=forms.NumberInput(attrs={**_CTRL, 'min': '1'}),
    )
    ubicacion_destino = forms.CharField(
        label='Ubicación de destino (ej. Salón comunal)', max_length=200,
        widget=forms.TextInput(attrs=_CTRL),
    )
    motivo = forms.CharField(
        label='Motivo o evento', max_length=200,
        widget=forms.TextInput(attrs=_CTRL),
    )
    responsable = forms.CharField(
        label='Persona que recibe', max_length=150,
        widget=forms.TextInput(attrs=_CTRL),
    )
    observaciones = forms.CharField(
        label='Observaciones', required=False,
        widget=forms.Textarea(attrs={**_CTRL, 'rows': 3}),
    )


class RetornoInventarioForm(forms.Form):
    cantidad = forms.IntegerField(
        label='Cantidad que regresa', min_value=1,
        widget=forms.NumberInput(attrs={**_CTRL, 'min': '1'}),
    )
    responsable = forms.CharField(
        label='Persona que entrega', max_length=150,
        widget=forms.TextInput(attrs=_CTRL),
    )
    observaciones = forms.CharField(
        label='Observaciones (estado en que regresan, faltantes, etc.)', required=False,
        widget=forms.Textarea(attrs={**_CTRL, 'rows': 3}),
    )


class IngresoInventarioForm(forms.Form):
    cantidad = forms.IntegerField(
        label='Cantidad que ingresa', min_value=1,
        widget=forms.NumberInput(attrs={**_CTRL, 'min': '1'}),
    )
    motivo = forms.CharField(
        label='Motivo (compra, donación, reposición)', max_length=200,
        widget=forms.TextInput(attrs=_CTRL),
    )
    responsable = forms.CharField(
        label='Persona o proveedor que entrega', required=False, max_length=150,
        widget=forms.TextInput(attrs=_CTRL),
    )
    observaciones = forms.CharField(
        label='Observaciones', required=False,
        widget=forms.Textarea(attrs={**_CTRL, 'rows': 3}),
    )


class CorreccionItemForm(forms.ModelForm):
    cantidad_minima = forms.IntegerField(
        required=False, initial=0, min_value=0,
        widget=forms.NumberInput(attrs={**_CTRL, 'min': '0'}),
    )
    motivo_correccion = forms.CharField(
        label='Motivo de la corrección (obligatorio si cambias la cantidad)',
        required=False, max_length=200,
        widget=forms.TextInput(attrs=_CTRL),
    )

    class Meta:
        model = ItemInventario
        fields = ['nombre', 'categoria', 'cantidad', 'cantidad_minima', 'ubicacion', 'estado']
        widgets = {
            'nombre': forms.TextInput(attrs=_CTRL),
            'categoria': forms.TextInput(attrs=_CTRL),
            'cantidad': forms.NumberInput(attrs={**_CTRL, 'min': '0'}),
            'ubicacion': forms.TextInput(attrs=_CTRL),
            'estado': forms.Select(attrs={'class': 'form-select'}),
        }

    def clean_cantidad_minima(self):
        return self.cleaned_data.get('cantidad_minima') or 0


class DocumentoFirmadoForm(forms.Form):
    documento = forms.FileField(
        label='Documento firmado (JPG, PNG o PDF, máx. 5 MB)',
        validators=[validate_private_document],
        widget=forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': '.pdf,.jpg,.jpeg,.png'}),
    )
