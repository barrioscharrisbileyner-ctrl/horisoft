"""
Pruebas del módulo Zonas Comunes y Reservas (CP-20 a CP-29).

Ejecutar:  python manage.py test reservas

Las fechas se calculan a partir de "hoy" (no se escriben fijas): una fecha fija
termina quedando en el pasado y hace fallar la prueba con el tiempo (ya pasó
con el prototipo Express: ver Bitácora de No Conformidad del plan de pruebas).
"""
from datetime import date, datetime, time, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier, Thread
from unittest import skipUnless
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import close_old_connections, connection
from django.test import Client, TestCase, TransactionTestCase
from django.test.utils import override_settings
from django.urls import reverse
from django.utils import timezone

from auditoria.models import AuditEvent
from notificaciones.models import Notificacion
from residentes.models import Persona, PropiedadHorizontal, Residencia, UnidadResidencial
from usuarios.models import (ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_RESIDENTE,
                             ROL_VIGILANTE)
from usuarios.testing import crear_usuario_con_rol

from .forms import ReservaForm
from .models import Reserva, ZonaComun


def hoy():
    return timezone.localdate()


def en_dias(n):
    return hoy() + timedelta(days=n)


class BaseReservasTest(TestCase):
    """Datos comunes: una copropiedad, dos residencias (de dos personas) y dos zonas."""

    def setUp(self):
        self.directorio_media = TemporaryDirectory()
        self.addCleanup(self.directorio_media.cleanup)
        configuracion_media = override_settings(
            MEDIA_ROOT=self.directorio_media.name,
            STORAGES={
                'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
                'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
            },
        )
        configuracion_media.enable()
        self.addCleanup(configuracion_media.disable)
        ph = PropiedadHorizontal.objects.create(id_ph=1, nombre='Conjunto Prueba')
        u101 = UnidadResidencial.objects.create(numero_unidad='101', tipo_unidad='Apartamento', propiedad_horizontal=ph)
        u202 = UnidadResidencial.objects.create(numero_unidad='202', tipo_unidad='Apartamento', propiedad_horizontal=ph)
        self.ana = Persona.objects.create(numero_documento='111', nombre='Ana Pérez')
        self.luis = Persona.objects.create(numero_documento='222', nombre='Luis Gómez')
        self.res_ana = Residencia.objects.create(persona=self.ana, unidad=u101, rol=Residencia.ROL_PROPIETARIO)
        self.res_luis = Residencia.objects.create(persona=self.luis, unidad=u202, rol=Residencia.ROL_PROPIETARIO)

        self.salon = ZonaComun.objects.create(
            nombre='Salón Social', capacidad=50, costo_reserva=80000, propiedad_horizontal=ph,
        )
        self.cancha = ZonaComun.objects.create(
            nombre='Cancha Múltiple', capacidad=20, estado=ZonaComun.ESTADO_MANTENIMIENTO,
            propiedad_horizontal=ph,
        )

        self.admin = crear_usuario_con_rol('admin@horisoft.com', ROL_ADMINISTRADOR)
        self.u_ana = crear_usuario_con_rol('ana@horisoft.com', ROL_RESIDENTE, persona=self.ana)
        self.u_luis = crear_usuario_con_rol('luis@horisoft.com', ROL_RESIDENTE, persona=self.luis)

    def datos(self, **cambios):
        d = {'zona': self.salon.pk, 'residencia': self.res_ana.pk, 'fecha': en_dias(7).isoformat(),
             'hora_inicio': '14:00', 'hora_fin': '16:00', 'observaciones': ''}
        d.update(cambios)
        return d

    def comprobante_pdf(self, nombre='comprobante-reserva.pdf', contenido=b'%PDF-1.4 comprobante'):
        return SimpleUploadedFile(nombre, contenido, content_type='application/pdf')

    def reservar(self, zona=None, residencia=None, dias=7, inicio=time(14, 0), fin=time(16, 0),
                 estado=Reserva.ESTADO_PENDIENTE):
        return Reserva.objects.create(
            zona=zona or self.salon, residencia=residencia or self.res_ana, fecha=en_dias(dias),
            hora_inicio=inicio, hora_fin=fin, estado=estado)


