from django.urls import path

from . import views

app_name = 'inventario'

urlpatterns = [
    path('', views.lista_inventario, name='inventario'),
    path('nuevo/', views.crear_item_view, name='crear'),
    path('<int:pk>/cantidad/', views.actualizar_cantidad_view, name='cantidad'),
    path('<int:pk>/estado/', views.actualizar_estado_view, name='estado'),
    path('<int:pk>/editar/', views.editar_item_view, name='editar'),
    path('<int:pk>/salida/', views.registrar_salida_view, name='salida'),
    path('<int:pk>/ingreso/', views.registrar_ingreso_view, name='ingreso'),
    path('movimientos/', views.movimientos_lista, name='movimientos'),
    path('movimientos/<int:pk>/', views.movimiento_detalle, name='movimiento'),
    path('movimientos/<int:pk>/retorno/', views.registrar_retorno_view, name='retorno'),
    path('movimientos/<int:pk>/documento/', views.documento_movimiento, name='documento'),
    path('movimientos/<int:pk>/adjuntar/', views.adjuntar_documento_view, name='adjuntar'),
    path('movimientos/<int:pk>/archivo/', views.descargar_documento_view, name='archivo'),
]
