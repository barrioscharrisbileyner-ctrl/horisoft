from django.conf import settings
from django.db import models

from residentes.models import PropiedadHorizontal


class Notificacion(models.Model):
    TIPO_PAGO_APROBADO = 'Pago aprobado'
    TIPO_PAGO_RECHAZADO = 'Pago rechazado'
    TIPO_RESERVA_VERIFICADA = 'Reserva verificada'
    TIPO_RESERVA_RECHAZADA = 'Reserva rechazada'
    TIPO_EMERGENCIA = 'Emergencia'
    TIPO_CUENTA_CORREGIDA = 'Cuenta de cobro corregida'
    TIPO_CUENTA_ANULADA = 'Cuenta de cobro anulada'
    TIPOS = [
        (TIPO_PAGO_APROBADO, 'Pago aprobado'),
        (TIPO_PAGO_RECHAZADO, 'Pago rechazado'),
        (TIPO_RESERVA_VERIFICADA, 'Reserva verificada'),
        (TIPO_RESERVA_RECHAZADA, 'Reserva rechazada'),
        (TIPO_EMERGENCIA, 'Emergencia'),
        (TIPO_CUENTA_CORREGIDA, 'Cuenta de cobro corregida'),
        (TIPO_CUENTA_ANULADA, 'Cuenta de cobro anulada'),
    ]

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notificaciones',
        verbose_name='Usuario',
    )
    propiedad_horizontal = models.ForeignKey(
        PropiedadHorizontal,
        on_delete=models.CASCADE,
        related_name='notificaciones',
        verbose_name='Propiedad horizontal',
    )
    tipo = models.CharField('Tipo', max_length=30, choices=TIPOS)
    mensaje = models.TextField('Mensaje')
    enlace = models.CharField('Enlace interno', max_length=500, blank=True)
    leida = models.BooleanField('Leída', default=False)
    fecha = models.DateTimeField('Fecha', auto_now_add=True)

    class Meta:
        ordering = ['-fecha', '-pk']
        indexes = [
            models.Index(fields=['usuario', 'leida', '-fecha'], name='notif_user_read_date_idx'),
        ]
        verbose_name = 'Notificación'
        verbose_name_plural = 'Notificaciones'

    def __str__(self):
        return f'{self.tipo} para {self.usuario}'