class ReglasDeNegocioTest(BaseReservasTest):

    def form(self, **cambios):
        return ReservaForm(
            data=self.datos(**cambios),
            files={'comprobante': self.comprobante_pdf()},
            usuario=self.admin,
        )

    def test_cp20_reserva_valida_nace_pendiente(self):
        """CP-20: una reserva válida se guarda en estado Pendiente."""
        f = self.form()
        self.assertTrue(f.is_valid(), f.errors)
        reserva = f.save()
        self.assertEqual(reserva.estado, Reserva.ESTADO_PENDIENTE)

    def test_cp21_zona_en_mantenimiento_rechazada(self):
        """CP-21: no se puede reservar una zona que no está Disponible."""
        f = self.form(zona=self.cancha.pk)
        self.assertFalse(f.is_valid())
        self.assertIn('no está disponible', str(f.errors['zona']))

    def test_cp22_fecha_pasada_rechazada_y_hoy_permitido(self):
        """CP-22: no se reserva en el pasado ni en una hora ya transcurrida de hoy."""
        ayer = self.form(fecha=en_dias(-1).isoformat())
        self.assertFalse(ayer.is_valid())
        self.assertIn('fechas pasadas', str(ayer.errors['fecha']))

        ahora = timezone.localtime()
        hora_pasada = (ahora - timedelta(hours=1)).time().replace(microsecond=0)

        # La validación exige que la reserva no empiece en el pasado. Generamos una
        # franja futura que permanezca dentro del mismo día y sin cruzar la medianoche.
        inicio_ideal = ahora + timedelta(minutes=30)
        fin_ideal = ahora + timedelta(minutes=90)
        if inicio_ideal.date() == hoy() and fin_ideal.date() == hoy():
            fecha_valida = hoy().isoformat()
            hora_futura = inicio_ideal.time().replace(microsecond=0)
            hora_fin_valida = fin_ideal.time().replace(microsecond=0)
        else:
            fecha_valida = en_dias(1).isoformat()
            hora_futura = time(8, 0)
            hora_fin_valida = time(9, 0)

        hoy_pasado = self.form(
            fecha=hoy().isoformat(),
            hora_inicio=hora_pasada.strftime('%H:%M'),
            hora_fin=hora_futura.strftime('%H:%M'),
        )
        self.assertFalse(hoy_pasado.is_valid())
        self.assertIn('ya comenzó', str(hoy_pasado.errors['hora_inicio']))

        self.assertTrue(
            self.form(
                fecha=fecha_valida,
                hora_inicio=hora_futura.strftime('%H:%M'),
                hora_fin=hora_fin_valida.strftime('%H:%M'),
            ).is_valid()
        )

    def test_cp33_hora_exacta_actual_rechazada_y_siguiente_minuto_permitido(self):
        """CP-33: el límite exacto se rechaza; una franja futura se permite."""
        fecha = date(2026, 11, 3)
        instante = timezone.make_aware(datetime.combine(fecha, time(14, 30)))
        with patch('reservas.forms.timezone.localdate', return_value=fecha):
            with patch('reservas.forms.timezone.localtime', return_value=instante):
                limite = self.form(
                    fecha=fecha.isoformat(),
                    hora_inicio='14:30',
                    hora_fin='15:00',
                )
                self.assertFalse(limite.is_valid())
                self.assertIn('ya comenzó', str(limite.errors['hora_inicio']))

                futuro = self.form(
                    fecha=fecha.isoformat(),
                    hora_inicio='14:31',
                    hora_fin='15:00',
                )
                self.assertTrue(futuro.is_valid(), futuro.errors)

    def test_cp23_hora_fin_debe_ser_posterior(self):
        """CP-23: la hora de fin debe ser posterior a la de inicio."""
        for inicio, fin in (('16:00', '14:00'), ('14:00', '14:00')):
            f = self.form(hora_inicio=inicio, hora_fin=fin)
            self.assertFalse(f.is_valid(), (inicio, fin))
            self.assertIn('posterior', str(f.errors['hora_fin']))

    def test_cp24_cruce_de_horario(self):
        """CP-24: se rechaza un cruce; contiguas y canceladas no cuentan como cruce."""
        self.reservar(inicio=time(14, 0), fin=time(16, 0))

        cruce = self.form(hora_inicio='15:00', hora_fin='17:00')
        self.assertFalse(cruce.is_valid())
        self.assertIn('Ya existe una reserva activa', str(cruce.non_field_errors()))

        self.assertTrue(self.form(hora_inicio='16:00', hora_fin='18:00').is_valid())   # contigua después
        self.assertTrue(self.form(hora_inicio='12:00', hora_fin='14:00').is_valid())   # contigua antes
        otra_zona = ZonaComun.objects.create(
            nombre='Piscina', capacidad=30,
            propiedad_horizontal=self.salon.propiedad_horizontal,
        )
        self.assertTrue(self.form(zona=otra_zona.pk, hora_inicio='15:00', hora_fin='17:00').is_valid())

        Reserva.objects.update(estado=Reserva.ESTADO_CANCELADA)      # una cancelada libera el horario
        self.assertTrue(self.form(hora_inicio='15:00', hora_fin='17:00').is_valid())

    def test_cp25_un_residente_solo_reserva_a_nombre_de_sus_residencias(self):
        """CP-25: un Residente no puede reservar con la residencia de otra persona."""
        propio = ReservaForm(
            data=self.datos(residencia=self.res_ana.pk),
            files={'comprobante': self.comprobante_pdf()},
            usuario=self.u_ana,
        )
        self.assertTrue(propio.is_valid(), propio.errors)
        ajeno = ReservaForm(
            data=self.datos(residencia=self.res_luis.pk),
            files={'comprobante': self.comprobante_pdf()},
            usuario=self.u_ana,
        )
        self.assertFalse(ajeno.is_valid())
        self.assertIn('residencia', ajeno.errors)


