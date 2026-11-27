from tempfile import TemporaryDirectory

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from residentes.models import Persona, PropiedadHorizontal, Residencia, UnidadResidencial
from usuarios.models import ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_RESIDENTE, ROL_VIGILANTE
from usuarios.testing import crear_usuario_con_rol

from .models import ItemInventario, MovimientoInventario
from .services import (
    actualizar_cantidad,
    actualizar_estado,
    cantidades_fuera,
    crear_item,
    registrar_retorno,
    registrar_salida,
)


class InventarioTests(TestCase):
    def setUp(self):
        self.admin = crear_usuario_con_rol('admin-inventario@horisoft.com', ROL_ADMINISTRADOR)
        ph = PropiedadHorizontal.objects.get()
        persona = Persona.objects.create(numero_documento='INV-RES', nombre='Residente Inventario')
        unidad = UnidadResidencial.objects.create(numero_unidad='INV-1', propiedad_horizontal=ph)
        Residencia.objects.create(persona=persona, unidad=unidad)
        self.residente = crear_usuario_con_rol(
            'residente-inventario@horisoft.com', ROL_RESIDENTE, persona=persona,
        )

    def test_inv_01_crear_item_con_cantidad_valida(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse('inventario:crear'),
            {
                'nombre': 'Mesa de reuniones',
                'categoria': 'Mobiliario',
                'cantidad': '4',
                'ubicacion': 'Sala principal',
                'estado': ItemInventario.ESTADO_BUENO,
            },
        )
        errores = response.context['form'].errors if response.context else ''
        self.assertEqual(response.status_code, 302, errores)
        item = ItemInventario.objects.get(nombre='Mesa de reuniones')
        self.assertEqual(item.cantidad_minima, 0)

    def test_inv_02_cantidad_negativa_rechazada(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse('inventario:crear'),
            {
                'nombre': 'Escoba',
                'categoria': 'Limpieza',
                'cantidad': '-1',
                'ubicacion': 'Bodega',
                'estado': ItemInventario.ESTADO_BUENO,
            },
        )
        self.assertContains(response, 'cantidad')

    def test_inv_03_actualizar_cantidad_y_estado(self):
        item = crear_item(
            'Silla', 'Mobiliario', 10, PropiedadHorizontal.objects.get(),
            'Taller', ItemInventario.ESTADO_BUENO,
        )
        actualizar_cantidad(item, 12)
        actualizar_estado(item, ItemInventario.ESTADO_REGULAR)
        item.refresh_from_db()
        self.assertEqual(item.cantidad, 12)
        self.assertEqual(item.estado, ItemInventario.ESTADO_REGULAR)

    def test_inv_04_residente_puede_ver_inventario(self):
        crear_item(
            'Extintor', 'Seguridad', 2, PropiedadHorizontal.objects.get(),
            'Recepción', ItemInventario.ESTADO_BUENO,
        )
        self.client.force_login(self.residente)
        response = self.client.get(reverse('inventario:inventario'))
        self.assertContains(response, 'Extintor')

    def test_lista_inventario_paginada(self):
        ph = PropiedadHorizontal.objects.get()
        for indice in range(21):
            crear_item(
                f'Artículo {indice}',
                'General',
                1,
                ph,
                'Bodega',
                ItemInventario.ESTADO_BUENO,
            )
        self.client.force_login(self.admin)

        response = self.client.get(reverse('inventario:inventario'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['items']), 20)
        self.assertTrue(response.context['pagina'].has_next())
        self.assertContains(response, '?page=2')


