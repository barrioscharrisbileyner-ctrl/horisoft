from django.urls import path

from . import views

app_name = 'notificaciones'

urlpatterns = [
    path('', views.lista_notificaciones, name='lista'),
    path('<int:pk>/leer/', views.marcar_leida, name='leer'),
]
