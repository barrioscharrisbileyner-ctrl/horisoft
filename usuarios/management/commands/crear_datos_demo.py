"""
Carga datos de DEMOSTRACIÓN para recorrer el sistema y tomar las capturas del reporte.

    python manage.py crear_datos_demo --confirmar
    python manage.py crear_datos_demo --paginacion --confirmar

Es idempotente: se puede ejecutar varias veces sin duplicar nada.
Solo para entornos de prueba: crea usuarios con una contraseña conocida.
"""
from datetime import time, timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from comunicaciones.models import Comunicado
from financiera.models import CuentaCobro, Pago, ReportePago
from reservas.models import Reserva, ZonaComun
from residentes.models import AccesoPropiedad, Persona, PropiedadHorizontal, Residencia, UnidadResidencial
from seguridad.models import AutorizacionVisita, PoliticaVisitas
from usuarios.models import (ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_RESIDENTE,
                             ROL_VIGILANTE, PerfilUsuario)

CLAVE_DEMO = 'Horisoft#2026'


class Command(BaseCommand):
    help = 'Carga datos de demostración (unidades, residentes, zonas, usuarios por rol y una reserva).'

    def add_arguments(self, parser):
        parser.add_argument(
            '--confirmar',
            action='store_true',
            help='Confirma que esta base aislada está destinada exclusivamente a demostración.',
        )
        parser.add_argument(
            '--paginacion', action='store_true',
            help='Crea además 12 residentes de relleno para probar la paginación (CP-07).')

    @transaction.atomic
    def handle(self, *args, **opciones):
        if settings.ENVIRONMENT == 'production' and not opciones['confirmar']:
            raise CommandError(
                'En producción debes indicar --confirmar explícitamente para cargar datos demo.',
            )
        if not settings.DEBUG and not opciones['confirmar']:
            raise CommandError(
                'Los datos demo solo se cargan con DEBUG activo o indicando --confirmar.',
            )

        User = get_user_model()

        ph = PropiedadHorizontal.objects.first()
        if ph is None:
            ph = PropiedadHorizontal.objects.create(nombre='Conjunto Residencial Villa Serena')

        unidades = {}
        for numero in ('101', '102', '201'):
            unidades[numero], _ = UnidadResidencial.objects.get_or_create(
                numero_unidad=numero, propiedad_horizontal=ph,
                defaults={'tipo_unidad': 'Apartamento'})

        ana, _ = Persona.objects.get_or_create(
            numero_documento='111',
            defaults={'nombre': 'Ana Pérez', 'telefono': '3001112233', 'email': 'ana@horisoft.com'})
        luis, _ = Persona.objects.get_or_create(
            numero_documento='222',
            defaults={'nombre': 'Luis Gómez', 'telefono': '3004445566', 'email': 'luis@horisoft.com'})

        res_ana, _ = Residencia.objects.get_or_create(
            persona=ana, unidad=unidades['101'], rol=Residencia.ROL_PROPIETARIO)
        res_luis, _ = Residencia.objects.get_or_create(
            persona=luis, unidad=unidades['201'], rol=Residencia.ROL_PROPIETARIO)

        salon, _ = ZonaComun.objects.get_or_create(
            propiedad_horizontal=ph,
            nombre='Salón Social',
            defaults={'descripcion': 'Salón para eventos y reuniones', 'capacidad': 50,
                      'costo_reserva': 80000, 'estado': ZonaComun.ESTADO_DISPONIBLE})
        ZonaComun.objects.get_or_create(
            propiedad_horizontal=ph,
            nombre='Piscina',
            defaults={'descripcion': 'Piscina para adultos y niños', 'capacidad': 30,
                      'costo_reserva': 0, 'estado': ZonaComun.ESTADO_DISPONIBLE})
        ZonaComun.objects.get_or_create(
            propiedad_horizontal=ph,
            nombre='Cancha Múltiple',
            defaults={'descripcion': 'Cancha de fútbol y baloncesto', 'capacidad': 20,
                      'costo_reserva': 0, 'estado': ZonaComun.ESTADO_MANTENIMIENTO})

        usuarios = [
            ('admin@horisoft.com', 'Admin', 'Horisoft', ROL_ADMINISTRADOR, None),
            ('administrativo@horisoft.com', 'Ana María', 'Administrativa', ROL_ADMINISTRATIVO, None),
            ('vigilante@horisoft.com', 'Víctor', 'Vigilante', ROL_VIGILANTE, None),
            ('ana@horisoft.com', 'Ana', 'Pérez', ROL_RESIDENTE, ana),
            ('luis@horisoft.com', 'Luis', 'Gómez', ROL_RESIDENTE, luis),
        ]
        for correo, nombre, apellido, rol, persona in usuarios:
            if User.objects.filter(username=correo).exists():
                user = User.objects.get(username=correo)
                if rol != ROL_RESIDENTE:
                    AccesoPropiedad.objects.get_or_create(
                        usuario=user, propiedad_horizontal=ph,
                    )
                continue
            user = User.objects.create_user(
                username=correo, email=correo, password=CLAVE_DEMO,
                first_name=nombre, last_name=apellido, is_staff=(rol == ROL_ADMINISTRADOR))
            PerfilUsuario.objects.create(user=user, rol=rol, persona=persona)
            if rol != ROL_RESIDENTE:
                AccesoPropiedad.objects.get_or_create(
                    usuario=user, propiedad_horizontal=ph,
                )

        admin = User.objects.get(username='admin@horisoft.com')
        residente_demo = User.objects.get(username='ana@horisoft.com')
        PoliticaVisitas.objects.get_or_create(propiedad_horizontal=ph)
        ahora = timezone.now()
        AutorizacionVisita.objects.get_or_create(
            residencia=res_ana,
            documento='DEMO-QR-01',
            estado=AutorizacionVisita.ESTADO_ACTIVA,
            valido_hasta__gt=ahora,
            defaults={
                'nombre_visitante': 'Visitante QR de demostración',
                'valido_desde': ahora,
                'valido_hasta': ahora + timedelta(hours=2),
                'creada_por': residente_demo,
            },
        )
        cuenta_demo, _ = CuentaCobro.objects.get_or_create(
            residencia=res_ana,
            concepto='Cuota de administración - demostración',
            defaults={
                'valor': 150000,
                'fecha_vencimiento': timezone.localdate() + timedelta(days=30),
            },
        )
        ReportePago.objects.get_or_create(
            cuenta=cuenta_demo,
            referencia='DEMO-PAGO-01',
            defaults={
                'valor_reportado': 50000,
                'fecha_pago': timezone.localdate(),
                'metodo_pago': Pago.METODO_TRANSFERENCIA,
                'comprobante': ContentFile(
                    b'%PDF-1.4\nComprobante ficticio de demostracion.\n',
                    name='comprobante-demo.pdf',
                ),
            },
        )
        Comunicado.objects.get_or_create(
            titulo='Mantenimiento programado del ascensor',
            propiedad_horizontal=ph,
            defaults={
                'contenido': 'El ascensor estará en mantenimiento el próximo sábado.',
                'tipo': Comunicado.TIPO_JUNTA,
                'fecha_evento': timezone.now() + timedelta(days=7),
                'dirigido_a': Comunicado.DIRIGIDO_A_TODOS,
                'autor': admin,
            },
        )
        Comunicado.objects.get_or_create(
            titulo='Aviso de emergencia de demostración',
            propiedad_horizontal=ph,
            defaults={
                'contenido': 'Este aviso de emergencia se muestra como banner en la aplicación.',
                'tipo': Comunicado.TIPO_EMERGENCIA,
                'vigencia_hasta': timezone.localdate() + timedelta(days=7),
                'dirigido_a': Comunicado.DIRIGIDO_A_TODOS,
                'autor': admin,
            },
        )

        # Una reserva de Luis: sirve para comprobar que Ana NO la ve en su lista (CP-26).
        reserva_demo, creada = Reserva.objects.get_or_create(
            zona=salon, residencia=res_luis, fecha=timezone.localdate() + timedelta(days=3),
            hora_inicio=time(18, 0), hora_fin=time(20, 0),
            defaults={
                'estado': Reserva.ESTADO_CONFIRMADA,
                'observaciones': 'Reunión familiar',
                'valor_a_pagar': salon.costo_reserva,
                'estado_pago': (
                    Reserva.PAGO_VERIFICADO if salon.costo_reserva > 0 else Reserva.PAGO_NO_APLICA
                ),
                'comprobante': ContentFile(
                    b'%PDF-1.4\nComprobante ficticio de reserva.\n',
                    name='reserva-demo.pdf',
                ) if salon.costo_reserva > 0 else None,
                'verificado_por': admin if salon.costo_reserva > 0 else None,
                'fecha_verificacion': timezone.now() if salon.costo_reserva > 0 else None,
            },
        )
        if not creada and reserva_demo.valor_a_pagar != salon.costo_reserva:
            reserva_demo.valor_a_pagar = salon.costo_reserva
            reserva_demo.estado_pago = (
                Reserva.PAGO_VERIFICADO if salon.costo_reserva > 0 else Reserva.PAGO_NO_APLICA
            )
            reserva_demo.comprobante = ContentFile(
                b'%PDF-1.4\nComprobante ficticio de reserva.\n',
                name='reserva-demo.pdf',
            ) if salon.costo_reserva > 0 else None
            reserva_demo.verificado_por = admin if salon.costo_reserva > 0 else None
            reserva_demo.fecha_verificacion = timezone.now() if salon.costo_reserva > 0 else None
            reserva_demo.save()

        if opciones['paginacion']:
            for i in range(12):
                persona_demo, _ = Persona.objects.get_or_create(
                    numero_documento=f'9{i:02d}', defaults={'nombre': f'Residente Demo {i:02d}'})
                persona_demo.propiedades.add(ph)

        self.stdout.write(self.style.SUCCESS('Datos de demostración listos.'))
        self.stdout.write(f'\nUsuarios (contraseña de todos: {CLAVE_DEMO})')
        for correo, _n, _a, rol, _p in usuarios:
            self.stdout.write(f'  {rol:<15} {correo}')
        if opciones['paginacion']:
            self.stdout.write('\nSe crearon 12 residentes de relleno (documentos 900 a 911).')