class MovimientosInventarioTests(TestCase):
    def setUp(self):
        self.admin = crear_usuario_con_rol('admin-mov@horisoft.com', ROL_ADMINISTRADOR)
        self.administrativo = crear_usuario_con_rol('adm-mov@horisoft.com', ROL_ADMINISTRATIVO)
        self.ph = PropiedadHorizontal.objects.get()
        self.silla = crear_item(
            'Silla plegable', 'Mobiliario', 500, self.ph, 'Bodega central',
            ItemInventario.ESTADO_BUENO,
        )

    def salida(self, cantidad=120, destino='Salón comunal A', usuario=None):
        return registrar_salida(
            self.silla, cantidad, destino, 'Asamblea general', 'Carlos Pérez',
            usuario=usuario or self.admin,
        )

    def test_salida_descuenta_la_ubicacion_base_y_registra_trazabilidad(self):
        movimiento = self.salida()
        self.silla.refresh_from_db()
        self.assertEqual(self.silla.cantidad, 380)
        self.assertEqual(movimiento.tipo, MovimientoInventario.TIPO_SALIDA)
        self.assertEqual((movimiento.cantidad_antes, movimiento.cantidad_despues), (500, 380))
        self.assertEqual(movimiento.ubicacion_origen, 'Bodega central')
        self.assertEqual(movimiento.ubicacion_destino, 'Salón comunal A')
        self.assertTrue(movimiento.numero_documento.startswith('SAL-'))
        self.assertEqual(cantidades_fuera([self.silla.pk])[self.silla.pk], 120)

    def test_salida_rechaza_exceso_destino_igual_y_cantidad_invalida(self):
        with self.assertRaises(ValueError):
            self.salida(cantidad=501)
        with self.assertRaises(ValueError):
            self.salida(destino='bodega CENTRAL')
        with self.assertRaises(ValueError):
            self.salida(cantidad=0)
        self.silla.refresh_from_db()
        self.assertEqual(self.silla.cantidad, 500)
        self.assertFalse(MovimientoInventario.objects.exists())

    def test_retorno_parcial_y_total_vuelve_a_la_ubicacion_inicial(self):
        salida = self.salida()
        retorno = registrar_retorno(salida, 50, 'Carlos Pérez', usuario=self.admin)
        self.silla.refresh_from_db()
        self.assertEqual(self.silla.cantidad, 430)
        self.assertEqual(retorno.ubicacion_destino, 'Bodega central')
        self.assertEqual(retorno.salida_relacionada, salida)
        self.assertTrue(retorno.numero_documento.startswith('ENT-'))
        self.assertEqual(salida.cantidad_pendiente, 70)
        with self.assertRaises(ValueError):
            registrar_retorno(salida, 71, 'Carlos Pérez', usuario=self.admin)
        registrar_retorno(salida, 70, 'Carlos Pérez', usuario=self.admin)
        self.silla.refresh_from_db()
        self.assertEqual(self.silla.cantidad, 500)
        self.assertEqual(cantidades_fuera([self.silla.pk])[self.silla.pk], 0)
        with self.assertRaises(ValueError):
            registrar_retorno(salida, 1, 'Carlos Pérez', usuario=self.admin)

    def test_vistas_de_salida_y_retorno_y_documento_imprimible(self):
        self.client.force_login(self.administrativo)
        respuesta = self.client.post(reverse('inventario:salida', args=[self.silla.pk]), {
            'cantidad': '100', 'ubicacion_destino': 'Salón B', 'motivo': 'Fiesta de fin de año',
            'responsable': 'Luisa Gómez', 'observaciones': '',
        })
        movimiento = MovimientoInventario.objects.get(tipo=MovimientoInventario.TIPO_SALIDA)
        self.assertRedirects(respuesta, reverse('inventario:movimiento', args=[movimiento.pk]))
        documento = self.client.get(reverse('inventario:documento', args=[movimiento.pk]))
        self.assertContains(documento, movimiento.numero_documento)
        self.assertContains(documento, 'Firma')
        self.assertContains(documento, 'Salón B')
        respuesta = self.client.post(reverse('inventario:retorno', args=[movimiento.pk]), {
            'cantidad': '100', 'responsable': 'Luisa Gómez', 'observaciones': 'Todo completo',
        })
        retorno = MovimientoInventario.objects.get(tipo=MovimientoInventario.TIPO_RETORNO)
        self.assertRedirects(respuesta, reverse('inventario:movimiento', args=[retorno.pk]))
        self.assertContains(
            self.client.get(reverse('inventario:documento', args=[retorno.pk])),
            'Documento de entrada',
        )

    def test_adjuntar_y_descargar_documento_firmado(self):
        movimiento = self.salida()
        with TemporaryDirectory() as carpeta, override_settings(MEDIA_ROOT=carpeta):
            self.client.force_login(self.administrativo)
            url = reverse('inventario:adjuntar', args=[movimiento.pk])
            self.client.post(url, {'documento': SimpleUploadedFile(
                'firmado.txt', b'no es un pdf', content_type='text/plain')})
            movimiento.refresh_from_db()
            self.assertFalse(movimiento.documento_firmado)
            self.client.post(url, {'documento': SimpleUploadedFile(
                'falso.pdf', b'esto no es pdf', content_type='application/pdf')})
            movimiento.refresh_from_db()
            self.assertFalse(movimiento.documento_firmado)
            self.client.post(url, {'documento': SimpleUploadedFile(
                'firmado.pdf', b'%PDF-1.4 firmado', content_type='application/pdf')})
            movimiento.refresh_from_db()
            self.assertTrue(movimiento.documento_firmado)
            descarga = self.client.get(reverse('inventario:archivo', args=[movimiento.pk]))
            self.assertEqual(descarga.status_code, 200)
            self.assertEqual(descarga['X-Content-Type-Options'], 'nosniff')
            b''.join(descarga.streaming_content)
            # El Administrativo no puede reemplazar un documento ya cargado.
            self.client.post(url, {'documento': SimpleUploadedFile(
                'otro.pdf', b'%PDF-1.4 otro', content_type='application/pdf')})
            self.assertEqual(movimiento.documento_firmado.name, MovimientoInventario.objects.get().documento_firmado.name)

    def test_solo_administrador_corrige_e_ingresa_y_la_correccion_deja_ajuste(self):
        self.client.force_login(self.administrativo)
        self.assertEqual(self.client.get(reverse('inventario:editar', args=[self.silla.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse('inventario:ingreso', args=[self.silla.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse('inventario:cantidad', args=[self.silla.pk]), {
            'cantidad': '1', 'motivo': 'x'}).status_code, 403)
        self.client.force_login(self.admin)
        datos = {
            'nombre': 'Silla plegable blanca', 'categoria': 'Mobiliario', 'cantidad': '490',
            'cantidad_minima': '20', 'ubicacion': 'Bodega central', 'estado': 'Regular',
            'motivo_correccion': '',
        }
        # Cambiar la cantidad sin motivo se rechaza.
        self.client.post(reverse('inventario:editar', args=[self.silla.pk]), datos)
        self.silla.refresh_from_db()
        self.assertEqual(self.silla.cantidad, 500)
        datos['motivo_correccion'] = 'Conteo físico: faltaban 10 sillas'
        respuesta = self.client.post(reverse('inventario:editar', args=[self.silla.pk]), datos)
        self.assertRedirects(respuesta, reverse('inventario:inventario'))
        self.silla.refresh_from_db()
        self.assertEqual((self.silla.nombre, self.silla.cantidad), ('Silla plegable blanca', 490))
        ajuste = MovimientoInventario.objects.get(tipo=MovimientoInventario.TIPO_AJUSTE)
        self.assertEqual((ajuste.cantidad, ajuste.cantidad_antes, ajuste.cantidad_despues), (10, 500, 490))
        self.client.post(reverse('inventario:ingreso', args=[self.silla.pk]), {
            'cantidad': '30', 'motivo': 'Compra de reposición', 'responsable': 'Proveedor X',
            'observaciones': '',
        })
        self.silla.refresh_from_db()
        self.assertEqual(self.silla.cantidad, 520)
        self.assertTrue(MovimientoInventario.objects.filter(tipo=MovimientoInventario.TIPO_INGRESO).exists())

    def test_residente_y_vigilante_no_acceden_a_movimientos_y_otra_copropiedad_da_404(self):
        movimiento = self.salida()
        persona = Persona.objects.create(numero_documento='MOV-RES', nombre='Residente Mov')
        unidad = UnidadResidencial.objects.create(numero_unidad='MOV-1', propiedad_horizontal=self.ph)
        Residencia.objects.create(persona=persona, unidad=unidad)
        residente = crear_usuario_con_rol('res-mov@horisoft.com', ROL_RESIDENTE, persona=persona)
        vigilante = crear_usuario_con_rol('vig-mov@horisoft.com', ROL_VIGILANTE)
        for usuario in (residente, vigilante):
            self.client.force_login(usuario)
            self.assertEqual(self.client.get(reverse('inventario:movimientos')).status_code, 403)
            self.assertEqual(self.client.get(reverse('inventario:documento', args=[movimiento.pk])).status_code, 403)
            self.assertEqual(self.client.get(reverse('inventario:salida', args=[self.silla.pk])).status_code, 403)
        otra = PropiedadHorizontal.objects.create(nombre='Otra copropiedad')
        item_ajeno = crear_item('Mesa ajena', 'Mobiliario', 5, otra, 'Bodega otra', ItemInventario.ESTADO_BUENO)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse('inventario:salida', args=[item_ajeno.pk])).status_code, 404)

    def test_lista_muestra_fuera_y_filtro_de_pendientes(self):
        salida = self.salida()
        self.client.force_login(self.admin)
        lista = self.client.get(reverse('inventario:inventario'))
        item = lista.context['items'][0]
        self.assertEqual((item.cantidad, item.fuera, item.total), (380, 120, 500))
        pendientes = self.client.get(reverse('inventario:movimientos') + '?pendientes=1')
        self.assertContains(pendientes, salida.numero_documento)
        registrar_retorno(salida, 120, 'Carlos Pérez', usuario=self.admin)
        pendientes = self.client.get(reverse('inventario:movimientos') + '?pendientes=1')
        self.assertNotContains(pendientes, salida.numero_documento)
