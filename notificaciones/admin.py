from django.contrib import admin

from .models import Notificacion


@admin.register(Notificacion)
class NotificacionAdmin(admin.ModelAdmin):
    list_display = ('tipo', 'usuario', 'propiedad_horizontal', 'leida', 'fecha')
    list_filter = ('tipo', 'leida', 'propiedad_horizontal')
    search_fields = ('usuario__username', 'mensaje')
    readonly_fields = ('usuario', 'propiedad_horizontal', 'tipo', 'mensaje', 'enlace', 'fecha')

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
