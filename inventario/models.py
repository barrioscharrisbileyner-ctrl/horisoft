from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models

from horisoft.file_validation import private_inventory_document_path, validate_private_document
from residentes.models import PropiedadHorizontal


class ItemInventario(models.Model):
    ESTADO_BUENO = 'Bueno'
    ESTADO_REGULAR = 'Regular'
    ESTADO_MALO = 'Malo'
    ESTADO_FUERA_DE_SERVICIO = 'Fuera de servicio'
    ESTADOS = [
        (ESTADO_BUENO, 'Bueno'),
        (ESTADO_REGULAR, 'Regular'),
        (ESTADO_MALO, 'Malo'),
        (ESTADO_FUERA_DE_SERVICIO, 'Fuera de servicio'),
    ]

    id_item = models.AutoField(primary_key=True)
    nombre = models.CharField('Nombre', max_length=150)
    categoria = models.CharField('Categoría', max_length=100)
    cantidad = models.PositiveIntegerField('Cantidad', default=0)
    cantidad_minima = models.PositiveIntegerField('Cantidad mínima', default=0)
    ubicacion = models.CharField('Ubicación', max_length=200, blank=True)
    estado = models.CharField('Estado', max_length=30, choices=ESTADOS, default=ESTADO_BUENO)
    fecha_creacion = models.DateTimeField('Fecha de registro', auto_now_add=True)
    propiedad_horizontal = models.ForeignKey(
        PropiedadHorizontal,
        on_delete=models.PROTECT,
        related_name='items_inventario',
        verbose_name='Propiedad horizontal',
    )

    class Meta:
        ordering = ['nombre']
        verbose_name = 'Ítem de inventario'
        verbose_name_plural = 'Inventario'

    def __str__(self):
        return f'{self.nombre} ({self.cantidad})'

    def clean(self):
        super().clean()
        if not self.nombre or not self.nombre.strip():
            raise ValidationError({'nombre': 'El nombre es obligatorio.'})
        if not self.categoria or not self.categoria.strip():
            raise ValidationError({'categoria': 'La categoría es obligatoria.'})
        if self.cantidad < 0:
            raise ValidationError({'cantidad': 'La cantidad no puede ser negativa.'})
        if self.cantidad_minima < 0:
            raise ValidationError({'cantidad_minima': 'La cantidad mínima no puede ser negativa.'})
        if self.estado not in dict(self.ESTADOS):
            raise ValidationError({'estado': 'El estado no es válido.'})
        if self.propiedad_horizontal_id is None:
            raise ValidationError({'propiedad_horizontal': 'La copropiedad es obligatoria.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class MovimientoInventario(models.Model):
    """Registro inmutable de cada salida, retorno, ingreso o ajuste de un ítem.

    `cantidad` de un ítem es lo disponible en su ubicación base. Una salida la
    descuenta y un retorno la repone; lo que está fuera es la suma de las salidas
    menos la suma de sus retornos.
    """

    TIPO_SALIDA = 'Salida'
    TIPO_RETORNO = 'Retorno'
    TIPO_INGRESO = 'Ingreso'
    TIPO_AJUSTE = 'Ajuste'
    TIPOS = [
        (TIPO_SALIDA, 'Salida'),
        (TIPO_RETORNO, 'Retorno'),
        (TIPO_INGRESO, 'Ingreso'),
        (TIPO_AJUSTE, 'Ajuste'),
    ]
    PREFIJOS = {
        TIPO_SALIDA: 'SAL',
        TIPO_RETORNO: 'ENT',
        TIPO_INGRESO: 'ING',
        TIPO_AJUSTE: 'AJU',
    }
    TITULOS = {
        TIPO_SALIDA: 'Documento de salida de inventario',
        TIPO_RETORNO: 'Documento de entrada de inventario (retorno)',
        TIPO_INGRESO: 'Documento de ingreso de inventario',
        TIPO_AJUSTE: 'Acta de ajuste de inventario',
    }
    FIRMAS = {
        TIPO_SALIDA: ('Entrega (Administración)', 'Recibe'),
        TIPO_RETORNO: ('Entrega', 'Recibe (Administración)'),
        TIPO_INGRESO: ('Entrega (proveedor o transportador)', 'Recibe (Administración)'),
        TIPO_AJUSTE: ('Elabora', 'Aprueba'),
    }

    id_movimiento = models.AutoField(primary_key=True)
    item = models.ForeignKey(
        ItemInventario,
        on_delete=models.PROTECT,
        related_name='movimientos',
        verbose_name='Ítem',
    )
    tipo = models.CharField('Tipo', max_length=10, choices=TIPOS)
    cantidad = models.PositiveIntegerField('Cantidad')
    cantidad_antes = models.PositiveIntegerField('Disponible antes')
    cantidad_despues = models.PositiveIntegerField('Disponible después')
    ubicacion_origen = models.CharField('Ubicación de origen', max_length=200, blank=True)
    ubicacion_destino = models.CharField('Ubicación de destino', max_length=200, blank=True)
    motivo = models.CharField('Motivo o evento', max_length=200)
    responsable = models.CharField('Persona que recibe o entrega', max_length=150, blank=True)
    observaciones = models.TextField('Observaciones', blank=True)
    salida_relacionada = models.ForeignKey(
        'self',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='retornos',
        verbose_name='Salida relacionada',
    )
    registrado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='movimientos_inventario',
        verbose_name='Registrado por',
    )
    fecha = models.DateTimeField('Fecha', auto_now_add=True)
    documento_firmado = models.FileField(
        'Documento firmado',
        upload_to=private_inventory_document_path,
        blank=True,
        validators=[
            FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png', 'pdf']),
            validate_private_document,
        ],
    )
    documento_cargado = models.DateTimeField('Documento cargado el', null=True, blank=True)

    class Meta:
        ordering = ['-fecha', '-id_movimiento']
        verbose_name = 'Movimiento de inventario'
        verbose_name_plural = 'Movimientos de inventario'

    def __str__(self):
        return f'{self.numero_documento} · {self.item.nombre} ({self.cantidad})'

    @property
    def numero_documento(self):
        return f'{self.PREFIJOS[self.tipo]}-{self.pk:06d}'

    @property
    def titulo_documento(self):
        return self.TITULOS[self.tipo]

    @property
    def firmas(self):
        return self.FIRMAS[self.tipo]

    @property
    def cantidad_retornada(self):
        if self.tipo != self.TIPO_SALIDA:
            return 0
        return self.retornos.aggregate(total=models.Sum('cantidad'))['total'] or 0

    @property
    def cantidad_pendiente(self):
        if self.tipo != self.TIPO_SALIDA:
            return 0
        return self.cantidad - self.cantidad_retornada