class VistasYRolesTest(BaseReservasTest):

    def test_cp26_residente_ve_solo_sus_reservas(self):
        """CP-26: la lista de reservas de un Residente solo incluye las suyas."""
        mia = self.reservar(residencia=self.res_ana, dias=3)
        ajena = self.reservar(residencia=self.res_luis, dias=4)
        self.client.force_login(self.u_ana)
        r = self.client.get(reverse('reservas:lista'))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(list(r.context['reservas']), [mia])
        self.assertNotIn(ajena, r.context['reservas'])

        self.client.force_login(self.admin)   # el administrador ve todas
        self.assertEqual(len(self.client.get(reverse('reservas:lista')).context['reservas']), 2)

    def test_cp27_residente_crea_y_cancela_solo_las_suyas(self):
        """CP-27: un Residente crea su reserva y la cancela; no puede tocar la de otro."""
        self.client.force_login(self.u_ana)
        datos = self.datos()
        datos['comprobante'] = self.comprobante_pdf()
        r = self.client.post(reverse('reservas:crear'), datos)
        self.assertRedirects(r, reverse('reservas:lista'))
        mia = Reserva.objects.get(residencia=self.res_ana)

        ajena = self.reservar(residencia=self.res_luis, dias=9)
        r = self.client.post(reverse('reservas:estado', args=[ajena.pk]), {'estado': 'Cancelada'})
        self.assertEqual(r.status_code, 404)
        ajena.refresh_from_db()
        self.assertEqual(ajena.estado, Reserva.ESTADO_PENDIENTE)

        # un Residente no confirma (eso es del personal administrativo)...
        r = self.client.post(reverse('reservas:estado', args=[mia.pk]), {'estado': 'Confirmada'})
        self.assertEqual(r.status_code, 403)
        # ...pero sí cancela la suya
        self.client.post(reverse('reservas:estado', args=[mia.pk]), {'estado': 'Cancelada'})
        mia.refresh_from_db()
        self.assertEqual(mia.estado, Reserva.ESTADO_CANCELADA)

    def test_cp28_matriz_de_roles_en_reservas_y_zonas(self):
        """CP-28: Administrativo confirma; Vigilante solo consulta; Residente no gestiona zonas."""
        reserva = self.reservar()

        administrativo = crear_usuario_con_rol('adm@horisoft.com', ROL_ADMINISTRATIVO)
        self.client.force_login(administrativo)
        self.client.post(reverse('reservas:estado', args=[reserva.pk]), {'estado': 'Confirmada'})
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado, Reserva.ESTADO_CONFIRMADA)
        self.assertEqual(self.client.get(reverse('reservas:zona_crear')).status_code, 200)
        self.assertEqual(self.client.get(reverse('reservas:editar', args=[reserva.pk])).status_code, 200)

        vigilante = crear_usuario_con_rol('vig@horisoft.com', ROL_VIGILANTE)
        self.client.force_login(vigilante)
        self.assertEqual(self.client.get(reverse('reservas:lista')).status_code, 200)
        self.assertEqual(self.client.get(reverse('reservas:zonas')).status_code, 200)
        self.assertEqual(self.client.get(reverse('reservas:crear')).status_code, 403)

        self.client.force_login(self.u_ana)   # Residente
        self.assertEqual(self.client.get(reverse('reservas:zona_crear')).status_code, 403)
        self.assertEqual(self.client.get(reverse('reservas:editar', args=[reserva.pk])).status_code, 403)

        self.client.logout()                  # sin sesión
        url = reverse('reservas:lista')
        self.assertRedirects(self.client.get(url), f"{reverse('usuarios:login')}?next={url}")

    def test_cp29_no_se_borra_lo_que_tiene_reservas(self):
        """CP-29: zonas y residencias con reservas quedan protegidas (mensaje, sin error 500)."""
        self.reservar()
        self.client.force_login(self.admin)

        r = self.client.post(reverse('reservas:zona_eliminar', args=[self.salon.pk]), follow=True)
        self.assertTrue(ZonaComun.objects.filter(pk=self.salon.pk).exists())
        self.assertContains(r, 'tiene reservas')

        r = self.client.post(reverse('residentes:persona_eliminar', args=[self.ana.pk]), follow=True)
        self.assertTrue(Persona.objects.filter(pk=self.ana.pk).exists())
        self.assertContains(r, 'tiene reservas asociadas')

        # Una zona sin reservas sí se puede eliminar
        self.client.post(reverse('reservas:zona_eliminar', args=[self.cancha.pk]))
        self.assertFalse(ZonaComun.objects.filter(pk=self.cancha.pk).exists())


