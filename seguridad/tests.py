from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import time, timedelta
from threading import Barrier, Thread
from unittest import skipUnless

from django.core.management import call_command
from django.core.management.base import CommandError
from django.core.exceptions import ValidationError
from django.db import close_old_connections, connection
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from django.test.utils import override_settings
from django.utils import timezone
from unittest.mock import patch

from auditoria.models import AuditEvent
from residentes.models import Persona, PropiedadHorizontal, Residencia, UnidadResidencial
from usuarios.models import ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_RESIDENTE, ROL_VIGILANTE
from usuarios.testing import crear_usuario_con_rol

from .models import (
    AutorizacionVisita,
    Camara,
    IntentoValidacionQR,
    PoliticaVisitas,
    Vehiculo,
    Vigilante,
    Visitante,
)
from .services import (
    crear_autorizacion_visita,
    crear_vigilante,
    registrar_ingreso,
    validar_autorizacion_visita,
)


class SeguridadTests(TestCase):
    def setUp(self):
        ph = PropiedadHorizontal.objects.create(id_ph=1, nombre='Conjunto Seguridad')
        self.admin = crear_usuario_con_rol('admin-seguridad@horisoft.com', ROL_ADMINISTRADOR)
        self.vigilante_user = crear_usuario_con_rol('vigilante-seguridad@horisoft.com', ROL_VIGILANTE)

        unidad = UnidadResidencial.objects.create(numero_unidad='202', tipo_unidad='Apartamento', propiedad_horizontal=ph)
        persona = Persona.objects.create(numero_documento='998877', nombre='Ana Seguridad')
        self.residencia = Residencia.objects.create(persona=persona, unidad=unidad, rol=Residencia.ROL_PROPIETARIO)
        self.residente_user = crear_usuario_con_rol(
            'residente-seguridad@horisoft.com', ROL_RESIDENTE, persona=persona,
        )

    def test_seg_01_crear_vigilante_con_turno_valido(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse('seguridad:vigilante_crear'),
            {
                'nombre': 'Carlos Torres',
                'documento': '1122334455',
                'telefono': '3001234567',
                'turno': Vigilante.TURNO_DIURNO,
                'estado': Vigilante.ESTADO_ACTIVO,
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Vigilante.objects.filter(documento='1122334455').exists())

    def test_seg_02_documento_duplicado_rechazado(self):
        crear_vigilante(
            'Luis Vigilante', '123456', self.residencia.unidad.propiedad_horizontal,
            telefono='3000000000', turno=Vigilante.TURNO_NOCTURNO,
        )
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse('seguridad:vigilante_crear'),
            {
                'nombre': 'Luis Segundo',
                'documento': '123456',
                'telefono': '3001111111',
                'turno': Vigilante.TURNO_DIURNO,
                'estado': Vigilante.ESTADO_ACTIVO,
            },
        )
        self.assertContains(response, 'documento')

    def test_seg_03_no_permite_doble_ingreso_activo_mismo_documento(self):
        vigilante = crear_vigilante(
            'Pedro Vigilante', '654321', self.residencia.unidad.propiedad_horizontal,
            turno=Vigilante.TURNO_MIXTO,
        )
        registrar_ingreso(
            nombre='Visitante Uno',
            documento='557788',
            residencia=self.residencia,
            vigilante=vigilante,
            motivo='Visita familiar',
        )
        with self.assertRaisesMessage(ValueError, 'ingreso activo'):
            registrar_ingreso(
                nombre='Visitante Dos',
                documento='557788',
                residencia=self.residencia,
                vigilante=vigilante,
                motivo='Otra visita',
            )

    def test_seg_04_registrar_salida_cierra_visita(self):
        vigilante = crear_vigilante(
            'Sara Vigilante', '887766', self.residencia.unidad.propiedad_horizontal,
            turno=Vigilante.TURNO_DIURNO,
        )
        visita = registrar_ingreso(
            nombre='Visitante Final',
            documento='9988771',
            residencia=self.residencia,
            vigilante=vigilante,
            motivo='Entrega de paquete',
        )
        self.client.force_login(self.vigilante_user)
        response = self.client.post(reverse('seguridad:salida', args=[visita.pk]), follow=True)
        self.assertEqual(response.status_code, 200)
        visita.refresh_from_db()
        self.assertEqual(visita.estado, Visitante.ESTADO_FINALIZADA)

    def test_camara_se_asocia_a_una_zona_y_rechaza_ubicacion_vacia(self):
        from reservas.models import ZonaComun

        zona = ZonaComun.objects.create(
            nombre='Entrada principal',
            capacidad=1,
            propiedad_horizontal=self.residencia.unidad.propiedad_horizontal,
        )
        camara = Camara.objects.create(ubicacion='Portería', zona=zona)
        self.assertEqual(camara.estado, Camara.ESTADO_ACTIVA)
        with self.assertRaisesMessage(ValidationError, 'ubicación'):
            Camara.objects.create(ubicacion=' ', zona=zona)

    def test_vehiculo_valida_placas_colombianas_y_unicidad(self):
        carro = Vehiculo.objects.create(
            placa='abc123',
            tipo=Vehiculo.TIPO_AUTOMOVIL,
            residencia=self.residencia,
        )
        moto = Vehiculo.objects.create(
            placa='def45g',
            tipo=Vehiculo.TIPO_MOTOCICLETA,
            residencia=self.residencia,
        )
        self.assertEqual(carro.placa, 'ABC123')
        self.assertEqual(moto.placa, 'DEF45G')

        with self.assertRaisesMessage(ValidationError, 'formato colombiano'):
            Vehiculo.objects.create(
                placa='A1B23C',
                tipo=Vehiculo.TIPO_AUTOMOVIL,
                residencia=self.residencia,
            )
        with self.assertRaises(ValidationError):
            Vehiculo.objects.create(
                placa='ABC123',
                tipo=Vehiculo.TIPO_AUTOMOVIL,
                residencia=self.residencia,
            )

    def test_residente_registra_vehiculo_solo_en_su_residencia(self):
        self.client.force_login(self.residente_user)
        response = self.client.post(
            reverse('seguridad:vehiculo_crear'),
            {
                'placa': 'ABC123',
                'tipo': Vehiculo.TIPO_AUTOMOVIL,
                'residencia': self.residencia.pk,
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Vehiculo.objects.filter(placa='ABC123').exists())

        otra_propiedad = PropiedadHorizontal.objects.create(nombre='Otra seguridad')
        otra_unidad = UnidadResidencial.objects.create(numero_unidad='303', propiedad_horizontal=otra_propiedad)
        otra_persona = Persona.objects.create(numero_documento='998878', nombre='Otra persona')
        otra_residencia = Residencia.objects.create(persona=otra_persona, unidad=otra_unidad)
        respuesta_ajena = self.client.post(
            reverse('seguridad:vehiculo_crear'),
            {
                'placa': 'DEF456',
                'tipo': Vehiculo.TIPO_AUTOMOVIL,
                'residencia': otra_residencia.pk,
            },
        )
        self.assertContains(respuesta_ajena, 'residencia')
        self.assertFalse(Vehiculo.objects.filter(placa='DEF456').exists())

    def test_vigilante_no_puede_administrar_vehiculos(self):
        self.client.force_login(self.vigilante_user)
        response = self.client.get(reverse('seguridad:vehiculo_crear'))
        self.assertEqual(response.status_code, 403)


class QRVisitasTests(TestCase):
    def setUp(self):
        self.propiedad = PropiedadHorizontal.objects.create(nombre='Conjunto QR')
        self.unidad = UnidadResidencial.objects.create(
            numero_unidad='301',
            tipo_unidad='Apartamento',
            propiedad_horizontal=self.propiedad,
        )
        self.persona = Persona.objects.create(numero_documento='QR-RES-1', nombre='Residente QR')
        self.residencia = Residencia.objects.create(
            persona=self.persona,
            unidad=self.unidad,
            rol=Residencia.ROL_PROPIETARIO,
        )
        self.residente = crear_usuario_con_rol(
            'residente-qr@horisoft.com', ROL_RESIDENTE, persona=self.persona,
        )
        self.admin = crear_usuario_con_rol('admin-qr@horisoft.com', ROL_ADMINISTRADOR)
        self.administrativo = crear_usuario_con_rol(
            'administrativo-qr@horisoft.com', ROL_ADMINISTRATIVO,
        )
        self.vigilante = crear_usuario_con_rol('vigilante-qr@horisoft.com', ROL_VIGILANTE)
        self.ahora = timezone.localtime().replace(hour=10, minute=0, second=0, microsecond=0)

    def crear_autorizacion(self, **cambios):
        datos = {
            'residencia': self.residencia,
            'usuario': self.residente,
            'nombre_visitante': 'Visitante QR',
            'documento': 'DOC-QR-1',
            'placa': 'ABC123',
            'valido_desde': self.ahora + timedelta(minutes=5),
            'valido_hasta': self.ahora + timedelta(hours=2),
            'ahora': self.ahora,
        }
        datos.update(cambios)
        return crear_autorizacion_visita(**datos)

    def test_residente_genera_qr_ve_historial_y_descarga_imagen_privada(self):
        self.client.force_login(self.residente)
        with patch('seguridad.services.timezone.now', return_value=self.ahora):
            respuesta = self.client.post(
                reverse('seguridad:mis_visitas'),
                {
                    'residencia': self.residencia.pk,
                    'nombre_visitante': 'Visita de Ana',
                    'documento': 'DOC-123',
                    'placa': '',
                    'valido_desde': (self.ahora + timedelta(minutes=5)).strftime('%Y-%m-%dT%H:%M'),
                    'valido_hasta': (self.ahora + timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M'),
                },
                follow=True,
            )
        self.assertEqual(respuesta.status_code, 200)
        autorizacion = AutorizacionVisita.objects.get(documento='DOC-123')
        self.assertIn(autorizacion.nombre_visitante, respuesta.content.decode())
        imagen = self.client.get(reverse('seguridad:imagen_qr', args=[autorizacion.pk]))
        self.assertEqual(imagen.status_code, 200)
        self.assertEqual(imagen['Content-Type'], 'image/png')
        self.assertTrue(imagen.content.startswith(b'\x89PNG\r\n\x1a\n'))
        self.assertEqual(imagen['Cache-Control'], 'no-store')
        self.assertTrue(AuditEvent.objects.filter(
            path=reverse('seguridad:mis_visitas'),
            method='POST',
            actor=self.residente,
        ).exists())

    def test_qr_fuera_de_ventana_se_rechaza_y_queda_registrado(self):
        self.client.force_login(self.residente)
        fuera = self.ahora.replace(hour=22)
        with patch('seguridad.services.timezone.now', return_value=fuera):
            respuesta = self.client.post(
                reverse('seguridad:mis_visitas'),
                {
                    'residencia': self.residencia.pk,
                    'nombre_visitante': 'Visita nocturna',
                    'documento': 'DOC-NOCHE',
                    'placa': '',
                    'valido_desde': (fuera + timedelta(minutes=5)).strftime('%Y-%m-%dT%H:%M'),
                    'valido_hasta': (fuera + timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M'),
                },
                follow=True,
            )
        self.assertContains(respuesta, 'generación de códigos QR está habilitada')
        intento = IntentoValidacionQR.objects.get(tipo=IntentoValidacionQR.TIPO_GENERACION)
        self.assertEqual(intento.resultado, IntentoValidacionQR.RESULTADO_FUERA_HORARIO)
        self.assertEqual(intento.propiedad_horizontal, self.propiedad)

    def test_validacion_crea_visita_marca_qr_usado_y_rechaza_reuso(self):
        autorizacion = self.crear_autorizacion(
        )
        self.client.force_login(self.vigilante)
        with patch(
            'seguridad.services.timezone.now',
            return_value=self.ahora + timedelta(minutes=10),
        ):
            respuesta = self.client.post(
                reverse('seguridad:validar_qr'),
                {'propiedad': self.propiedad.pk, 'token': autorizacion.token},
                follow=True,
            )
        self.assertContains(respuesta, 'Ingreso autorizado')
        autorizacion.refresh_from_db()
        visita = Visitante.objects.get(pk=autorizacion.visita_id)
        self.assertEqual(autorizacion.estado, AutorizacionVisita.ESTADO_USADA)
        self.assertEqual(visita.origen, Visitante.ORIGEN_QR)
        self.assertIsNone(visita.vigilante)
        self.assertEqual(visita.registrado_por, self.vigilante)
        self.assertEqual(visita.residencia, self.residencia)
        with patch(
            'seguridad.services.timezone.now',
            return_value=self.ahora + timedelta(minutes=10),
        ):
            self.client.post(
                reverse('seguridad:validar_qr'),
                {'propiedad': self.propiedad.pk, 'token': autorizacion.token},
            )
        self.assertEqual(
            IntentoValidacionQR.objects.filter(resultado=IntentoValidacionQR.RESULTADO_USADO).count(),
            1,
        )

    def test_qr_vencido_y_de_otra_copropiedad_quedan_registrados(self):
        expirado = AutorizacionVisita.objects.create(
            residencia=self.residencia,
            nombre_visitante='Visitante expirado',
            documento='DOC-EXP',
            valido_desde=self.ahora - timedelta(hours=3),
            valido_hasta=self.ahora - timedelta(minutes=1),
            creada_por=self.residente,
        )
        otra_propiedad = PropiedadHorizontal.objects.create(nombre='Otra copropiedad')
        otra_unidad = UnidadResidencial.objects.create(
            numero_unidad='401',
            tipo_unidad='Apartamento',
            propiedad_horizontal=otra_propiedad,
        )
        otra_persona = Persona.objects.create(numero_documento='QR-RES-2', nombre='Otra residente')
        otra_residencia = Residencia.objects.create(persona=otra_persona, unidad=otra_unidad)
        otro_residente = crear_usuario_con_rol(
            'otra-residente-qr@horisoft.com', ROL_RESIDENTE, persona=otra_persona,
        )
        con_propiedad_ajena = self.crear_autorizacion(
            residencia=otra_residencia,
            usuario=otro_residente,
            valido_desde=self.ahora + timedelta(minutes=5),
            valido_hasta=self.ahora + timedelta(hours=1),
            documento='DOC-OTRA',
        )

        resultado_vencido = validar_autorizacion_visita(
            token=expirado.token,
            propiedad=self.propiedad,
            usuario=self.vigilante,
            ahora=self.ahora,
        )[1]
        resultado_ajeno = validar_autorizacion_visita(
            token=con_propiedad_ajena.token,
            propiedad=self.propiedad,
            usuario=self.vigilante,
            ahora=self.ahora,
        )[1]
        self.assertEqual(resultado_vencido, IntentoValidacionQR.RESULTADO_VENCIDO)
        self.assertEqual(resultado_ajeno, IntentoValidacionQR.RESULTADO_OTRA_COPROPIEDAD)
        self.assertEqual(IntentoValidacionQR.objects.count(), 2)
        intento_ajeno = IntentoValidacionQR.objects.get(
            resultado=IntentoValidacionQR.RESULTADO_OTRA_COPROPIEDAD,
        )
        self.assertIsNone(intento_ajeno.autorizacion_id)

    def test_roles_y_aislamiento_en_pantallas_qr(self):
        autorizacion = self.crear_autorizacion()
        self.client.force_login(self.residente)
        self.assertEqual(self.client.get(reverse('seguridad:mis_visitas')).status_code, 200)
        self.assertEqual(self.client.get(reverse('seguridad:validar_qr')).status_code, 403)
        self.assertEqual(
            self.client.get(reverse('seguridad:imagen_qr', args=[autorizacion.pk])).status_code,
            200,
        )

        otra_propiedad = PropiedadHorizontal.objects.create(nombre='Propiedad privada')
        otra_unidad = UnidadResidencial.objects.create(
            numero_unidad='501',
            tipo_unidad='Apartamento',
            propiedad_horizontal=otra_propiedad,
        )
        otra_persona = Persona.objects.create(numero_documento='QR-PRIV-1', nombre='Otra persona')
        otra_residencia = Residencia.objects.create(persona=otra_persona, unidad=otra_unidad)
        otro_residente = crear_usuario_con_rol(
            'privado-qr@horisoft.com', ROL_RESIDENTE, persona=otra_persona,
        )
        qr_ajeno = AutorizacionVisita.objects.create(
            residencia=otra_residencia,
            nombre_visitante='Privado',
            documento='DOC-PRIV',
            valido_desde=self.ahora,
            valido_hasta=self.ahora + timedelta(hours=1),
            creada_por=otro_residente,
        )
        self.assertEqual(
            self.client.get(reverse('seguridad:imagen_qr', args=[qr_ajeno.pk])).status_code,
            404,
        )

        self.client.force_login(self.administrativo)
        lector = self.client.get(reverse('seguridad:validar_qr'))
        self.assertEqual(lector.status_code, 200)
        self.assertContains(lector, 'html5-qrcode.min.js')
        self.assertEqual(self.client.get(reverse('seguridad:politicas_visitas')).status_code, 403)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse('seguridad:politicas_visitas')).status_code, 200)
        respuesta = self.client.post(
            reverse('seguridad:politicas_visitas'),
            {
                'propiedad_horizontal': self.propiedad.pk,
                'hora_inicio_generacion': '07:00',
                'hora_fin_generacion': '19:00',
                'max_qr_activos_por_unidad': '2',
                'antelacion_maxima_horas': '72',
                'duracion_maxima_horas': '12',
            },
            follow=True,
        )
        self.assertEqual(respuesta.status_code, 200)
        politica = PoliticaVisitas.objects.get(propiedad_horizontal=self.propiedad)
        self.assertEqual(politica.hora_inicio_generacion, time(7, 0))
        self.assertEqual(self.client.get(reverse('seguridad:intentos_qr')).status_code, 200)

    def test_politica_limita_cantidad_y_validez(self):
        PoliticaVisitas.objects.create(
            propiedad_horizontal=self.propiedad,
            max_qr_activos_por_unidad=1,
            duracion_maxima_horas=1,
        )
        self.crear_autorizacion(valido_hasta=self.ahora + timedelta(minutes=45))
        with self.assertRaisesMessage(ValidationError, 'máximo de códigos QR activos'):
            self.crear_autorizacion(
                documento='DOC-TOO-MANY',
                valido_hasta=self.ahora + timedelta(minutes=45),
            )
        with self.assertRaisesMessage(ValidationError, 'duración máxima'):
            self.crear_autorizacion(
                documento='DOC-LARGO',
                valido_hasta=self.ahora + timedelta(hours=2),
            )

    def test_comando_demo_crea_politica_y_autorizacion_temporal(self):
        with TemporaryDirectory() as media_temporal, override_settings(MEDIA_ROOT=media_temporal):
            call_command('crear_datos_demo', confirmar=True, verbosity=0)
        self.assertTrue(PoliticaVisitas.objects.exists())
        self.assertTrue(
            AutorizacionVisita.objects.filter(
                documento='DEMO-QR-01',
                estado=AutorizacionVisita.ESTADO_ACTIVA,
            ).exists()
        )

    def test_comando_demo_exige_confirmacion_con_debug_desactivado(self):
        with override_settings(DEBUG=False, ENVIRONMENT='development'):
            with self.assertRaisesMessage(CommandError, 'DEBUG activo o indicando --confirmar'):
                call_command('crear_datos_demo', verbosity=0)

    def test_comando_demo_exige_confirmacion_en_produccion_aunque_debug_este_activo(self):
        with override_settings(DEBUG=True, ENVIRONMENT='production'):
            with self.assertRaisesMessage(CommandError, 'En producción debes indicar --confirmar'):
                call_command('crear_datos_demo', verbosity=0)


@skipUnless(
    connection.vendor == 'mysql',
    'Esta prueba requiere MySQL para verificar el bloqueo y consumo atómico del QR.',
)
class AutorizacionQrConcurrenteTest(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        self.propiedad = PropiedadHorizontal.objects.create(nombre='Copropiedad QR concurrente')
        unidad = UnidadResidencial.objects.create(
            numero_unidad='QR-101',
            tipo_unidad='Apartamento',
            propiedad_horizontal=self.propiedad,
        )
        persona = Persona.objects.create(numero_documento='QR-CONC-1', nombre='Residente QR')
        residencia = Residencia.objects.create(persona=persona, unidad=unidad)
        self.residente = crear_usuario_con_rol(
            'residente-qr-concurrente@horisoft.com',
            ROL_RESIDENTE,
            persona=persona,
        )
        self.vigilante = crear_usuario_con_rol(
            'vigilante-qr-concurrente@horisoft.com',
            ROL_VIGILANTE,
        )
        ahora = timezone.now()
        self.autorizacion = AutorizacionVisita.objects.create(
            residencia=residencia,
            nombre_visitante='Visitante QR',
            documento='DOC-QR-CONC',
            valido_desde=ahora - timedelta(minutes=1),
            valido_hasta=ahora + timedelta(hours=1),
            creada_por=self.residente,
        )

    def test_dos_validaciones_simultaneas_consumen_qr_una_sola_vez(self):
        barrera = Barrier(3)
        resultados = []
        errores = []

        def validar():
            close_old_connections()
            try:
                barrera.wait(timeout=10)
                propiedad = PropiedadHorizontal.objects.get(pk=self.propiedad.pk)
                usuario = type(self.vigilante).objects.get(pk=self.vigilante.pk)
                _, resultado = validar_autorizacion_visita(
                    token=self.autorizacion.token,
                    propiedad=propiedad,
                    usuario=usuario,
                )
                resultados.append(resultado)
            except Exception as error:
                errores.append(error)
            finally:
                close_old_connections()

        hilos = [Thread(target=validar) for _ in range(2)]
        for hilo in hilos:
            hilo.start()
        barrera.wait(timeout=10)
        for hilo in hilos:
            hilo.join(timeout=20)

        self.assertFalse(any(hilo.is_alive() for hilo in hilos))
        self.assertEqual(errores, [])
        self.assertCountEqual(resultados, [
            IntentoValidacionQR.RESULTADO_VALIDO,
            IntentoValidacionQR.RESULTADO_USADO,
        ])
        self.assertEqual(Visitante.objects.filter(origen=Visitante.ORIGEN_QR).count(), 1)


class VisitasPrivacidadResidenteTests(TestCase):
    """El residente solo ve las visitas de su unidad; el personal ve todas."""

    def setUp(self):
        self.ph = PropiedadHorizontal.objects.create(nombre='Conjunto Privacidad')
        self.unidad_a = UnidadResidencial.objects.create(
            numero_unidad='101', tipo_unidad='Apartamento', propiedad_horizontal=self.ph)
        self.unidad_b = UnidadResidencial.objects.create(
            numero_unidad='102', tipo_unidad='Apartamento', propiedad_horizontal=self.ph)
        self.persona_a = Persona.objects.create(numero_documento='P-A', nombre='Residente A')
        self.persona_b = Persona.objects.create(numero_documento='P-B', nombre='Residente B')
        self.res_a = Residencia.objects.create(
            persona=self.persona_a, unidad=self.unidad_a, rol=Residencia.ROL_PROPIETARIO)
        self.res_b = Residencia.objects.create(
            persona=self.persona_b, unidad=self.unidad_b, rol=Residencia.ROL_PROPIETARIO)
        self.user_a = crear_usuario_con_rol('a-priv@horisoft.com', ROL_RESIDENTE, persona=self.persona_a)
        self.vigilante = crear_usuario_con_rol('vig-priv@horisoft.com', ROL_VIGILANTE)
        self.admin = crear_usuario_con_rol('admin-priv@horisoft.com', ROL_ADMINISTRADOR)
        Visitante.objects.create(nombre='Visita De A', documento='CC-111', residencia=self.res_a)
        Visitante.objects.create(nombre='Visita De B', documento='CC-222', residencia=self.res_b)

    def test_residente_solo_ve_visitas_de_su_unidad(self):
        self.client.force_login(self.user_a)
        respuesta = self.client.get(reverse('seguridad:visitantes'))
        self.assertContains(respuesta, 'CC-111')
        self.assertNotContains(respuesta, 'CC-222')
        self.assertNotContains(respuesta, 'Visita De B')

    def test_residente_ve_visitas_de_toda_su_unidad_aunque_las_registre_otro_residente(self):
        familiar = Persona.objects.create(numero_documento='P-A2', nombre='Familiar A')
        res_familiar = Residencia.objects.create(
            persona=familiar, unidad=self.unidad_a, rol=Residencia.ROL_FAMILIAR)
        Visitante.objects.create(nombre='Visita Familiar', documento='CC-333', residencia=res_familiar)
        self.client.force_login(self.user_a)
        respuesta = self.client.get(reverse('seguridad:visitantes'))
        self.assertContains(respuesta, 'CC-333')

    def test_personal_sigue_viendo_todas_las_visitas(self):
        for usuario in (self.vigilante, self.admin):
            self.client.force_login(usuario)
            respuesta = self.client.get(reverse('seguridad:visitantes'))
            self.assertContains(respuesta, 'CC-111')
            self.assertContains(respuesta, 'CC-222')


class VigilantesDocumentoPrivadoTests(TestCase):
    def setUp(self):
        ph = PropiedadHorizontal.objects.create(nombre='Conjunto Vigilantes')
        unidad = UnidadResidencial.objects.create(
            numero_unidad='101', tipo_unidad='Apartamento', propiedad_horizontal=ph)
        persona = Persona.objects.create(numero_documento='V-RES', nombre='Residente V')
        Residencia.objects.create(persona=persona, unidad=unidad)
        self.residente = crear_usuario_con_rol('res-vig@horisoft.com', ROL_RESIDENTE, persona=persona)
        self.admin = crear_usuario_con_rol('adm-vig@horisoft.com', ROL_ADMINISTRADOR)
        crear_vigilante(
            nombre='Vigilante Uno', documento='CC-VIG-777', propiedad_horizontal=ph,
            telefono='3000000000', turno='Diurno', estado='Activo')

    def test_residente_no_ve_documento_del_vigilante_y_admin_si(self):
        self.client.force_login(self.residente)
        respuesta = self.client.get(reverse('seguridad:vigilantes'))
        self.assertContains(respuesta, 'Vigilante Uno')
        self.assertNotContains(respuesta, 'CC-VIG-777')
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse('seguridad:vigilantes')), 'CC-VIG-777')


