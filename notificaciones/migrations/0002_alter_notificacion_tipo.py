from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('notificaciones', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='notificacion',
            name='tipo',
            field=models.CharField(choices=[('Pago aprobado', 'Pago aprobado'), ('Pago rechazado', 'Pago rechazado'), ('Reserva verificada', 'Reserva verificada'), ('Reserva rechazada', 'Reserva rechazada'), ('Emergencia', 'Emergencia'), ('Cuenta de cobro corregida', 'Cuenta de cobro corregida'), ('Cuenta de cobro anulada', 'Cuenta de cobro anulada')], max_length=30, verbose_name='Tipo'),
        ),
    ]