class PagosYDisponibilidadTest(BaseReservasTest):

    def crear_reserva_pagada(self, cliente=None, **cambios):
        cliente = cliente or self.client
        datos = self.datos(**cambios)
        datos['comprobante'] = self.comprobante_pdf()
        return cliente.post(reverse('reservas:crear'), datos)

    def test_reserva_pagada_se_aparta_con_comprobante_y_valor_snapshot(self):
        self.client.force_login(self.u_ana)
        respuesta = self.crear_reserva_pagada()
        self.assertRedirects(respuesta, reverse('reservas:lista'))
        reserva = Reserva.objects.get(residencia=self.res_ana)
        self.assertEqual(reserva.estado, Reserva.ESTADO_PENDIENTE)
        self.assertEqual(reserva.estado_pago, Reserva.PAGO_POR_VERIFICAR)
        self.assertEqual(reserva.valor_a_pagar, self.salon.costo_reserva)
        self.assertTrue(reserva.comprobante.name.startswith('comprobantes/reservas/'))
        self.assertTrue(Path(self.directorio_media.name, reserva.comprobante.name).is_file())
        self.assertContains(self.client.get(reverse('reservas:lista')), 'Por verificar')
        audit = AuditEvent.objects.get(
            path=reverse('reservas:crear'),
            method='POST',
        )
        self.assertEqual(audit.actor, self.u_ana)
        self.assertEqual(audit.status_code, 302)

    def test_reserva_gratuita_no_requiere_comprobante(self):
        zona_gratuita = ZonaComun.objects.create(
            nombre='Jardín gratuito',
            capacidad=15,
            costo_reserva=0,
            propiedad_horizontal=self.salon.propiedad_horizontal,
        )
        self.client.force_login(self.u_ana)
        respuesta = self.client.post(
            reverse('reservas:crear'),
            self.datos(zona=zona_gratuita.pk),
        )
        self.assertRedirects(respuesta, reverse('reservas:lista'))
        reserva = Reserva.objects.get(zona=zona_gratuita)
        self.assertEqual(reserva.valor_a_pagar, 0)
        self.assertEqual(reserva.estado_pago, Reserva.PAGO_NO_APLICA)
        self.assertFalse(reserva.comprobante)

    def test_reserva_de_pago_requiere_comprobante_y_valida_extension_firma_y_tamano(self):
        self.client.force_login(self.u_ana)
        sin_archivo = self.client.post(reverse('reservas:crear'), self.datos())
        self.assertContains(sin_archivo, 'Adjunta un comprobante')
        archivos_invalidos = [
            SimpleUploadedFile('comprobante.txt', b'%PDF-1.4', content_type='text/plain'),
            self.comprobante_pdf('firma-falsa.pdf', b'no es un PDF'),
            self.comprobante_pdf('grande.pdf', b'%PDF-' + b'x' * (5 * 1024 * 1024)),
        ]
        for archivo in archivos_invalidos:
            datos = self.datos()
            datos['comprobante'] = archivo
            respuesta = self.client.post(reverse('reservas:crear'), datos)
            self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(Reserva.objects.exists())

    def test_administrador_verifica_reserva_y_confirma_en_una_sola_operacion(self):
        self.client.force_login(self.u_ana)
        self.crear_reserva_pagada()
        reserva = Reserva.objects.get(residencia=self.res_ana)
        self.client.force_login(self.admin)
        cola = self.client.get(reverse('reservas:pagos_verificar'))
        self.assertContains(cola, 'Verificar')
        respuesta = self.client.post(reverse('reservas:pago_verificar', args=[reserva.pk]))
        self.assertRedirects(respuesta, reverse('reservas:pagos_verificar'))
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_pago, Reserva.PAGO_VERIFICADO)
        self.assertEqual(reserva.estado, Reserva.ESTADO_CONFIRMADA)
        self.assertEqual(reserva.verificado_por, self.admin)
        self.assertIsNotNone(reserva.fecha_verificacion)
        aviso = Notificacion.objects.get(usuario=self.u_ana)
        self.assertEqual(aviso.tipo, Notificacion.TIPO_RESERVA_VERIFICADA)
        self.assertIn('fue verificado', aviso.mensaje)
        audit = AuditEvent.objects.get(
            path=reverse('reservas:pago_verificar', args=[reserva.pk]),
            method='POST',
        )
        self.assertEqual(audit.actor, self.admin)

    def test_rechazar_reserva_exige_motivo_y_libera_el_horario(self):
        self.client.force_login(self.u_ana)
        self.crear_reserva_pagada()
        reserva = Reserva.objects.get(residencia=self.res_ana)
        self.client.force_login(self.admin)
        self.client.post(reverse('reservas:pago_rechazar', args=[reserva.pk]), {'motivo': '  '})
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_pago, Reserva.PAGO_POR_VERIFICAR)
        respuesta = self.client.post(
            reverse('reservas:pago_rechazar', args=[reserva.pk]),
            {'motivo': 'El comprobante no corresponde al valor.'},
        )
        self.assertRedirects(respuesta, reverse('reservas:pagos_verificar'))
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado, Reserva.ESTADO_CANCELADA)
        self.assertEqual(reserva.estado_pago, Reserva.PAGO_RECHAZADO)
        self.assertEqual(reserva.motivo_rechazo, 'El comprobante no corresponde al valor.')
        aviso = Notificacion.objects.get(usuario=self.u_ana)
        self.assertEqual(aviso.tipo, Notificacion.TIPO_RESERVA_RECHAZADA)
        self.assertIn('El comprobante no corresponde al valor.', aviso.mensaje)
        disponibilidad = self.client.get(
            reverse('reservas:disponibilidad'),
            {
                'zona': self.salon.pk,
                'fecha': reserva.fecha.isoformat(),
                'hora_inicio': reserva.hora_inicio.strftime('%H:%M'),
                'hora_fin': reserva.hora_fin.strftime('%H:%M'),
            },
        )
        self.assertEqual(disponibilidad.json()['estado'], 'Libre')

    def test_disponibilidad_json_solo_expone_estado_y_horarios(self):
        reserva = self.reservar()
        self.client.force_login(self.u_ana)
        url = reverse('reservas:disponibilidad')
        respuesta = self.client.get(
            url,
            {
                'zona': self.salon.pk,
                'fecha': reserva.fecha.isoformat(),
                'hora_inicio': '14:30',
                'hora_fin': '15:30',
            },
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json()['estado'], 'Ocupado')
        self.assertEqual(
            respuesta.json()['intervalos'],
            [{'hora_inicio': '14:00', 'hora_fin': '16:00', 'estado': 'Ocupado'}],
        )
        self.assertNotIn('persona', respuesta.json())
        self.assertNotIn('residencia', respuesta.json())
        libre = self.client.get(url, {
            'zona': self.salon.pk,
            'fecha': reserva.fecha.isoformat(),
            'hora_inicio': '16:00',
            'hora_fin': '17:00',
        })
        self.assertEqual(libre.json()['estado'], 'Libre')

    def test_residente_no_accede_a_cola_o_comprobante_ajenos(self):
        self.client.force_login(self.u_ana)
        self.assertEqual(self.client.get(reverse('reservas:pagos_verificar')).status_code, 403)
        reserva_ajena = self.reservar(residencia=self.res_luis)
        self.assertEqual(
            self.client.get(reverse('reservas:comprobante', args=[reserva_ajena.pk])).status_code,
            404,
        )

    def test_administrador_no_ve_reservas_de_otra_copropiedad_en_la_cola(self):
        otra_ph = PropiedadHorizontal.objects.create(nombre='Otra propiedad de reservas')
        otra_unidad = UnidadResidencial.objects.create(numero_unidad='301', propiedad_horizontal=otra_ph)
        otra_persona = Persona.objects.create(numero_documento='OTRA-RES', nombre='Otra residencia')
        otra_residencia = Residencia.objects.create(persona=otra_persona, unidad=otra_unidad)
        otra_zona = ZonaComun.objects.create(
            nombre='Salón ajeno', capacidad=10, costo_reserva=10000, propiedad_horizontal=otra_ph,
        )
        reserva = Reserva.objects.create(
            zona=otra_zona,
            residencia=otra_residencia,
            fecha=en_dias(4),
            hora_inicio=time(10, 0),
            hora_fin=time(11, 0),
            comprobante=self.comprobante_pdf(),
            valor_a_pagar=10000,
            estado_pago=Reserva.PAGO_POR_VERIFICAR,
        )
        self.client.force_login(self.admin)
        self.assertNotContains(self.client.get(reverse('reservas:pagos_verificar')), 'Salón ajeno')
        self.assertEqual(
            self.client.get(reverse('reservas:comprobante', args=[reserva.pk])).status_code,
            404,
        )


