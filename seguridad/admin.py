from django.contrib import admin

from residentes.admin_scope import PropiedadScopedAdminMixin
from .models import (
    AutorizacionVisita,
    Camara,
    IntentoValidacionQR,
    PoliticaVisitas,
    Vehiculo,
    Vigilante,
    Visitante,
)


@admin.register(Vigilante)
class VigilanteAdmin(PropiedadScopedAdminMixin, admin.ModelAdmin):
    list_display = ['nombre', 'documento', 'turno', 'estado']
    list_filter = ['turno', 'estado']
    search_fields = ['nombre', 'documento']


@admin.register(Visitante)
class VisitanteAdmin(PropiedadScopedAdminMixin, admin.ModelAdmin):
    property_lookup = 'residencia__unidad__propiedad_horizontal'
    list_display = ['nombre', 'documento', 'residencia', 'origen', 'registrado_por', 'estado', 'hora_ingreso']
    list_filter = ['estado', 'vigilante']
    search_fields = ['nombre', 'documento']


@admin.register(Camara)
class CamaraAdmin(PropiedadScopedAdminMixin, admin.ModelAdmin):
    property_lookup = 'zona__propiedad_horizontal'
    list_display = ['ubicacion', 'zona', 'estado']
    list_filter = ['estado']
    search_fields = ['ubicacion', 'zona__nombre']


@admin.register(Vehiculo)
class VehiculoAdmin(PropiedadScopedAdminMixin, admin.ModelAdmin):
    property_lookup = 'residencia__unidad__propiedad_horizontal'
    list_display = ['placa', 'tipo', 'residencia']
    search_fields = ['placa', 'residencia__persona__nombre', 'residencia__unidad__numero_unidad']


@admin.register(PoliticaVisitas)
class PoliticaVisitasAdmin(PropiedadScopedAdminMixin, admin.ModelAdmin):
    list_display = ['propiedad_horizontal', 'hora_inicio_generacion', 'hora_fin_generacion', 'max_qr_activos_por_unidad']


@admin.register(AutorizacionVisita)
class AutorizacionVisitaAdmin(PropiedadScopedAdminMixin, admin.ModelAdmin):
    property_lookup = 'residencia__unidad__propiedad_horizontal'
    list_display = ['nombre_visitante', 'residencia', 'estado', 'valido_desde', 'valido_hasta']
    list_filter = ['estado']
    search_fields = ['nombre_visitante', 'documento']
    exclude = ['token']


@admin.register(IntentoValidacionQR)
class IntentoValidacionQRAdmin(PropiedadScopedAdminMixin, admin.ModelAdmin):
    list_display = ['fecha', 'propiedad_horizontal', 'tipo', 'usuario', 'resultado']
    list_filter = ['tipo', 'resultado']
    search_fields = ['huella_token']
