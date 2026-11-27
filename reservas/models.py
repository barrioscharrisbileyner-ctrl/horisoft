"""
Modelos del módulo "Zonas Comunes y Reservas" (RQ03) de Horisoft.

Respetan las entidades ZONA_COMUN y RESERVA del MER (GA4-220501095-AA1-EV01).
La reserva se asocia a una Residencia del módulo Residentes (quién reserva y
desde qué unidad), no a un número suelto como en el prototipo Express.
"""
from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.db import models

from horisoft.file_validation import private_receipt_path, validate_private_receipt
from residentes.models import Residencia


class ZonaComun(models.Model):
    """Espacio compartido que se puede reservar: salón social, piscina, cancha..."""

    ESTADO_DISPONIBLE = 'Disponible'
    ESTADO_MANTENIMIENTO = 'Mantenimiento'
    ESTADO_INACTIVA = 'Inactiva'
    ESTADO_CHOICES = [
        (ESTADO_DISPONIBLE, 'Disponible'),
        (ESTADO_MANTENIMIENTO, 'En mantenimiento'),
        (ESTADO_INACTIVA, 'Inactiva'),
    ]

    id_zona = models.AutoField(primary_key=True)
    nombre = models.CharField('Nombre', max_length=100)
    descripcion = models.CharField('Descripción', max_length=255, blank=True)
    capacidad = models.PositiveIntegerField('Capacidad (personas)', validators=[MinValueValidator(1)])
    costo_reserva = models.PositiveIntegerField('Costo de la reserva (COP)', default=0)
    estado = models.CharField('Estado', max_length=20, choices=ESTADO_CHOICES, default=ESTADO_DISPONIBLE)
    propiedad_horizontal = models.ForeignKey(
        'residentes.PropiedadHorizontal',
        on_delete=models.PROTECT,
        related_name='zonas_comunes',
        verbose_name='Propiedad horizontal',
    )

    class Meta:
        verbose_name = 'Zona común'
        verbose_name_plural = 'Zonas comunes'
        ordering = ['nombre']
        constraints = [
            models.UniqueConstraint(
                fields=['propiedad_horizontal', 'nombre'],
                name='zona_nombre_por_propiedad_unico',
            ),
        ]

    def __str__(self):
        return self.nombre

    def clean(self):
        super().clean()
        if self.propiedad_horizontal_id is None:
            raise ValidationError({'propiedad_horizontal': 'La copropiedad es obligatoria.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Reserva(models.Model):
    """Uso de una zona común por una residencia, en una fecha y franja horaria."""

    ESTADO_PENDIENTE = 'Pendiente'
    ESTADO_CONFIRMADA = 'Confirmada'
    ESTADO_CANCELADA = 'Cancelada'
    ESTADO_CHOICES = [
        (ESTADO_PENDIENTE, 'Pendiente'),
        (ESTADO_CONFIRMADA, 'Confirmada'),
        (ESTADO_CANCELADA, 'Cancelada'),
    ]

    PAGO_NO_APLICA = 'No aplica'
    PAGO_POR_VERIFICAR = 'Por verificar'
    PAGO_VERIFICADO = 'Verificado'
    PAGO_RECHAZADO = 'Rechazado'
    ESTADOS_PAGO = [
        (PAGO_NO_APLICA, 'No aplica'),
        (PAGO_POR_VERIFICAR, 'Por verificar'),
        (PAGO_VERIFICADO, 'Verificado'),
        (PAGO_RECHAZADO, 'Rechazado'),
    ]

    id_reserva = models.AutoField(primary_key=True)
    # PROTECT: no se borra una zona ni una residencia que tengan reservas
    # (se conserva el historial; la zona se puede marcar "Inactiva").
    zona = models.ForeignKey(
        ZonaComun, on_delete=models.PROTECT,
        db_column='id_zona', related_name='reservas', verbose_name='Zona común',
    )
    residencia = models.ForeignKey(
        Residencia, on_delete=models.PROTECT,
        db_column='id_residencia', related_name='reservas', verbose_name='Residencia',
    )
    fecha = models.DateField('Fecha')
    hora_inicio = models.TimeField('Hora de inicio')
    hora_fin = models.TimeField('Hora de fin')
    observaciones = models.CharField('Observaciones', max_length=255, blank=True)
    estado = models.CharField('Estado', max_length=20, choices=ESTADO_CHOICES, default=ESTADO_PENDIENTE)
    comprobante = models.FileField(
        'Comprobante de pago',
        upload_to=private_receipt_path,
        blank=True,
        validators=[
            FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png', 'pdf']),
            validate_private_receipt,
        ],
    )
    valor_a_pagar = models.PositiveIntegerField('Valor a pagar (COP)', default=0)
    estado_pago = models.CharField(
        'Estado del pago', max_length=20, choices=ESTADOS_PAGO, default=PAGO_NO_APLICA,
    )
    motivo_rechazo = models.TextField('Motivo de rechazo', blank=True)
    verificado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reservas_pago_verificadas',
        verbose_name='Verificado por',
    )
    fecha_verificacion = models.DateTimeField('Fecha de verificación', null=True, blank=True)
    creada = models.DateTimeField('Creada el', auto_now_add=True)

    class Meta:
        verbose_name = 'Reserva'
        verbose_name_plural = 'Reservas'
        ordering = ['-fecha', '-hora_inicio']
        indexes = [models.Index(fields=['zona', 'fecha'], name='reserva_zona_fecha_idx')]

    def __str__(self):
        return f'{self.zona.nombre} · {self.fecha} {self.hora_inicio:%H:%M}-{self.hora_fin:%H:%M}'

    @property
    def esta_cancelada(self):
        return self.estado == self.ESTADO_CANCELADA

    @classmethod
    def hay_cruce(cls, zona, fecha, hora_inicio, hora_fin, excluir_pk=None):
        """
        ¿Existe otra reserva activa (no cancelada) de la misma zona y fecha cuyo
        horario se solape con [hora_inicio, hora_fin)? Dos reservas contiguas
        (una termina cuando la otra empieza) NO se consideran cruce.
        """
        cruces = cls.objects.filter(
            zona=zona, fecha=fecha,
            hora_inicio__lt=hora_fin, hora_fin__gt=hora_inicio,
        ).exclude(estado=cls.ESTADO_CANCELADA)
        if excluir_pk:
            cruces = cruces.exclude(pk=excluir_pk)
        return cruces.exists()

    def clean(self):
        super().clean()
        if self.valor_a_pagar and self.valor_a_pagar > 0 and not self.comprobante:
            raise ValidationError({'comprobante': 'Las reservas pagadas requieren comprobante.'})
        if self.estado_pago == self.PAGO_RECHAZADO and not self.motivo_rechazo.strip():
            raise ValidationError({'motivo_rechazo': 'El motivo del rechazo es obligatorio.'})
        if self.estado_pago != self.PAGO_RECHAZADO and self.motivo_rechazo:
            raise ValidationError({'motivo_rechazo': 'Solo los pagos rechazados tienen motivo de rechazo.'})
        if (
            self.zona_id
            and self.residencia_id
            and self.zona.propiedad_horizontal_id != self.residencia.unidad.propiedad_horizontal_id
        ):
            raise ValidationError('La zona y la residencia deben pertenecer a la misma copropiedad.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