class LectorQrCamaraTests(TestCase):
    def test_pantalla_de_validacion_abre_la_camara_automaticamente(self):
        vigilante = crear_usuario_con_rol('vig-camara@horisoft.com', ROL_VIGILANTE)
        self.client.force_login(vigilante)
        respuesta = self.client.get(reverse('seguridad:validar_qr'))
        self.assertContains(respuesta, 'id="abrir-camara"')
        self.assertContains(respuesta, 'id="cambiar-camara"')
        self.assertContains(respuesta, 'lector_qr.js')
        ruta = Path(__file__).resolve().parent / 'static' / 'seguridad' / 'lector_qr.js'
        script = ruta.read_text(encoding='utf-8')
        self.assertIn('new Html5Qrcode', script)
        self.assertIn("facingMode: 'environment'", script)
        self.assertNotIn('Html5QrcodeScanner', script)


class ValidacionQrRobustezTests(TestCase):
    """Casos reales que antes terminaban en rechazo: inicio "ahora", texto sucio del lector y motivos."""

    def setUp(self):
        self.propiedad = PropiedadHorizontal.objects.create(nombre='Conjunto Robustez')
        unidad = UnidadResidencial.objects.create(
            numero_unidad='401', tipo_unidad='Apartamento', propiedad_horizontal=self.propiedad)
        persona = Persona.objects.create(numero_documento='ROB-1', nombre='Residente Robustez')
        self.residencia = Residencia.objects.create(persona=persona, unidad=unidad)
        self.residente = crear_usuario_con_rol('res-rob@horisoft.com', ROL_RESIDENTE, persona=persona)
        self.vigilante = crear_usuario_con_rol('vig-rob@horisoft.com', ROL_VIGILANTE)
        self.ahora = timezone.localtime().replace(hour=10, minute=0, second=0, microsecond=0)

    def generar(self, desde, hasta=None):
        return crear_autorizacion_visita(
            residencia=self.residencia, usuario=self.residente, nombre_visitante='Visita Robustez',
            documento='DOC-ROB', placa='', valido_desde=desde,
            valido_hasta=hasta or self.ahora + timedelta(hours=2), ahora=self.ahora,
        )

    def validar(self, token, momento=None):
        self.client.force_login(self.vigilante)
        with patch('seguridad.services.timezone.now', return_value=momento or self.ahora):
            return self.client.post(
                reverse('seguridad:validar_qr'),
                {'propiedad': self.propiedad.pk, 'token': token}, follow=True,
            )

    def test_codigo_generado_desde_ahora_sirve_de_inmediato(self):
        autorizacion = self.generar(self.ahora - timedelta(minutes=1))
        self.assertContains(self.validar(autorizacion.token), 'Ingreso autorizado')

    def test_inicio_muy_en_el_pasado_se_rechaza_al_generar(self):
        with self.assertRaises(ValidationError):
            self.generar(self.ahora - timedelta(minutes=10))

    def test_el_lector_puede_entregar_el_codigo_sucio_o_dentro_de_una_url(self):
        from .services import normalizar_token

        autorizacion = self.generar(self.ahora)
        token = autorizacion.token
        self.assertEqual(normalizar_token(f'  {token}\n'), token)
        self.assertEqual(normalizar_token(f'"{token}"'), token)
        self.assertEqual(normalizar_token(token[:8] + '\u200b' + token[8:]), token)
        self.assertEqual(normalizar_token(f'https://horisoft.example/visitas/validar/{token}'), token)
        self.assertContains(self.validar(f'https://horisoft.example/validar?token={token}'), 'Ingreso autorizado')

    def test_los_rechazos_explican_el_motivo(self):
        futura = self.generar(self.ahora + timedelta(minutes=30), self.ahora + timedelta(hours=2))
        respuesta = self.validar(futura.token)
        self.assertContains(respuesta, 'Aún no está vigente')
        self.assertContains(respuesta, 'es válido desde')
        respuesta = self.validar('A' * 43)
        self.assertContains(respuesta, 'no corresponde a ninguna autorización')
        self.assertContains(respuesta, '43 caracteres')
