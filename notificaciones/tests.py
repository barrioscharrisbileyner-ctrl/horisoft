from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from auditoria.models import AuditEvent
from residentes.models import Persona, PropiedadHorizontal, Residencia, UnidadResidencial
from usuarios.models import ROL_ADMINISTRADOR, ROL_RESIDENTE
from usuarios.testing import crear_usuario_con_rol

from .models import Notificacion
from .services import crear_notificacion, notificar_residentes


class NotificacionesTests(TestCase):
    def setUp(self):
        self.admin = crear_usuario_con_rol('admin-avisos@horisoft.com', ROL_ADMINISTRADOR)
        self.propiedad = PropiedadHorizontal.objects.get()
        persona = Persona.objects.create(numero_documento='NOTIF-1', nombre='Residente avisos')
        unidad = UnidadResidencial.objects.create(
            numero_unidad='NOTIF-1', propiedad_horizontal=self.propiedad,
        )
        self.residencia = Residencia.objects.create(persona=persona, unidad=unidad)
        self.residente = crear_usuario_con_rol(
            'residente-avisos@horisoft.com', ROL_RESIDENTE, persona=persona,
        )

    def test_usuario_ve_solo_sus_avisos_y_puede_marcar_como_leidos(self):
        aviso = crear_notificacion(
            usuario=self.residente,
            propiedad_horizontal=self.propiedad,
            tipo=Notificacion.TIPO_PAGO_RECHAZADO,
            mensaje='El pago fue rechazado. Motivo: falta el soporte.',
            enlace='/financiera/mis-cuentas/',
        )
        otro_usuario = crear_usuario_con_rol('otro-aviso@horisoft.com', ROL_ADMINISTRADOR)
        ajeno = crear_notificacion(
            usuario=otro_usuario,
            propiedad_horizontal=self.propiedad,
            tipo=Notificacion.TIPO_EMERGENCIA,
            mensaje='Aviso ajeno',
        )

        self.client.force_login(self.residente)
        response = self.client.get(reverse('notificaciones:lista'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, aviso.mensaje)
        self.assertNotContains(response, ajeno.mensaje)
        self.assertEqual(response.context['notificaciones_no_leidas'], 1)

        response = self.client.post(reverse('notificaciones:leer', args=[aviso.pk]), follow=True)
        self.assertEqual(response.status_code, 200)
        aviso.refresh_from_db()
        self.assertTrue(aviso.leida)
        self.assertEqual(response.context['notificaciones_no_leidas'], 0)
        self.assertTrue(AuditEvent.objects.filter(
            actor=self.residente,
            path=reverse('notificaciones:leer', args=[aviso.pk]),
            method='POST',
        ).exists())

    def test_usuario_no_puede_leer_aviso_ajeno_ni_de_otra_copropiedad(self):
        otra_propiedad = PropiedadHorizontal.objects.create(nombre='Otra PH avisos')
        ajeno = crear_notificacion(
            usuario=self.admin,
            propiedad_horizontal=otra_propiedad,
            tipo=Notificacion.TIPO_EMERGENCIA,
            mensaje='Aviso privado',
        )
        self.client.force_login(self.residente)
        response = self.client.post(reverse('notificaciones:leer', args=[ajeno.pk]))
        self.assertEqual(response.status_code, 404)
        ajeno.refresh_from_db()
        self.assertFalse(ajeno.leida)

    def test_notificar_residentes_se_aisla_por_copropiedad(self):
        otra_propiedad = PropiedadHorizontal.objects.create(nombre='Otra PH')
        otra_persona = Persona.objects.create(numero_documento='NOTIF-2', nombre='Residente otra PH')
        otra_unidad = UnidadResidencial.objects.create(
            numero_unidad='NOTIF-2', propiedad_horizontal=otra_propiedad,
        )
        Residencia.objects.create(persona=otra_persona, unidad=otra_unidad)
        otro_residente = crear_usuario_con_rol(
            'residente-otra-ph@horisoft.com', ROL_RESIDENTE, persona=otra_persona,
        )

        resultados = notificar_residentes(
            self.propiedad,
            tipo=Notificacion.TIPO_EMERGENCIA,
            mensaje='Alerta de emergencia',
            enlace='/comunicaciones/',
        )
        self.assertEqual([notificacion.usuario_id for notificacion in resultados], [self.residente.pk])
        self.assertFalse(Notificacion.objects.filter(usuario=otro_residente).exists())

    def test_rechaza_enlaces_externos(self):
        with self.assertRaisesMessage(ValidationError, 'ruta interna'):
            crear_notificacion(
                usuario=self.residente,
                propiedad_horizontal=self.propiedad,
                tipo=Notificacion.TIPO_EMERGENCIA,
                mensaje='Alerta',
                enlace='https://example.com',
            )