@skipUnless(
    connection.vendor == 'mysql',
    'Esta prueba requiere MySQL: SQLite no implementa select_for_update.',
)
class ReservaConcurrenteTest(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        self.directorio_media = TemporaryDirectory()
        self.addCleanup(self.directorio_media.cleanup)
        configuracion_media = override_settings(
            MEDIA_ROOT=self.directorio_media.name,
            STORAGES={
                'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
                'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
            },
        )
        configuracion_media.enable()
        self.addCleanup(configuracion_media.disable)
        propiedad = PropiedadHorizontal.objects.create(nombre='Copropiedad concurrente')
        unidad = UnidadResidencial.objects.create(numero_unidad='101', propiedad_horizontal=propiedad)
        persona = Persona.objects.create(numero_documento='CONC-1', nombre='Residente concurrente')
        self.residencia = Residencia.objects.create(persona=persona, unidad=unidad)
        self.zona = ZonaComun.objects.create(
            nombre='Zona concurrente',
            capacidad=10,
            costo_reserva=0,
            propiedad_horizontal=propiedad,
        )
        self.usuario = crear_usuario_con_rol('concurrente@horisoft.com', ROL_RESIDENTE, persona=persona)

    def test_dos_solicitudes_simultaneas_al_mismo_horario_solo_crean_una_reserva(self):
        barrera = Barrier(3)
        resultados = []
        errores = []
        datos = {
            'zona': self.zona.pk,
            'residencia': self.residencia.pk,
            'fecha': en_dias(5).isoformat(),
            'hora_inicio': '12:00',
            'hora_fin': '13:00',
            'observaciones': '',
        }
        clientes = [Client(), Client()]
        for cliente in clientes:
            cliente.force_login(self.usuario)

        def crear(cliente):
            close_old_connections()
            try:
                barrera.wait(timeout=10)
                respuesta = cliente.post(reverse('reservas:crear'), datos)
                resultados.append(respuesta.status_code)
            except Exception as error:
                errores.append(error)
            finally:
                close_old_connections()

        hilos = [Thread(target=crear, args=(cliente,)) for cliente in clientes]
        for hilo in hilos:
            hilo.start()
        barrera.wait(timeout=10)
        for hilo in hilos:
            hilo.join(timeout=20)

        self.assertFalse(any(hilo.is_alive() for hilo in hilos))
        self.assertEqual(errores, [])
        self.assertCountEqual(resultados, [200, 302])
        self.assertEqual(
            Reserva.objects.filter(zona=self.zona, fecha=datos['fecha']).count(),
            1,
        )
