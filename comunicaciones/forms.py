from django import forms

from residentes.forms import PropiedadScopedFormMixin

from .models import Comunicado


class ComunicadoForm(PropiedadScopedFormMixin, forms.ModelForm):
    class Meta:
        model = Comunicado
        fields = [
            'titulo', 'contenido', 'tipo', 'fecha_evento', 'vigencia_hasta',
            'dirigido_a', 'propiedad_horizontal',
        ]
        widgets = {
            'titulo': forms.TextInput(attrs={'class': 'form-control'}),
            'contenido': forms.Textarea(attrs={'class': 'form-control', 'rows': 5}),
            'tipo': forms.Select(attrs={'class': 'form-select'}),
            'fecha_evento': forms.DateTimeInput(
                attrs={'class': 'form-control', 'type': 'datetime-local'},
                format='%Y-%m-%dT%H:%M',
            ),
            'vigencia_hasta': forms.DateInput(
                attrs={'class': 'form-control', 'type': 'date'},
            ),
            'dirigido_a': forms.Select(attrs={'class': 'form-select'}),
            'propiedad_horizontal': forms.Select(attrs={'class': 'form-select'}),
        }
        localized_fields = []

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['fecha_evento'].input_formats = ['%Y-%m-%dT%H:%M']
