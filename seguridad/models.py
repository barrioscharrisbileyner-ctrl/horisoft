import secrets
import re
from datetime import time

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from residentes.models import PropiedadHorizontal, Residencia


class Vigilante(models.Model):
    TURNO_DIURNO = 'Diurno'
    TURNO_NOCTURNO = 'Nocturno'
    TURNO_MIXTO = 'Mixto'
    TURNOS = [
        (TURNO_DIURNO, 'Diurno'),
        (TURNO_NOCTURNO, 'Nocturno'),
        (TURNO_MIXTO, 'Mixto'),
    ]

    ESTADO_ACTIVO = 'Activo'
    ESTADO_INACTIVO = 'Inactivo'
    ESTADOS = [
        (ESTADO_ACTIVO, 'Activo'),
        (ESTADO_INACTIVO, 'Inactivo'),
    ]

    id_vigilante = models.AutoField(primary_key=True)
    nombre = models.CharField('Nombre', max_length=150)
    documento = models.CharField('Documento', max_length=30)
    telefono = models.CharField('Teléfono', max_length=20, blank=True)
    turno = models.CharField('Turno', max_length=20, choices=TURNOS, default=TURNO_DIURNO)
    estado = models.CharField('Estado', max_length=20, choices=ESTADOS, default=ESTADO_ACTIVO)
    fecha_creacion = models.DateTimeField('Fecha de registro', auto_now_add=True)
    propiedad_horizontal = models.ForeignKey(
        PropiedadHorizontal,
        on_delete=models.PROTECT,
        related_name='vigilantes',
        verbose_name='Propiedad horizontal',
    )

    class Meta:
        ordering = ['nombre']
        verbose_name = 'Vigilante'
        verbose_name_plural = 'Vigilantes'
        constraints = [
            models.UniqueConstraint(
                fields=['propiedad_horizontal', 'documento'],
                name='vigilante_documento_por_propiedad_unico',
            ),
        ]

    def __str__(self):
        return f'{self.nombre} ({self.documento})'

    def clean(self):
        super().clean()
        if not self.nombre or not self.nombre.strip():
            raise ValidationError({'nombre': 'El nombre es obligatorio.'})
        if self.turno not in dict(self.TURNOS):
            raise ValidationError({'turno': 'El turno no es válido.'})
        if self.estado not in dict(self.ESTADOS):
            raise ValidationError({'estado': 'El estado no es válido.'})
        if self.propiedad_horizontal_id is None:
            raise ValidationError({'propiedad_horizontal': 'La copropiedad es obligatoria.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Visitante(models.Model):
    ESTADO_EN_INSTALACION = 'En instalación'
    ESTADO_FINALIZADA = 'Finalizada'
    ESTADOS = [
        (ESTADO_EN_INSTALACION, 'En instalación'),
        (ESTADO_FINALIZADA, 'Finalizada'),
    ]

    id_visita = models.AutoField(primary_key=True)
    ORIGEN_MANUAL = 'Manual'
    ORIGEN_QR = 'QR'
    ORIGENES = [
        (ORIGEN_MANUAL, 'Manual'),
        (ORIGEN_QR, 'Código QR'),
    ]
    nombre = models.CharField('Nombre', max_length=150)
    documento = models.CharField('Documento', max_length=30)
    residencia = models.ForeignKey(Residencia, on_delete=models.PROTECT, related_name='visitas', verbose_name='Residencia')
    vigilante = models.ForeignKey(
        Vigilante, on_delete=models.PROTECT, related_name='visitas_autorizadas',
        null=True, blank=True, verbose_name='Vigilante',
    )
    registrado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='visitas_registradas',
        verbose_name='Validado por',
    )
    origen = models.CharField('Origen del registro', max_length=10, choices=ORIGENES, default=ORIGEN_MANUAL)
    motivo = models.CharField('Motivo', max_length=200, blank=True)
    placa_vehiculo = models.CharField('Placa del vehículo', max_length=20, blank=True)
    fecha = models.DateField('Fecha', auto_now_add=True)
    hora_ingreso = models.DateTimeField('Hora de ingreso', auto_now_add=True)
    hora_salida = models.DateTimeField('Hora de salida', null=True, blank=True)
    estado = models.CharField('Estado', max_length=20, choices=ESTADOS, default=ESTADO_EN_INSTALACION)

    class Meta:
        ordering = ['-hora_ingreso']
        verbose_name = 'Visitante'
        verbose_name_plural = 'Visitantes'

    def __str__(self):
        return f'{self.nombre} ({self.documento})'

    def clean(self):
        super().clean()
        if not self.nombre or not self.nombre.strip():
            raise ValidationError({'nombre': 'El nombre es obligatorio.'})
        if not self.documento or not self.documento.strip():
            raise ValidationError({'documento': 'El documento es obligatorio.'})
        if self.estado not in dict(self.ESTADOS):
            raise ValidationError({'estado': 'El estado de la visita no es válido.'})
        if self.origen not in dict(self.ORIGENES):
            raise ValidationError({'origen': 'El origen de la visita no es válido.'})
        if (
            self.residencia_id
            and self.vigilante_id
            and self.residencia.unidad.propiedad_horizontal_id != self.vigilante.propiedad_horizontal_id
        ):
            raise ValidationError('El vigilante y la residencia deben pertenecer a la misma copropiedad.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


def generar_token_visita():
    return secrets.token_urlsafe(32)


class PoliticaVisitas(models.Model):
    propiedad_horizontal = models.OneToOneField(
        PropiedadHorizontal,
        on_delete=models.CASCADE,
        related_name='politica_visitas',
        verbose_name='Propiedad horizontal',
    )
    hora_inicio_generacion = models.TimeField('Desde qué hora se pueden generar QR', default=time(6, 0))
    hora_fin_generacion = models.TimeField('Hasta qué hora se pueden generar QR', default=time(20, 0))
    max_qr_activos_por_unidad = models.PositiveSmallIntegerField('Máximo de QR activos por unidad', default=3)
    antelacion_maxima_horas = models.PositiveSmallIntegerField('Antelación máxima (horas)', default=168)
    duracion_maxima_horas = models.PositiveSmallIntegerField('Duración máxima (horas)', default=24)

    class Meta:
        verbose_name = 'Política de visitas'
        verbose_name_plural = 'Políticas de visitas'

    def clean(self):
        super().clean()
        if self.hora_inicio_generacion >= self.hora_fin_generacion:
            raise ValidationError({
                'hora_fin_generacion': 'La hora final debe ser posterior a la hora inicial.',
            })
        if self.max_qr_activos_por_unidad < 1:
            raise ValidationError({
                'max_qr_activos_por_unidad': 'Debe permitir al menos un QR activo por unidad.',
            })
        if self.antelacion_maxima_horas < 1 or self.duracion_maxima_horas < 1:
            raise ValidationError('La antelación y la duración deben ser mayores que cero.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class AutorizacionVisita(models.Model):
    ESTADO_ACTIVA = 'Activa'
    ESTADO_USADA = 'Usada'
    ESTADO_VENCIDA = 'Vencida'
    ESTADO_CANCELADA = 'Cancelada'
    ESTADOS = [
        (ESTADO_ACTIVA, 'Activa'),
        (ESTADO_USADA, 'Usada'),
        (ESTADO_VENCIDA, 'Vencida'),
        (ESTADO_CANCELADA, 'Cancelada'),
    ]

    residencia = models.ForeignKey(
        Residencia,
        on_delete=models.PROTECT,
        related_name='autorizaciones_visita',
        verbose_name='Residencia',
    )
    nombre_visitante = models.CharField('Nombre del visitante', max_length=150)
    documento = models.CharField('Documento', max_length=30)
    placa = models.CharField('Placa del vehículo', max_length=20, blank=True)
    valido_desde = models.DateTimeField('Válido desde')
    valido_hasta = models.DateTimeField('Válido hasta')
    token = models.CharField('Token privado', max_length=128, unique=True, default=generar_token_visita)
    estado = models.CharField('Estado', max_length=20, choices=ESTADOS, default=ESTADO_ACTIVA)
    creada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='autorizaciones_visita_creadas',
        verbose_name='Creada por',
    )
    visita = models.ForeignKey(
        Visitante,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='autorizaciones_qr',
        verbose_name='Visita registrada',
    )
    creada = models.DateTimeField('Creada el', auto_now_add=True)

    class Meta:
        ordering = ['-creada']
        verbose_name = 'Autorización de visita'
        verbose_name_plural = 'Autorizaciones de visita'
        indexes = [models.Index(fields=['residencia', 'estado'], name='qr_res_estado_idx')]

    def __str__(self):
        return f'{self.nombre_visitante} · {self.residencia}'

    def clean(self):
        super().clean()
        if not self.nombre_visitante or not self.nombre_visitante.strip():
            raise ValidationError({'nombre_visitante': 'El nombre del visitante es obligatorio.'})
        if not self.documento or not self.documento.strip():
            raise ValidationError({'documento': 'El documento del visitante es obligatorio.'})
        if self.valido_hasta <= self.valido_desde:
            raise ValidationError({'valido_hasta': 'La fecha final debe ser posterior a la inicial.'})
        if self.estado not in dict(self.ESTADOS):
            raise ValidationError({'estado': 'El estado de la autorización no es válido.'})
        if self.visita_id and self.visita.residencia_id != self.residencia_id:
            raise ValidationError({'visita': 'La visita registrada debe corresponder a esta residencia.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class IntentoValidacionQR(models.Model):
    RESULTADO_VALIDO = 'Válido'
    RESULTADO_NO_ENCONTRADO = 'No encontrado'
    RESULTADO_OTRA_COPROPIEDAD = 'Otra copropiedad'
    RESULTADO_VENCIDO = 'Vencido'
    RESULTADO_FUERA_VIGENCIA = 'Fuera de vigencia'
    RESULTADO_USADO = 'Ya usado'
    RESULTADO_CANCELADO = 'Cancelado'
    RESULTADO_DUPLICADO = 'Ingreso duplicado'
    RESULTADO_FUERA_HORARIO = 'Fuera de horario'
    RESULTADOS = [
        (RESULTADO_VALIDO, 'Válido'),
        (RESULTADO_NO_ENCONTRADO, 'No encontrado'),
        (RESULTADO_OTRA_COPROPIEDAD, 'Otra copropiedad'),
        (RESULTADO_VENCIDO, 'Vencido'),
        (RESULTADO_FUERA_VIGENCIA, 'Fuera de vigencia'),
        (RESULTADO_USADO, 'Ya usado'),
        (RESULTADO_CANCELADO, 'Cancelado'),
        (RESULTADO_DUPLICADO, 'Ingreso duplicado'),
        (RESULTADO_FUERA_HORARIO, 'Fuera de horario'),
    ]
    TIPO_VALIDACION = 'Validación'
    TIPO_GENERACION = 'Generación'
    TIPOS = [
        (TIPO_VALIDACION, 'Validación'),
        (TIPO_GENERACION, 'Generación'),
    ]

    propiedad_horizontal = models.ForeignKey(
        PropiedadHorizontal,
        on_delete=models.CASCADE,
        related_name='intentos_validacion_qr',
        verbose_name='Copropiedad donde se validó',
    )
    autorizacion = models.ForeignKey(
        AutorizacionVisita,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='intentos_validacion',
        verbose_name='Autorización',
    )
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='intentos_validacion_qr',
        verbose_name='Validado por',
    )
    huella_token = models.CharField(max_length=64, db_index=True)
    resultado = models.CharField(max_length=30, choices=RESULTADOS)
    tipo = models.CharField(max_length=12, choices=TIPOS, default=TIPO_VALIDACION)
    fecha = models.DateTimeField('Fecha del intento', auto_now_add=True)

    class Meta:
        ordering = ['-fecha']
        verbose_name = 'Intento de validación QR'
        verbose_name_plural = 'Intentos de validación QR'


class Camara(models.Model):
    ESTADO_ACTIVA = 'Activa'
    ESTADO_INACTIVA = 'Inactiva'
    ESTADO_MANTENIMIENTO = 'Mantenimiento'
    ESTADOS = [
        (ESTADO_ACTIVA, 'Activa'),
        (ESTADO_INACTIVA, 'Inactiva'),
        (ESTADO_MANTENIMIENTO, 'En mantenimiento'),
    ]

    ubicacion = models.CharField('Ubicación', max_length=150)
    estado = models.CharField('Estado', max_length=20, choices=ESTADOS, default=ESTADO_ACTIVA)
    zona = models.ForeignKey(
        'reservas.ZonaComun',
        on_delete=models.PROTECT,
        related_name='camaras',
        verbose_name='Zona común',
    )

    class Meta:
        ordering = ['ubicacion']
        verbose_name = 'Cámara'
        verbose_name_plural = 'Cámaras'

    def __str__(self):
        return f'Cámara en {self.ubicacion}'

    def clean(self):
        super().clean()
        if not self.ubicacion or not self.ubicacion.strip():
            raise ValidationError({'ubicacion': 'La ubicación de la cámara es obligatoria.'})
        if self.estado not in dict(self.ESTADOS):
            raise ValidationError({'estado': 'El estado de la cámara no es válido.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Vehiculo(models.Model):
    TIPO_AUTOMOVIL = 'Automóvil'
    TIPO_MOTOCICLETA = 'Motocicleta'
    TIPO_OTRO = 'Otro'
    TIPOS = [
        (TIPO_AUTOMOVIL, 'Automóvil'),
        (TIPO_MOTOCICLETA, 'Motocicleta'),
        (TIPO_OTRO, 'Otro'),
    ]

    placa = models.CharField('Placa', max_length=6, unique=True)
    tipo = models.CharField('Tipo', max_length=20, choices=TIPOS)
    residencia = models.ForeignKey(
        Residencia,
        on_delete=models.PROTECT,
        related_name='vehiculos',
        verbose_name='Residencia',
    )

    class Meta:
        ordering = ['placa']
        verbose_name = 'Vehículo'
        verbose_name_plural = 'Vehículos'

    def __str__(self):
        return f'{self.placa} ({self.tipo})'

    def clean(self):
        super().clean()
        if self.placa:
            self.placa = self.placa.replace(' ', '').upper()
            if not re.fullmatch(r'(?:[A-Z]{3}\d{3}|[A-Z]{3}\d{2}[A-Z])', self.placa):
                raise ValidationError({'placa': 'La placa debe tener un formato colombiano válido.'})
        if self.tipo not in dict(self.TIPOS):
            raise ValidationError({'tipo': 'El tipo de vehículo no es válido.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
