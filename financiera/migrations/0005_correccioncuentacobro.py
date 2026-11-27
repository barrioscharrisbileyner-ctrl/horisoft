import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('financiera', '0004_alter_pago_metodo_pago_alter_reportepago_metodo_pago'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='CorreccionCuentaCobro',
            fields=[
                ('id_correccion', models.AutoField(primary_key=True, serialize=False)),
                ('accion', models.CharField(choices=[('Edición', 'Edición'), ('Anulación', 'Anulación')], max_length=20, verbose_name='Acción')),
                ('observacion', models.TextField(verbose_name='Observación')),
                ('datos_anteriores', models.JSONField(default=dict, verbose_name='Datos anteriores')),
                ('datos_nuevos', models.JSONField(default=dict, verbose_name='Datos nuevos')),
                ('fecha', models.DateTimeField(auto_now_add=True, verbose_name='Fecha')),
                ('cuenta', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='correcciones', to='financiera.cuentacobro', verbose_name='Cuenta')),
                ('realizado_por', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='correcciones_cuentas', to=settings.AUTH_USER_MODEL, verbose_name='Realizado por')),
            ],
            options={
                'verbose_name': 'Corrección de cuenta de cobro',
                'verbose_name_plural': 'Correcciones de cuentas de cobro',
                'ordering': ['-fecha', '-id_correccion'],
            },
        ),
    ]
