from django.urls import path

from . import views

app_name = 'financiera'

urlpatterns = [
    path('cuentas/', views.lista_cuentas, name='cuentas'),
    path('mis-cuentas/', views.mis_cuentas, name='mis_cuentas'),
    path('cuentas/<int:cuenta_pk>/reportar-pago/', views.reportar_pago_view, name='reportar_pago'),
    path('cuentas/nueva/', views.crear_cuenta_view, name='cuenta_crear'),
    path('cuentas/masiva/', views.crear_cuentas_masivas_view, name='cuentas_masivas'),
    path('cuentas/<int:pk>/corregir/', views.corregir_cuenta_view, name='cuenta_corregir'),
    path('cuentas/<int:pk>/anular/', views.anular_cuenta_view, name='cuenta_anular'),
    path('cuentas/<int:pk>/historial/', views.historial_cuenta_view, name='cuenta_historial'),
    path('cuentas/<int:pk>/vencer/', views.marcar_vencida_view, name='cuenta_vencer'),
    path('cuentas/<int:pk>/marcar-pagada/', views.marcar_pagada_view, name='cuenta_pagada'),
    path('cuentas/<int:pk>/reabrir/', views.reabrir_cuenta_view, name='cuenta_reabrir'),
    path('pagos/por-verificar/', views.pagos_por_verificar, name='pagos_verificar'),
    path('pagos/<int:pk>/comprobante/', views.descargar_comprobante_pago, name='comprobante_pago'),
    path('pagos/<int:pk>/aprobar/', views.aprobar_reporte_pago_view, name='reporte_aprobar'),
    path('pagos/<int:pk>/rechazar/', views.rechazar_reporte_pago_view, name='reporte_rechazar'),
    path('pagos/', views.lista_pagos, name='pagos'),
    path('pagos/nuevo/', views.registrar_pago_view, name='pago_crear'),
    path('multas/', views.lista_multas, name='multas'),
    path('multas/nueva/', views.multa_crear, name='multa_crear'),
    path('multas/<int:pk>/editar/', views.multa_editar, name='multa_editar'),
    path('multas/<int:pk>/eliminar/', views.multa_eliminar, name='multa_eliminar'),
    path('convenios/', views.lista_convenios, name='convenios'),
    path('convenios/nuevo/', views.convenio_crear, name='convenio_crear'),
    path('convenios/<int:pk>/editar/', views.convenio_editar, name='convenio_editar'),
    path('convenios/<int:pk>/eliminar/', views.convenio_eliminar, name='convenio_eliminar'),
]
