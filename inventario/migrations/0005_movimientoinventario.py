# Migración escrita a mano para el módulo de movimientos de inventario.

import django.core.validators
import django.db.models.deletion
import horisoft.file_validation
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('inventario', '0004_iteminventario_cantidad_minima'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='MovimientoInventario',
            fields=[
                ('id_movimiento', models.AutoField(primary_key=True, serialize=False)),
                ('tipo', models.CharField(choices=[('Salida', 'Salida'), ('Retorno', 'Retorno'), ('Ingreso', 'Ingreso'), ('Ajuste', 'Ajuste')], max_length=10, verbose_name='Tipo')),
                ('cantidad', models.PositiveIntegerField(verbose_name='Cantidad')),
                ('cantidad_antes', models.PositiveIntegerField(verbose_name='Disponible antes')),
                ('cantidad_despues', models.PositiveIntegerField(verbose_name='Disponible después')),
                ('ubicacion_origen', models.CharField(blank=True, max_length=200, verbose_name='Ubicación de origen')),
                ('ubicacion_destino', models.CharField(blank=True, max_length=200, verbose_name='Ubicación de destino')),
                ('motivo', models.CharField(max_length=200, verbose_name='Motivo o evento')),
                ('responsable', models.CharField(blank=True, max_length=150, verbose_name='Persona que recibe o entrega')),
                ('observaciones', models.TextField(blank=True, verbose_name='Observaciones')),
                ('fecha', models.DateTimeField(auto_now_add=True, verbose_name='Fecha')),
                ('documento_firmado', models.FileField(blank=True, upload_to=horisoft.file_validation.private_inventory_document_path, validators=[django.core.validators.FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png', 'pdf']), horisoft.file_validation.validate_private_document], verbose_name='Documento firmado')),
                ('documento_cargado', models.DateTimeField(blank=True, null=True, verbose_name='Documento cargado el')),
                ('item', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='movimientos', to='inventario.iteminventario', verbose_name='Ítem')),
                ('registrado_por', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='movimientos_inventario', to=settings.AUTH_USER_MODEL, verbose_name='Registrado por')),
                ('salida_relacionada', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='retornos', to='inventario.movimientoinventario', verbose_name='Salida relacionada')),
            ],
            options={
                'verbose_name': 'Movimiento de inventario',
                'verbose_name_plural': 'Movimientos de inventario',
                'ordering': ['-fecha', '-id_movimiento'],
            },
        ),
    ]
