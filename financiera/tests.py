from datetime import date, timedelta
from pathlib import Path
from threading import Barrier, Thread
from tempfile import TemporaryDirectory
from unittest import skipUnless

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import close_old_connections, connection
from django.test import TestCase, TransactionTestCase
from django.test.utils import override_settings
from django.urls import reverse

from auditoria.models import AuditEvent
from notificaciones.models import Notificacion
from .models import ConvenioPago, CuentaCobro, Multa, Pago, ReportePago
from .models import CorreccionCuentaCobro
from .services import (
    anular_cuenta,
    aprobar_reporte_pago,
    corregir_cuenta,
    crear_cuenta,
    registrar_pago,
)
from residentes.models import Persona, PropiedadHorizontal, Residencia, UnidadResidencial
from usuarios.models import ROL_ADMINISTRADOR, ROL_ADMINISTRATIVO, ROL_RESIDENTE
from usuarios.testing import crear_usuario_con_rol


class FinancieraTests(TestCase):
    def setUp(self):
        ph = PropiedadHorizontal.objects.create(id_ph=1, nombre='Conjunto Financiero')
        unidad = UnidadResidencial.objects.create(numero_unidad='101', tipo_unidad='Apartamento', propiedad_horizontal=ph)
        self.persona = Persona.objects.create(numero_documento='123', nombre='María Finanzas')
        self.residencia = Residencia.objects.create(persona=self.persona, unidad=unidad, rol=Residencia.ROL_PROPIETARIO)
        self.admin = crear_usuario_con_rol('admin-financiera@horisoft.com', ROL_ADMINISTRADOR)
        self.administrativo = crear_usuario_con_rol('adm-financiera@horisoft.com', ROL_ADMINISTRATIVO)
        self.residente = crear_usuario_con_rol('residente-financiera@horisoft.com', ROL_RESIDENTE, persona=self.persona)

    def crear_cuenta(self, valor='100000', concepto='Cuota de prueba'):
        return CuentaCobro.objects.create(
            residencia=self.residencia,
            concepto=concepto,
            valor=valor,
            fecha_vencimiento=date.today() + timedelta(days=5),
        )

    def archivo_pdf(self, nombre='soporte.pdf', contenido=b'%PDF-1.4 soporte'):
        return SimpleUploadedFile(nombre, contenido, content_type='application/pdf')

    def test_fin_01_cuenta_se_crea_con_valor_positivo(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse('financiera:cuenta_crear'),
            {
                'residencia': self.residencia.pk,
                'concepto': 'Cuota de administración',
                'valor': '250000',
                'fecha_vencimiento': (date.today() + timedelta(days=15)).isoformat(),
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(CuentaCobro.objects.filter(concepto='Cuota de administración').exists())

    def test_fin_02_valor_negativo_rechazado(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse('financiera:cuenta_crear'),
            {
                'residencia': self.residencia.pk,
                'concepto': 'Cuenta inválida',
                'valor': '-100',
                'fecha_vencimiento': (date.today() + timedelta(days=10)).isoformat(),
            },
        )
        self.assertContains(response, 'valor')

    def test_fin_03_pago_no_puede_exceder_saldo(self):
        cuenta = CuentaCobro.objects.create(
            residencia=self.residencia,
            concepto='Mantenimiento',
            valor='100000',
            fecha_vencimiento=date.today() + timedelta(days=5),
        )
        self.client.force_login(self.administrativo)
        response = self.client.post(
            reverse('financiera:pago_crear'),
            {
                'cuenta': cuenta.pk,
                'valor_pagado': '250000',
                'metodo_pago': Pago.METODO_TRANSFERENCIA,
            },
        )
        self.assertContains(response, 'saldo')

    def test_fin_04_pago_registra_y_marcan_cuenta_pagada(self):
        cuenta = CuentaCobro.objects.create(
            residencia=self.residencia,
            concepto='Mantenimiento',
            valor='100000',
            fecha_vencimiento=date.today() + timedelta(days=5),
        )
        self.client.force_login(self.administrativo)
        response = self.client.post(
            reverse('financiera:pago_crear'),
            {
                'cuenta': cuenta.pk,
                'valor_pagado': '100000',
                'metodo_pago': Pago.METODO_TRANSFERENCIA,
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        cuenta.refresh_from_db()
        self.assertEqual(cuenta.estado, CuentaCobro.ESTADO_PAGADA)
        self.assertEqual(cuenta.valor_pagado, cuenta.valor)
        self.assertTrue(Pago.objects.filter(cuenta=cuenta).exists())

    def test_fin_06_pagos_parciales_actualizan_el_saldo_solo_una_vez(self):
        cuenta = CuentaCobro.objects.create(
            residencia=self.residencia,
            concepto='Cuota parcial',
            valor='100000',
            fecha_vencimiento=date.today() + timedelta(days=5),
        )
        self.client.force_login(self.administrativo)
        for valor in ('40000', '60000'):
            response = self.client.post(
                reverse('financiera:pago_crear'),
                {
                    'cuenta': cuenta.pk,
                    'valor_pagado': valor,
                    'metodo_pago': Pago.METODO_TRANSFERENCIA,
                },
                follow=True,
            )
            self.assertEqual(response.status_code, 200)

        cuenta.refresh_from_db()
        self.assertEqual(cuenta.valor_pagado, cuenta.valor)
        self.assertEqual(cuenta.estado, CuentaCobro.ESTADO_PAGADA)
        self.assertEqual(Pago.objects.filter(cuenta=cuenta).count(), 2)

    def test_fin_05_residente_solo_ve_sus_cuentas(self):
        otra_persona = Persona.objects.create(numero_documento='456', nombre='Pedro Otro')
        otra_residencia = Residencia.objects.create(persona=otra_persona, unidad=self.residencia.unidad, rol=Residencia.ROL_PROPIETARIO)
        CuentaCobro.objects.create(
            residencia=self.residencia,
            concepto='Mía',
            valor='50000',
            fecha_vencimiento=date.today() + timedelta(days=1),
        )
        CuentaCobro.objects.create(
            residencia=otra_residencia,
            concepto='Ajena',
            valor='90000',
            fecha_vencimiento=date.today() + timedelta(days=2),
        )
        self.client.force_login(self.residente)
        response = self.client.get(reverse('financiera:cuentas'))
        self.assertContains(response, 'Mía')
        self.assertNotContains(response, 'Ajena')

    def test_residente_no_ve_cuentas_de_otra_copropiedad_sin_residencia_activa(self):
        otra_ph = PropiedadHorizontal.objects.create(nombre='Otra copropiedad financiera')
        otra_unidad = UnidadResidencial.objects.create(
            numero_unidad='202', propiedad_horizontal=otra_ph,
        )
        residencia_anterior = Residencia.objects.create(
            persona=self.persona, unidad=otra_unidad, activo=False,
        )
        CuentaCobro.objects.create(
            residencia=self.residencia,
            concepto='Cuenta actual',
            valor='10000',
            fecha_vencimiento=date.today() + timedelta(days=5),
        )
        CuentaCobro.objects.create(
            residencia=residencia_anterior,
            concepto='Cuenta de otra copropiedad',
            valor='20000',
            fecha_vencimiento=date.today() + timedelta(days=5),
        )

        self.client.force_login(self.residente)
        response = self.client.get(reverse('financiera:cuentas'))
        self.assertContains(response, 'Cuenta actual')
        self.assertNotContains(response, 'Cuenta de otra copropiedad')

    def test_convenio_no_puede_superar_el_saldo_y_cumple_al_pagar_cuenta(self):
        cuenta = CuentaCobro.objects.create(
            residencia=self.residencia,
            concepto='Saldo convenio',
            valor='100000',
            valor_pagado='20000',
            fecha_vencimiento=date.today() + timedelta(days=5),
        )
        convenio = ConvenioPago.objects.create(
            cuenta=cuenta,
            cuotas=4,
            valor_cuota='20000',
            estado=ConvenioPago.ESTADO_APROBADO,
        )
        self.assertEqual(convenio.valor_total, 80000)

        with self.assertRaisesMessage(ValidationError, 'excede el saldo pendiente'):
            ConvenioPago.objects.create(
                cuenta=cuenta,
                cuotas=5,
                valor_cuota='20000',
                estado=ConvenioPago.ESTADO_PENDIENTE,
            )
        with self.assertRaisesMessage(ValidationError, 'valor total de los convenios'):
            ConvenioPago.objects.create(
                cuenta=cuenta,
                cuotas=1,
                valor_cuota='1000',
                estado=ConvenioPago.ESTADO_PENDIENTE,
            )

        registrar_pago(cuenta, '80000', Pago.METODO_TRANSFERENCIA)
        convenio.refresh_from_db()
        self.assertEqual(convenio.estado, ConvenioPago.ESTADO_CUMPLIDO)

    def test_residente_reporta_pago_y_el_comprobante_se_guarda_en_ubicacion_privada_aleatoria(self):
        cuenta = self.crear_cuenta()
        self.client.force_login(self.residente)
        with TemporaryDirectory() as directorio, override_settings(MEDIA_ROOT=directorio):
            response = self.client.post(
                reverse('financiera:reportar_pago', args=[cuenta.pk]),
                {
                    'valor_reportado': '40000',
                    'fecha_pago': date.today().isoformat(),
                    'metodo_pago': Pago.METODO_TRANSFERENCIA,
                    'referencia': 'TR-001',
                    'comprobante': self.archivo_pdf(),
                },
                follow=True,
            )
            self.assertEqual(response.status_code, 200)
            reporte = ReportePago.objects.get(cuenta=cuenta)
            self.assertTrue(reporte.comprobante.name.startswith('comprobantes/financiera/'))
            self.assertNotEqual(Path(reporte.comprobante.name).name, 'soporte.pdf')
            self.assertContains(response, 'Por verificar')
            self.assertEqual(cuenta.saldo_pendiente, cuenta.valor)
            self.assertTrue(Path(directorio, reporte.comprobante.name).is_file())
            descarga = self.client.get(reverse('financiera:comprobante_pago', args=[reporte.pk]))
            self.assertEqual(descarga.status_code, 200)
            self.assertIn(b'%PDF-', b''.join(descarga.streaming_content))
            audit = AuditEvent.objects.get(
                path=reverse('financiera:reportar_pago', args=[cuenta.pk]),
                method='POST',
            )
            self.assertEqual(audit.actor, self.residente)
            self.assertEqual(audit.status_code, 302)

    def test_archivo_de_comprobante_rechaza_extension_firma_y_tamano_invalidos(self):
        cuenta = self.crear_cuenta()
        self.client.force_login(self.residente)
        comprobantes = [
            SimpleUploadedFile('soporte.txt', b'%PDF-1.4 soporte', content_type='text/plain'),
            self.archivo_pdf('firma-falsa.pdf', b'no es un PDF'),
            self.archivo_pdf('grande.pdf', b'%PDF-' + b'x' * (5 * 1024 * 1024)),
        ]
        with TemporaryDirectory() as directorio, override_settings(MEDIA_ROOT=directorio):
            for archivo in comprobantes:
                response = self.client.post(
                    reverse('financiera:reportar_pago', args=[cuenta.pk]),
                    {
                        'valor_reportado': '10000',
                        'fecha_pago': date.today().isoformat(),
                        'metodo_pago': Pago.METODO_TRANSFERENCIA,
                        'comprobante': archivo,
                    },
                )
                self.assertEqual(response.status_code, 200)
            self.assertFalse(ReportePago.objects.exists())

    def test_suma_de_reportes_pendientes_no_puede_superar_saldo(self):
        cuenta = self.crear_cuenta()
        self.client.force_login(self.residente)
        with TemporaryDirectory() as directorio, override_settings(MEDIA_ROOT=directorio):
            payload = {
                'fecha_pago': date.today().isoformat(),
                'metodo_pago': Pago.METODO_TRANSFERENCIA,
            }
            primera = {
                **payload,
                'valor_reportado': '70000',
                'comprobante': self.archivo_pdf('primero.pdf'),
            }
            response = self.client.post(
                reverse('financiera:reportar_pago', args=[cuenta.pk]),
                primera,
            )
            self.assertEqual(response.status_code, 302)
            segunda = {
                **payload,
                'valor_reportado': '40000',
                'comprobante': self.archivo_pdf('segundo.pdf'),
            }
            response = self.client.post(
                reverse('financiera:reportar_pago', args=[cuenta.pk]),
                segunda,
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(ReportePago.objects.filter(cuenta=cuenta).count(), 1)

    def test_administrador_aprueba_reporte_y_no_puede_aprobarlo_dos_veces(self):
        cuenta = self.crear_cuenta()
        self.client.force_login(self.residente)
        with TemporaryDirectory() as directorio, override_settings(MEDIA_ROOT=directorio):
            self.client.post(
                reverse('financiera:reportar_pago', args=[cuenta.pk]),
                {
                    'valor_reportado': '100000',
                    'fecha_pago': date.today().isoformat(),
                    'metodo_pago': Pago.METODO_APP_BANCARIA,
                    'comprobante': self.archivo_pdf(),
                },
            )
            reporte = ReportePago.objects.get(cuenta=cuenta)
            self.client.force_login(self.admin)
            response = self.client.post(
                reverse('financiera:reporte_aprobar', args=[reporte.pk]),
                follow=True,
            )
            self.assertEqual(response.status_code, 200)
            reporte.refresh_from_db()
            cuenta.refresh_from_db()
            self.assertEqual(reporte.estado, ReportePago.ESTADO_APROBADO)
            self.assertEqual(reporte.revisado_por, self.admin)
            self.assertEqual(Pago.objects.filter(cuenta=cuenta).count(), 1)
            self.assertEqual(cuenta.estado, CuentaCobro.ESTADO_PAGADA)
            aviso = Notificacion.objects.get(usuario=self.residente)
            self.assertEqual(aviso.tipo, Notificacion.TIPO_PAGO_APROBADO)
            self.assertIn('fue aprobado', aviso.mensaje)
            self.client.force_login(self.residente)
            historial = self.client.get(reverse('financiera:mis_cuentas'))
            self.assertContains(historial, 'Aprobado')
            audit = AuditEvent.objects.get(
                path=reverse('financiera:reporte_aprobar', args=[reporte.pk]),
                method='POST',
            )
            self.assertEqual(audit.actor, self.admin)
            with self.assertRaisesMessage(ValidationError, 'ya fue revisado'):
                aprobar_reporte_pago(reporte, self.admin)
            self.assertEqual(Pago.objects.filter(cuenta=cuenta).count(), 1)

    def test_rechazo_exige_motivo_y_estado_se_notifica_al_residente(self):
        cuenta = self.crear_cuenta()
        with TemporaryDirectory() as directorio, override_settings(MEDIA_ROOT=directorio):
            reporte = ReportePago.objects.create(
                cuenta=cuenta,
                valor_reportado='25000',
                fecha_pago=date.today(),
                metodo_pago=Pago.METODO_TRANSFERENCIA,
                comprobante=self.archivo_pdf(),
            )
        self.client.force_login(self.admin)
        response = self.client.post(reverse('financiera:reporte_rechazar', args=[reporte.pk]))
        self.assertEqual(response.status_code, 302)
        reporte.refresh_from_db()
        self.assertEqual(reporte.estado, ReportePago.ESTADO_POR_VERIFICAR)
        self.client.post(
            reverse('financiera:reporte_rechazar', args=[reporte.pk]),
            {'motivo': 'El soporte no muestra el valor pagado.'},
        )
        aviso = Notificacion.objects.get(usuario=self.residente)
        self.assertEqual(aviso.tipo, Notificacion.TIPO_PAGO_RECHAZADO)
        self.assertIn('El soporte no muestra el valor pagado.', aviso.mensaje)
        self.client.force_login(self.residente)
        response = self.client.get(reverse('financiera:mis_cuentas'))
        self.assertContains(response, 'Rechazado')
        self.assertContains(response, 'El soporte no muestra el valor pagado.')

    def test_residente_no_accede_a_cola_de_verificacion_ni_cuentas_de_otro_residente(self):
        otra_persona = Persona.objects.create(numero_documento='OTRA-123', nombre='Otra persona')
        otra_residencia = Residencia.objects.create(
            persona=otra_persona,
            unidad=self.residencia.unidad,
        )
        cuenta = CuentaCobro.objects.create(
            residencia=otra_residencia,
            concepto='Cuenta de otra residencia',
            valor='100000',
            fecha_vencimiento=date.today() + timedelta(days=5),
        )
        self.client.force_login(self.residente)
        self.assertEqual(self.client.get(reverse('financiera:pagos_verificar')).status_code, 403)
        response = self.client.post(reverse('financiera:reportar_pago', args=[cuenta.pk]), {})
        self.assertEqual(response.status_code, 404)

    def test_administrador_no_ve_ni_descarga_reporte_de_otra_copropiedad(self):
        otra_ph = PropiedadHorizontal.objects.create(nombre='Otra propiedad financiera')
        otra_unidad = UnidadResidencial.objects.create(numero_unidad='202', propiedad_horizontal=otra_ph)
        otra_persona = Persona.objects.create(numero_documento='OTRA-PH-1', nombre='Otra copropiedad')
        otra_residencia = Residencia.objects.create(persona=otra_persona, unidad=otra_unidad)
        cuenta = CuentaCobro.objects.create(
            residencia=otra_residencia,
            concepto='Cuenta ajena',
            valor='100000',
            fecha_vencimiento=date.today() + timedelta(days=5),
        )
        with TemporaryDirectory() as directorio, override_settings(MEDIA_ROOT=directorio):
            reporte = ReportePago.objects.create(
                cuenta=cuenta,
                valor_reportado='10000',
                fecha_pago=date.today(),
                metodo_pago=Pago.METODO_TRANSFERENCIA,
                comprobante=self.archivo_pdf(),
            )
            self.client.force_login(self.admin)
            respuesta_lista = self.client.get(reverse('financiera:pagos_verificar'))
            self.assertNotContains(respuesta_lista, 'Cuenta ajena')
            self.assertEqual(
                self.client.get(reverse('financiera:comprobante_pago', args=[reporte.pk])).status_code,
                404,
            )

    def test_cuenta_vencida_se_reabre_y_marcar_pagada_registra_metodo_y_nota(self):
        cuenta = self.crear_cuenta()
        cuenta.estado = CuentaCobro.ESTADO_VENCIDA
        cuenta.save()
        self.client.force_login(self.admin)
        response = self.client.post(reverse('financiera:cuenta_reabrir', args=[cuenta.pk]))
        self.assertEqual(response.status_code, 302)
        cuenta.refresh_from_db()
        self.assertEqual(cuenta.estado, CuentaCobro.ESTADO_PENDIENTE)
        Pago.objects.create(
            cuenta=cuenta,
            valor_pagado='40000',
            metodo_pago=Pago.METODO_EFECTIVO,
            registrado_por=self.admin,
        )
        url = reverse('financiera:cuenta_pagada', args=[cuenta.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        respuesta = self.client.post(url, {
            'metodo_pago': Pago.METODO_AJUSTE_ADMINISTRATIVO,
            'nota': 'Ajuste contable aprobado por administración.',
        })
        self.assertEqual(respuesta.status_code, 302)
        cuenta.refresh_from_db()
        pago_final = Pago.objects.get(cuenta=cuenta, valor_pagado='60000')
        self.assertEqual(cuenta.estado, CuentaCobro.ESTADO_PAGADA)
        self.assertEqual(pago_final.registrado_por, self.admin)
        self.assertEqual(pago_final.metodo_pago, Pago.METODO_AJUSTE_ADMINISTRATIVO)
        self.assertEqual(pago_final.referencia, 'Ajuste contable aprobado por administración.')
        self.assertTrue(AuditEvent.objects.filter(
            path=url,
            method='POST',
            actor=self.admin,
        ).exists())

    def test_marcar_pagada_exige_nota_y_no_registra_pago_invalido(self):
        cuenta = self.crear_cuenta()
        self.client.force_login(self.admin)

        respuesta = self.client.post(
            reverse('financiera:cuenta_pagada', args=[cuenta.pk]),
            {'metodo_pago': Pago.METODO_TRANSFERENCIA, 'nota': '   '},
        )

        self.assertEqual(respuesta.status_code, 200)
        formulario = respuesta.context['form']
        # El texto depende del idioma activo (es-co dice «requerido»); se compara con el del propio campo.
        self.assertFormError(formulario, 'nota', formulario.fields['nota'].error_messages['required'])
        self.assertFalse(Pago.objects.filter(cuenta=cuenta).exists())
        cuenta.refresh_from_db()
        self.assertEqual(cuenta.valor_pagado, 0)

    def test_residente_no_puede_marcar_cuenta_como_pagada(self):
        cuenta = self.crear_cuenta()
        self.client.force_login(self.residente)

        respuesta = self.client.get(reverse('financiera:cuenta_pagada', args=[cuenta.pk]))

        self.assertEqual(respuesta.status_code, 403)

    def test_multa_rechaza_valores_no_positivos(self):
        with self.assertRaisesMessage(ValidationError, 'mayor que cero'):
            Multa.objects.create(
                residencia=self.residencia,
                concepto='Uso indebido',
                valor='0',
                fecha=date.today(),
            )

    def test_multa_se_registra_y_residente_solo_ve_las_propias(self):
        otra_persona = Persona.objects.create(numero_documento='789', nombre='Otra residente')
        otra_residencia = Residencia.objects.create(
            persona=otra_persona,
            unidad=self.residencia.unidad,
        )
        Multa.objects.create(
            residencia=self.residencia,
            concepto='Parqueadero',
            valor='50000',
            fecha=date.today(),
        )
        Multa.objects.create(
            residencia=otra_residencia,
            concepto='Ruido',
            valor='25000',
            fecha=date.today(),
        )
        self.client.force_login(self.residente)
        response = self.client.get(reverse('financiera:multas'))
        self.assertContains(response, 'Parqueadero')
        self.assertNotContains(response, 'Ruido')


@skipUnless(
    connection.vendor == 'mysql',
    'Esta prueba requiere MySQL para verificar bloqueos select_for_update.',
)
class ReportePagoConcurrenteTest(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        self.directorio_media = TemporaryDirectory()
        self.addCleanup(self.directorio_media.cleanup)
        configuracion_media = override_settings(MEDIA_ROOT=self.directorio_media.name)
        configuracion_media.enable()
        self.addCleanup(configuracion_media.disable)

        propiedad = PropiedadHorizontal.objects.create(nombre='Copropiedad de pago concurrente')
        unidad = UnidadResidencial.objects.create(
            numero_unidad='P-101',
            tipo_unidad='Apartamento',
            propiedad_horizontal=propiedad,
        )
        persona = Persona.objects.create(numero_documento='P-CONC-1', nombre='Residente de pago')
        residencia = Residencia.objects.create(persona=persona, unidad=unidad)
        self.admin = crear_usuario_con_rol('admin-pago-concurrente@horisoft.com', ROL_ADMINISTRADOR)
        cuenta = CuentaCobro.objects.create(
            residencia=residencia,
            concepto='Pago concurrente',
            valor='50000',
            fecha_vencimiento=date.today() + timedelta(days=5),
        )
        self.reporte = ReportePago.objects.create(
            cuenta=cuenta,
            valor_reportado='50000',
            fecha_pago=date.today(),
            metodo_pago=Pago.METODO_TRANSFERENCIA,
            comprobante=SimpleUploadedFile(
                'pago.pdf',
                b'%PDF-1.4 comprobante de prueba',
                content_type='application/pdf',
            ),
        )

    def test_dos_aprobaciones_simultaneas_solo_aplican_un_pago(self):
        barrera = Barrier(3)
        resultados = []
        errores = []

        def aprobar():
            close_old_connections()
            try:
                barrera.wait(timeout=10)
                reporte = ReportePago.objects.get(pk=self.reporte.pk)
                usuario = type(self.admin).objects.get(pk=self.admin.pk)
                aprobar_reporte_pago(reporte, usuario)
                resultados.append('aprobado')
            except ValidationError as error:
                resultados.append(str(error))
            except Exception as error:
                errores.append(error)
            finally:
                close_old_connections()

        hilos = [Thread(target=aprobar) for _ in range(2)]
        for hilo in hilos:
            hilo.start()
        barrera.wait(timeout=10)
        for hilo in hilos:
            hilo.join(timeout=20)

        self.assertFalse(any(hilo.is_alive() for hilo in hilos))
        self.assertEqual(errores, [])
        self.assertEqual(sum(resultado == 'aprobado' for resultado in resultados), 1)
        self.assertTrue(any('ya fue revisado' in resultado for resultado in resultados))
        self.assertEqual(Pago.objects.filter(cuenta=self.reporte.cuenta).count(), 1)
        self.reporte.refresh_from_db()
        self.assertEqual(self.reporte.estado, ReportePago.ESTADO_APROBADO)


class CobroMasivoTests(TestCase):
    def setUp(self):
        self.ph = PropiedadHorizontal.objects.create(nombre='Conjunto Masivo')
        self.otra_ph = PropiedadHorizontal.objects.create(nombre='Otro Conjunto')
        self.admin = crear_usuario_con_rol('admin-masivo@horisoft.com', ROL_ADMINISTRADOR)
        self.residencias = []
        for numero in ('101', '102', '103'):
            unidad = UnidadResidencial.objects.create(
                numero_unidad=numero, tipo_unidad='Apartamento', propiedad_horizontal=self.ph)
            persona = Persona.objects.create(numero_documento=f'M-{numero}', nombre=f'Dueño {numero}')
            self.residencias.append(Residencia.objects.create(
                persona=persona, unidad=unidad, rol=Residencia.ROL_PROPIETARIO))
        # Unidad sin residente activo: no se factura.
        UnidadResidencial.objects.create(
            numero_unidad='104', tipo_unidad='Apartamento', propiedad_horizontal=self.ph)
        # Unidad de otra copropiedad: nunca se toca.
        unidad_ajena = UnidadResidencial.objects.create(
            numero_unidad='901', tipo_unidad='Apartamento', propiedad_horizontal=self.otra_ph)
        persona_ajena = Persona.objects.create(numero_documento='M-901', nombre='Ajeno')
        Residencia.objects.create(persona=persona_ajena, unidad=unidad_ajena)
        self.datos = {
            'propiedad_horizontal': self.ph.pk,
            'concepto': 'Cuota de administración noviembre',
            'valor': '250000',
            'fecha_vencimiento': (date.today() + timedelta(days=10)).isoformat(),
            'confirmar': 'on',
        }

    def test_cobro_masivo_crea_una_cuenta_por_unidad_con_residente(self):
        self.client.force_login(self.admin)
        respuesta = self.client.post(reverse('financiera:cuentas_masivas'), self.datos)
        self.assertRedirects(respuesta, reverse('financiera:cuentas'))
        cuentas = CuentaCobro.objects.filter(concepto=self.datos['concepto'])
        self.assertEqual(cuentas.count(), 3)
        self.assertFalse(cuentas.filter(residencia__unidad__propiedad_horizontal=self.otra_ph).exists())

    def test_cobro_masivo_no_duplica_si_se_repite(self):
        self.client.force_login(self.admin)
        self.client.post(reverse('financiera:cuentas_masivas'), self.datos)
        self.client.post(reverse('financiera:cuentas_masivas'), self.datos)
        self.assertEqual(CuentaCobro.objects.filter(concepto=self.datos['concepto']).count(), 3)

    def test_cobro_masivo_factura_al_propietario_y_una_sola_vez_por_unidad(self):
        unidad = self.residencias[0].unidad
        inquilino = Persona.objects.create(numero_documento='M-INQ', nombre='Inquilino')
        Residencia.objects.create(persona=inquilino, unidad=unidad, rol=Residencia.ROL_ARRENDATARIO)
        self.client.force_login(self.admin)
        self.client.post(reverse('financiera:cuentas_masivas'), self.datos)
        cuentas = CuentaCobro.objects.filter(residencia__unidad=unidad)
        self.assertEqual(cuentas.count(), 1)
        self.assertEqual(cuentas.first().residencia.rol, Residencia.ROL_PROPIETARIO)

    def test_cobro_masivo_exige_confirmacion_y_valor_positivo(self):
        self.client.force_login(self.admin)
        sin_confirmar = dict(self.datos); sin_confirmar.pop('confirmar')
        self.client.post(reverse('financiera:cuentas_masivas'), sin_confirmar)
        self.client.post(reverse('financiera:cuentas_masivas'), {**self.datos, 'valor': '0'})
        self.assertFalse(CuentaCobro.objects.exists())

    def test_residente_no_puede_usar_cobro_masivo_y_el_individual_sigue_funcionando(self):
        residente = crear_usuario_con_rol(
            'res-masivo@horisoft.com', ROL_RESIDENTE, persona=self.residencias[0].persona)
        self.client.force_login(residente)
        self.assertEqual(self.client.get(reverse('financiera:cuentas_masivas')).status_code, 403)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse('financiera:cuenta_crear')).status_code, 200)
        respuesta = self.client.post(reverse('financiera:cuenta_crear'), {
            'residencia': self.residencias[1].pk,
            'concepto': 'Cuota diferencial',
            'valor': '400000',
            'fecha_vencimiento': (date.today() + timedelta(days=10)).isoformat(),
        })
        self.assertEqual(respuesta.status_code, 302)
        self.assertTrue(CuentaCobro.objects.filter(concepto='Cuota diferencial').exists())


class CorreccionCuentasTests(TestCase):
    """Solo el Administrador edita o anula cuentas; con observación, rastro y aviso."""

    def setUp(self):
        ph = PropiedadHorizontal.objects.create(nombre='Conjunto Correcciones')
        unidad = UnidadResidencial.objects.create(
            numero_unidad='201', tipo_unidad='Apartamento', propiedad_horizontal=ph)
        self.persona = Persona.objects.create(numero_documento='COR-1', nombre='Inquilino Corrección')
        self.residencia = Residencia.objects.create(
            persona=self.persona, unidad=unidad, rol=Residencia.ROL_ARRENDATARIO)
        self.admin = crear_usuario_con_rol('admin-corr@horisoft.com', ROL_ADMINISTRADOR)
        self.administrativo = crear_usuario_con_rol('adm-corr@horisoft.com', ROL_ADMINISTRATIVO)
        self.residente = crear_usuario_con_rol('res-corr@horisoft.com', ROL_RESIDENTE, persona=self.persona)
        self.vencimiento = date.today() + timedelta(days=10)
        self.masiva = CuentaCobro.objects.create(
            residencia=self.residencia, concepto='Cuota de administración', valor='250000',
            fecha_vencimiento=self.vencimiento)

    def test_crear_cuenta_manual_duplicada_se_rechaza(self):
        with self.assertRaises(ValidationError):
            crear_cuenta(
                {'concepto': 'cuota de administración', 'valor': '250000',
                 'fecha_vencimiento': self.vencimiento},
                residencia=self.residencia,
            )
        self.assertEqual(CuentaCobro.objects.count(), 1)

    def test_administrador_anula_duplicada_con_rastro_y_aviso(self):
        duplicada = CuentaCobro.objects.create(
            residencia=self.residencia, concepto='Cuota de administración otra',
            valor='250000', fecha_vencimiento=self.vencimiento)
        self.client.force_login(self.admin)
        with self.assertRaises(ValidationError):
            anular_cuenta(duplicada, observacion='corta', usuario=self.admin)
        respuesta = self.client.post(reverse('financiera:cuenta_anular', args=[duplicada.pk]), {
            'observacion': 'Cuenta duplicada: ya se cobró por el cobro masivo.'})
        self.assertRedirects(respuesta, reverse('financiera:cuentas'))
        duplicada.refresh_from_db()
        self.assertFalse(duplicada.activo)
        correccion = CorreccionCuentaCobro.objects.get(cuenta=duplicada)
        self.assertEqual(correccion.accion, CorreccionCuentaCobro.ACCION_ANULACION)
        self.assertIn('duplicada', correccion.observacion)
        self.assertEqual(correccion.realizado_por, self.admin)
        self.assertTrue(correccion.datos_anteriores['activa'])
        self.assertFalse(correccion.datos_nuevos['activa'])
        aviso = Notificacion.objects.get(usuario=self.residente)
        self.assertEqual(aviso.tipo, Notificacion.TIPO_CUENTA_ANULADA)
        self.assertIn('duplicada', aviso.mensaje)
        # El residente ya no ve la cuenta anulada ni puede pagarla.
        self.client.force_login(self.residente)
        self.assertNotContains(self.client.get(reverse('financiera:cuentas')), 'Cuota de administración otra')
        with self.assertRaises(ValidationError):
            registrar_pago(duplicada, '1000', 'Efectivo', usuario=self.admin)

    def test_administrador_edita_cuenta_con_observacion_y_aviso(self):
        self.client.force_login(self.admin)
        url = reverse('financiera:cuenta_corregir', args=[self.masiva.pk])
        datos = {
            'concepto': 'Cuota de administración', 'valor': '180000',
            'fecha_vencimiento': self.vencimiento.isoformat(), 'observacion': '',
        }
        self.client.post(url, datos)
        self.masiva.refresh_from_db()
        self.assertEqual(str(self.masiva.valor), '250000.00')
        datos['observacion'] = 'Se aplica cuota diferencial acordada con el inquilino.'
        respuesta = self.client.post(url, datos)
        self.assertRedirects(respuesta, reverse('financiera:cuentas'))
        self.masiva.refresh_from_db()
        self.assertEqual(str(self.masiva.valor), '180000.00')
        correccion = CorreccionCuentaCobro.objects.get(cuenta=self.masiva)
        self.assertEqual(correccion.accion, CorreccionCuentaCobro.ACCION_EDICION)
        self.assertEqual(correccion.datos_anteriores['valor'], '250000.00')
        self.assertEqual(correccion.datos_nuevos['valor'], '180000.00')
        aviso = Notificacion.objects.get(usuario=self.residente)
        self.assertEqual(aviso.tipo, Notificacion.TIPO_CUENTA_CORREGIDA)
        self.assertIn('180000', aviso.mensaje)
        self.assertIn('cuota diferencial', aviso.mensaje)

    def test_no_se_puede_editar_a_un_duplicado_ni_sin_cambios(self):
        otra = CuentaCobro.objects.create(
            residencia=self.residencia, concepto='Parqueadero', valor='50000',
            fecha_vencimiento=self.vencimiento)
        with self.assertRaises(ValidationError):
            corregir_cuenta(
                otra, concepto='Cuota de administración', valor='50000',
                fecha_vencimiento=self.vencimiento,
                observacion='Intento de duplicar la cuota', usuario=self.admin)
        with self.assertRaises(ValidationError):
            corregir_cuenta(
                otra, concepto='Parqueadero', valor='50000',
                fecha_vencimiento=self.vencimiento,
                observacion='Sin ningún cambio real', usuario=self.admin)
        self.assertFalse(CorreccionCuentaCobro.objects.exists())

    def test_no_se_anula_cuenta_con_pagos(self):
        registrar_pago(self.masiva, '10000', 'Efectivo', usuario=self.admin)
        with self.assertRaises(ValidationError):
            anular_cuenta(self.masiva, observacion='Intento de anular con pagos', usuario=self.admin)
        self.masiva.refresh_from_db()
        self.assertTrue(self.masiva.activo)

    def test_solo_el_administrador_corrige_o_anula(self):
        for usuario in (self.administrativo, self.residente):
            self.client.force_login(usuario)
            self.assertEqual(self.client.get(reverse('financiera:cuenta_corregir', args=[self.masiva.pk])).status_code, 403)
            self.assertEqual(self.client.get(reverse('financiera:cuenta_anular', args=[self.masiva.pk])).status_code, 403)
        self.client.force_login(self.administrativo)
        self.assertEqual(self.client.get(reverse('financiera:cuenta_historial', args=[self.masiva.pk])).status_code, 200)
        self.client.force_login(self.residente)
        self.assertEqual(self.client.get(reverse('financiera:cuenta_historial', args=[self.masiva.pk])).status_code, 403)
