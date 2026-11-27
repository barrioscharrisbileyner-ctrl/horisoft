from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from auditoria.models import AuditEvent
from residentes.models import Persona, PropiedadHorizontal, Residencia, UnidadResidencial
from notificaciones.models import Notificacion
from usuarios.models import (
    ROL_ADMINISTRADOR,
    ROL_ADMINISTRATIVO,
    ROL_PROVEEDOR,
    ROL_RESIDENTE,
    ROL_VIGILANTE,
)
from usuarios.testing import crear_usuario_con_rol

from .models import Comunicado
from .services import archivar_comunicado, crear_comunicado


class ComunicacionesTests(TestCase):
    def setUp(self):
        self.admin = crear_usuario_con_rol('admin-comunicaciones@horisoft.com', ROL_ADMINISTRADOR)
        ph = PropiedadHorizontal.objects.get()
        self.propiedad = ph
        persona = Persona.objects.create(numero_documento='COM-RES', nombre='Residente Comunicaciones')
        unidad = UnidadResidencial.objects.create(numero_unidad='COM-1', propiedad_horizontal=ph)
        Residencia.objects.create(persona=persona, unidad=unidad)
        self.residente = crear_usuario_con_rol(
            'residente-comunicaciones@horisoft.com', ROL_RESIDENTE, persona=persona,
        )

    def test_com_01_crear_comunicado_con_destinatario_valido(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse('comunicaciones:crear'),
            {
                'titulo': 'Aviso de mantenimiento',
                'contenido': 'Se realizará mantenimiento del ascensor a las 10:00.',
                'tipo': Comunicado.TIPO_OTRO,
                'dirigido_a': Comunicado.DIRIGIDO_A_RESIDENTES,
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Comunicado.objects.filter(titulo='Aviso de mantenimiento').exists())

    def test_publicar_emergencia_avisa_a_residentes_solo_de_su_copropiedad(self):
        otra_propiedad = PropiedadHorizontal.objects.create(nombre='Otra PH comunicados')
        otra_persona = Persona.objects.create(numero_documento='COM-OTRA', nombre='Otra residente')
        otra_unidad = UnidadResidencial.objects.create(
            numero_unidad='COM-OTRA', propiedad_horizontal=otra_propiedad,
        )
        Residencia.objects.create(persona=otra_persona, unidad=otra_unidad)
        otro_residente = crear_usuario_con_rol(
            'otra-residente-comunicaciones@horisoft.com', ROL_RESIDENTE, persona=otra_persona,
        )

        self.client.force_login(self.admin)
        respuesta = self.client.post(
            reverse('comunicaciones:crear'),
            {
                'titulo': 'Cierre por emergencia',
                'contenido': 'Evacuar por la salida principal.',
                'tipo': Comunicado.TIPO_EMERGENCIA,
                'dirigido_a': Comunicado.DIRIGIDO_A_RESIDENTES,
            },
            follow=True,
        )
        self.assertEqual(respuesta.status_code, 200)
        comunicado = Comunicado.objects.get(titulo='Cierre por emergencia')

        aviso = Notificacion.objects.get(usuario=self.residente)
        self.assertEqual(aviso.tipo, Notificacion.TIPO_EMERGENCIA)
        self.assertIn(comunicado.titulo, aviso.mensaje)
        self.assertFalse(Notificacion.objects.filter(usuario=otro_residente).exists())
        self.assertTrue(AuditEvent.objects.filter(
            actor=self.admin,
            path=reverse('comunicaciones:crear'),
            method='POST',
        ).exists())

    def test_com_02_destinatario_invalido_rechazado(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse('comunicaciones:crear'),
            {
                'titulo': 'Comunicado inválido',
                'contenido': 'Esto no debe guardarse.',
                'dirigido_a': 'Clientes',
            },
        )
        self.assertContains(response, 'dirigido_a')

    def test_com_03_archivar_duplicado_rechaza(self):
        comunicado = crear_comunicado(
            titulo='Publicación de prueba',
            contenido='Texto de prueba',
            dirigido_a=Comunicado.DIRIGIDO_A_TODOS,
            autor=self.admin,
            propiedad_horizontal=self.propiedad,
        )
        archivar_comunicado(comunicado)
        with self.assertRaisesMessage(ValueError, 'ya está archivado'):
            archivar_comunicado(comunicado)

    def test_com_04_publicacion_se_muestra_a_todos_los_roles_operativos(self):
        Comunicado.objects.create(
            titulo='Para todos',
            contenido='Mensaje de todos',
            dirigido_a=Comunicado.DIRIGIDO_A_TODOS,
            autor=self.admin,
            propiedad_horizontal=self.propiedad,
        )
        Comunicado.objects.create(
            titulo='Solo residentes',
            contenido='Mensaje para residentes',
            dirigido_a=Comunicado.DIRIGIDO_A_RESIDENTES,
            autor=self.admin,
            propiedad_horizontal=PropiedadHorizontal.objects.get(),
        )
        Comunicado.objects.create(
            titulo='Solo vigilantes',
            contenido='Mensaje para vigilantes',
            dirigido_a=Comunicado.DIRIGIDO_A_VIGILANTES,
            autor=self.admin,
            propiedad_horizontal=PropiedadHorizontal.objects.get(),
        )

        self.client.force_login(self.residente)
        response = self.client.get(reverse('comunicaciones:comunicados'))
        self.assertContains(response, 'Para todos')
        self.assertContains(response, 'Solo residentes')
        self.assertContains(response, 'Solo vigilantes')

    def test_com_05_menu_y_lista_disponibles_para_todos_los_roles(self):
        for indice, rol in enumerate((
            ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_RESIDENTE, ROL_VIGILANTE, ROL_PROVEEDOR,
        )):
            usuario = crear_usuario_con_rol(f'com-{indice}@horisoft.com', rol)
            self.client.force_login(usuario)
            response = self.client.get(reverse('comunicaciones:comunicados'))
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, reverse('comunicaciones:comunicados'))

    def test_com_06_comunicado_publicado_aislado_por_copropiedad_y_banner_urgente(self):
        otra_ph = PropiedadHorizontal.objects.create(nombre='Otra copropiedad')
        urgente = Comunicado.objects.create(
            titulo='Alerta de prueba',
            contenido='Aviso urgente',
            tipo=Comunicado.TIPO_EMERGENCIA,
            dirigido_a=Comunicado.DIRIGIDO_A_TODOS,
            autor=self.admin,
            propiedad_horizontal=self.propiedad,
        )
        ajeno = Comunicado.objects.create(
            titulo='Comunicado de otra copropiedad',
            contenido='No se debe mostrar',
            dirigido_a=Comunicado.DIRIGIDO_A_TODOS,
            autor=self.admin,
            propiedad_horizontal=otra_ph,
        )
        self.client.force_login(self.residente)
        inicio = self.client.get(reverse('usuarios:inicio'), follow=True)
        self.assertContains(inicio, urgente.titulo)
        self.assertNotContains(inicio, ajeno.titulo)
        listado = self.client.get(reverse('comunicaciones:comunicados'))
        self.assertContains(listado, urgente.titulo)
        self.assertNotContains(listado, ajeno.titulo)

    def test_com_07_edicion_protegida_por_copropiedad(self):
        comunicado = crear_comunicado(
            titulo='Comunicado propio',
            contenido='Texto',
            dirigido_a=Comunicado.DIRIGIDO_A_TODOS,
            autor=self.admin,
            propiedad_horizontal=PropiedadHorizontal.objects.get(),
        )
        self.client.force_login(self.residente)
        response = self.client.get(reverse('comunicaciones:editar', args=[comunicado.pk]))
        self.assertEqual(response.status_code, 403)

    def test_com_08_administrador_puede_editar_comunicado(self):
        comunicado = crear_comunicado(
            titulo='Comunicado anterior',
            contenido='Texto anterior',
            dirigido_a=Comunicado.DIRIGIDO_A_TODOS,
            autor=self.admin,
            propiedad_horizontal=self.propiedad,
        )
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse('comunicaciones:editar', args=[comunicado.pk]),
            {
                'titulo': 'Comunicado actualizado',
                'contenido': 'Texto actualizado',
                'tipo': Comunicado.TIPO_FUMIGACION,
                'dirigido_a': Comunicado.DIRIGIDO_A_TODOS,
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        comunicado.refresh_from_db()
        self.assertEqual(comunicado.titulo, 'Comunicado actualizado')
        self.assertEqual(comunicado.tipo, Comunicado.TIPO_FUMIGACION)

    def test_com_09_vigencia_expirada_no_se_muestra_al_residente(self):
        Comunicado.objects.create(
            titulo='Comunicado vencido',
            contenido='Ya no debe aparecer.',
            dirigido_a=Comunicado.DIRIGIDO_A_TODOS,
            autor=self.admin,
            propiedad_horizontal=PropiedadHorizontal.objects.get(),
            vigencia_hasta=timezone.localdate() - timedelta(days=1),
        )
        self.client.force_login(self.residente)
        response = self.client.get(reverse('comunicaciones:comunicados'))
        self.assertNotContains(response, 'Comunicado vencido')

    def test_lista_comunicados_paginada(self):
        ph = PropiedadHorizontal.objects.get()
        for indice in range(21):
            crear_comunicado(
                titulo=f'Comunicado {indice}',
                contenido='Mensaje de prueba',
                dirigido_a=Comunicado.DIRIGIDO_A_TODOS,
                autor=self.admin,
                propiedad_horizontal=ph,
            )
        self.client.force_login(self.admin)

        response = self.client.get(reverse('comunicaciones:comunicados'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['comunicados']), 20)
        self.assertTrue(response.context['pagina'].has_next())
        self.assertContains(response, '?page=2')
