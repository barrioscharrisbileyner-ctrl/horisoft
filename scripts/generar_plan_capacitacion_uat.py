#!/usr/bin/env python3
"""Genera el PDF «Plan de capacitación y pruebas de aceptación del cliente» de Horisoft.

Estructura tomada de la clase del 19/11/2026 (instructor Sebastián López Osorio): componentes del plan de
capacitación, proceso UAT, criterios de aceptación, casos de prueba, hallazgos, documentos y evidencias.

    python scripts/generar_plan_capacitacion_uat.py [salida.pdf]
"""
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, KeepTogether, PageBreak, PageTemplate, Paragraph, Spacer, Table,
                                TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

FUENTES = Path('/usr/share/fonts/truetype/liberation')
for nombre, archivo in [('LS', 'LiberationSans-Regular'), ('LS-B', 'LiberationSans-Bold'), ('LS-I', 'LiberationSans-Italic'),
                        ('LS-BI', 'LiberationSans-BoldItalic')]:
    pdfmetrics.registerFont(TTFont(nombre, str(FUENTES / f'{archivo}.ttf')))
pdfmetrics.registerFontFamily('LS', normal='LS', bold='LS-B', italic='LS-I', boldItalic='LS-BI')

VERDE = colors.HexColor('#2F7D1A')
VERDE_CLARO = colors.HexColor('#EAF4E6')
NARANJA = colors.HexColor('#E8892B')
PIZARRA = colors.HexColor('#1E293B')
GRIS = colors.HexColor('#64748B')
FECHA = '24 de noviembre de 2026'
EQUIPO = ['Bileyner de Jesús Barrios Charris', 'Karen Tatiana Prieto Martínez', 'Santiago Palma Hospital',
          'Fredy Samuel Imbachi Fernández', 'Camilo Alberto González Quintero']
ANCHO = 17 * cm

S = {
    'n': ParagraphStyle('n', fontName='LS', fontSize=10, leading=14, spaceAfter=6),
    'b': ParagraphStyle('b', fontName='LS', fontSize=10, leading=14, leftIndent=14, bulletIndent=2, spaceAfter=3),
    'h1': ParagraphStyle('h1', fontName='LS-B', fontSize=19, leading=23, textColor=PIZARRA, spaceBefore=4, spaceAfter=10, keepWithNext=1),
    'h1x': ParagraphStyle('h1x', fontName='LS-B', fontSize=19, leading=23, textColor=PIZARRA, spaceBefore=4, spaceAfter=10, keepWithNext=1),
    'h2': ParagraphStyle('h2', fontName='LS-B', fontSize=13, leading=17, textColor=VERDE, spaceBefore=12, spaceAfter=6, keepWithNext=1),
    'h3': ParagraphStyle('h3', fontName='LS-B', fontSize=10.5, leading=14, textColor=PIZARRA, spaceBefore=8, spaceAfter=4, keepWithNext=1),
    'c': ParagraphStyle('c', fontName='LS', fontSize=8.5, leading=11),
    'ch': ParagraphStyle('ch', fontName='LS-B', fontSize=8.5, leading=11, textColor=colors.white),
    'nota': ParagraphStyle('nota', fontName='LS-I', fontSize=9, leading=12, textColor=GRIS, spaceAfter=6),
    'centro': ParagraphStyle('centro', fontName='LS', fontSize=11, leading=15, alignment=TA_CENTER, spaceAfter=4),
}


class Doc(BaseDocTemplate):
    def __init__(self, ruta):
        super().__init__(str(ruta), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2.2 * cm, bottomMargin=2 * cm,
                         title='Plan de capacitación y pruebas de aceptación del cliente · Horisoft',
                         author='Equipo Horisoft', subject='Capacitación de usuarios y pruebas de aceptación (UAT)')
        marco = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id='f')
        self.addPageTemplates([PageTemplate(id='portada', frames=[marco], onPage=lambda c, d: None),
                               PageTemplate(id='cuerpo', frames=[marco], onPage=self.encabezado)])

    def encabezado(self, c, d):
        c.saveState()
        c.setFont('LS', 8)
        c.setFillColor(GRIS)
        c.drawString(2 * cm, A4[1] - 1.4 * cm, 'Horisoft · Plan de capacitación y pruebas de aceptación del cliente')
        c.setStrokeColor(VERDE)
        c.setLineWidth(1.2)
        c.line(2 * cm, A4[1] - 1.55 * cm, A4[0] - 2 * cm, A4[1] - 1.55 * cm)
        c.drawCentredString(A4[0] / 2, 1.1 * cm, f'Versión 1.0 · {FECHA} · Página {d.page}')
        c.restoreState()

    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name in ('h1', 'h2'):
            nivel = 0 if f.style.name == 'h1' else 1
            clave = f'k{self.seq.nextf("toc")}'
            self.canv.bookmarkPage(clave)
            self.notify('TOCEntry', (nivel, f.getPlainText(), self.page, clave))


def P(t, e='n'):
    return Paragraph(t, S[e])


def bullets(items):
    return [Paragraph(i, S['b'], bulletText='•') for i in items]


def T(enc, filas, anchos, zebra=True, fs=None, repetir=1):
    """Tabla con texto que se ajusta. anchos en proporciones (se escalan a 17 cm)."""
    total = sum(anchos)
    cw = [ANCHO * a / total for a in anchos]
    est, esth = S['c'], S['ch']
    if fs:
        est = ParagraphStyle('cx', parent=S['c'], fontSize=fs, leading=fs + 2.5)
        esth = ParagraphStyle('chx', parent=S['ch'], fontSize=fs, leading=fs + 2.5)
    datos = [[Paragraph(h, esth) for h in enc]] if enc else []
    for f in filas:
        datos.append([Paragraph(str(c), est) for c in f])
    t = Table(datos, colWidths=cw, repeatRows=repetir if enc else 0)
    estilo = [('VALIGN', (0, 0), (-1, -1), 'TOP'), ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#CBD5E1')),
              ('LEFTPADDING', (0, 0), (-1, -1), 5), ('RIGHTPADDING', (0, 0), (-1, -1), 5),
              ('TOPPADDING', (0, 0), (-1, -1), 3.5), ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5)]
    if enc:
        estilo.append(('BACKGROUND', (0, 0), (-1, 0), VERDE))
    if zebra:
        for i in range(1 if enc else 0, len(datos)):
            if (i % 2 == 0) == bool(enc):
                estilo.append(('BACKGROUND', (0, i), (-1, i), colors.HexColor('#F3F8F1')))
    t.setStyle(TableStyle(estilo))
    return [t, Spacer(1, 8)]


def ficha(filas, anchos=(4, 13)):
    """Tabla de dos columnas: etiqueta en negrita y contenido."""
    cw = [ANCHO * a / sum(anchos) for a in anchos]
    t = Table([[Paragraph(f'<b>{k}</b>', S['c']), Paragraph(v, S['c'])] for k, v in filas], colWidths=cw)
    t.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#CBD5E1')),
                           ('BACKGROUND', (0, 0), (0, -1), VERDE_CLARO), ('TOPPADDING', (0, 0), (-1, -1), 4),
                           ('BOTTOMPADDING', (0, 0), (-1, -1), 4)]))
    return [t, Spacer(1, 8)]


def caja(texto, color=VERDE):
    t = Table([[Paragraph(texto, S['c'])]], colWidths=[ANCHO])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), VERDE_CLARO if color == VERDE else colors.HexColor('#FEF3E2')),
                           ('LINEBEFORE', (0, 0), (0, -1), 3, color), ('LEFTPADDING', (0, 0), (-1, -1), 9),
                           ('TOPPADDING', (0, 0), (-1, -1), 6), ('BOTTOMPADDING', (0, 0), (-1, -1), 6)]))
    return [t, Spacer(1, 8)]


def en_blanco(filas, ancho_col):
    return [['' for _ in range(ancho_col)] for _ in range(filas)]


# ---------------------------------------------------------------- datos de los casos UAT
CASOS = [
    ('Acceso y permisos (transversal)', [
        ('UAT-01', 'Todos', 'Usuario creado para cada rol', 'Abrir Horisoft, escribir correo y contraseña y pulsar Ingresar', 'Entra a la pantalla de su rol, con su nombre y rol en la parte superior', 'Crítica', 'Acceso'),
        ('UAT-02', 'Cualquiera', 'Usuario existente', 'Ingresar con una contraseña incorrecta', 'El sistema rechaza el ingreso y no muestra datos', 'Crítica', 'Acceso'),
        ('UAT-03', 'Residente', 'Sesión de Residente', 'Intentar abrir una opción de gestión, por ejemplo Pagos por verificar', 'Aparece «Acceso denegado» y no se muestran datos de gestión', 'Crítica', 'Acceso'),
        ('UAT-04', 'Todos', 'Sesión iniciada', 'Pulsar Cerrar sesión y tratar de volver a la pantalla anterior', 'La sesión termina y el sistema pide ingresar de nuevo', 'Alta', 'Acceso'),
    ]),
    ('Pagos y cartera', [
        ('UAT-05', 'Residente', 'Cuentas pendientes en su residencia', 'Abrir Mis cuentas y pagos', 'Ve solo sus cuentas, con valor, pagado, saldo, vencimiento y estado', 'Crítica', 'RQ01'),
        ('UAT-06', 'Residente', 'Cuenta pendiente y comprobante JPG, PNG o PDF de hasta 5 MB', 'Pulsar Reportar pago; escribir valor, fecha, método y referencia; adjuntar el comprobante; Enviar para verificación', 'El reporte queda «Por verificar» y la cuenta lo indica', 'Crítica', 'RQ07'),
        ('UAT-07', 'Residente', 'Cuenta con saldo conocido', 'Reportar un valor mayor al saldo; repetir con un archivo no válido o de más de 5 MB', 'El sistema rechaza el envío y explica el motivo', 'Alta', 'RQ07'),
        ('UAT-08', 'Administrativo', 'Reporte «Por verificar»', 'Entrar a Pagos por verificar, abrir Ver comprobante y pulsar Aprobar', 'El reporte pasa a «Aprobado», el saldo y el estado de la cuenta se actualizan y el residente recibe un aviso', 'Crítica', 'RQ07'),
        ('UAT-09', 'Administrativo', 'Otro reporte «Por verificar»', 'Pulsar Rechazar sin motivo y luego con motivo', 'Sin motivo no se permite; con motivo queda «Rechazado» y el residente ve el motivo en Mis avisos', 'Alta', 'RQ07'),
        ('UAT-10', 'Administrador', 'Cuenta pendiente', 'Marcar como pagada con método Ajuste administrativo; dejar la nota vacía y luego escribirla; confirmar', 'Sin nota no se registra; con nota se registra el pago por el saldo restante y queda en auditoría', 'Alta', 'RQ01'),
    ]),
    ('Reservas de zonas comunes', [
        ('UAT-11', 'Residente', 'Zona disponible', 'Entrar a Reservas y consultar la disponibilidad de una zona y fecha', 'Muestra Libre u Ocupado sin datos personales de otros residentes', 'Media', 'RQ03'),
        ('UAT-12', 'Residente', 'Zona con costo y comprobante válido', 'Nueva reserva: zona, residencia, fecha y horas; adjuntar el comprobante; Guardar', 'La reserva se crea en estado «Pendiente» y el horario queda apartado', 'Crítica', 'RQ08'),
        ('UAT-13', 'Residente', 'Horario ya reservado', 'Intentar reservar el mismo horario', 'El sistema rechaza la reserva por horario ocupado y no la duplica', 'Crítica', 'RQ03'),
        ('UAT-14', 'Administrativo', 'Reserva pagada en «Pendiente»', 'Entrar a Reservas por verificar, abrir Ver comprobante y pulsar Verificar', 'La reserva pasa a «Confirmada» y el residente recibe un aviso', 'Alta', 'RQ08'),
        ('UAT-15', 'Administrativo', 'Otra reserva pendiente', 'Escribir el motivo y pulsar Rechazar y liberar horario', 'La reserva queda rechazada y el horario vuelve a estar libre', 'Alta', 'RQ08'),
        ('UAT-16', 'Residente', 'Reserva propia', 'Pulsar Cancelar en su reserva', 'La reserva queda cancelada y el horario se libera', 'Media', 'RQ03'),
    ]),
    ('Visitas con código QR', [
        ('UAT-17', 'Residente', 'Dentro del horario de la política de visitas', 'Entrar a Mis visitas, escribir los datos del visitante y la vigencia, y pulsar Generar código QR', 'El código aparece «Activa» con su imagen y se puede descargar y compartir', 'Crítica', 'RQ09'),
        ('UAT-18', 'Residente', 'Política de visitas definida', 'Generar un código con inicio de hace más de 5 minutos, fuera del horario o por encima del máximo (un inicio con la hora actual sí se permite)', 'El sistema no lo permite e informa el motivo', 'Alta', 'RQ09'),
        ('UAT-19', 'Vigilante', 'Código en estado «Activa»', 'Entrar a Validar QR, escanear o escribir el código y pulsar Validar y registrar ingreso', 'Muestra «Ingreso autorizado» con visitante y unidad; el ingreso queda en Visitantes con origen QR', 'Crítica', 'RQ09'),
        ('UAT-20', 'Vigilante', 'Código ya usado, vencido o cancelado', 'Validar de nuevo ese código', 'Lo rechaza con el motivo, no crea visita y el intento queda registrado', 'Crítica', 'RQ09'),
        ('UAT-21', 'Administrador', 'Sesión de Administrador', 'En Política de visitas, cambiar horario, máximo por unidad, antelación y duración, y guardar', 'Los valores se guardan y aplican a los códigos nuevos', 'Media', 'RQ09'),
        ('UAT-28', 'Residente', 'Visitas registradas en su unidad y en otra', 'Entrar a Seguridad', 'Solo ve las visitas de su unidad; no ve nombres ni documentos de visitantes de otras unidades', 'Crítica', 'RQ09'),
        ('UAT-37', 'Vigilante', 'Equipo con cámara y conexión segura', 'Entrar a Validar QR', 'La cámara se abre sola; al leer el código se llena el campo; si se niega el permiso, aparece Abrir cámara y se puede escribir el código', 'Alta', 'RQ09'),
        ('UAT-22', 'Administrador', 'Validaciones realizadas', 'Abrir Intentos QR', 'Lista cada intento con fecha, usuario y resultado', 'Media', 'RQ09'),
    ]),
    ('Comunicación y PQR', [
        ('UAT-23', 'Administrativo', 'Sesión de gestión', 'Crear un comunicado de tipo Emergencia vigente, guardar y entrar como Residente', 'El Residente ve el aviso en rojo en la parte superior y en Comunicados', 'Alta', 'RQ04'),
        ('UAT-24', 'Residente', 'Residencia activa', 'En PQR elegir Nueva PQR, completar tipo, asunto y descripción, y Guardar', 'La PQR queda registrada en estado Abierta', 'Alta', 'RQ02'),
        ('UAT-38', 'Vigilante', 'Sesión de Vigilante', 'Intentar abrir PQR; entrar como Residente y buscar PQR en el menú', 'El Vigilante recibe Acceso denegado; el Residente ve el enlace PQR y puede radicar una', 'Media', 'RQ02'),
        ('UAT-25', 'Administrador', 'PQR abierta', 'Abrir la PQR, escribir la respuesta y cambiar el estado', 'La respuesta y el estado quedan guardados y el residente los puede consultar', 'Media', 'RQ02'),
    ]),
    ('Cobro masivo y corrección de cuentas', [
        ('UAT-29', 'Administrativo', 'Unidades con residente activo', 'Entrar a Cuentas de cobro > Cobro masivo, completar copropiedad, concepto, valor y vencimiento, marcar la confirmación y generar', 'Crea una cuenta Pendiente por cada unidad con residente y muestra cuántas creó, cuántas omitió y cuántas unidades no tenían residente', 'Crítica', 'RQ10'),
        ('UAT-30', 'Administrativo', 'Cobro masivo ya generado', 'Repetir el mismo cobro masivo', 'No duplica cuentas: informa las unidades omitidas', 'Alta', 'RQ10'),
        ('UAT-31', 'Administrador', 'Cuenta duplicada de un residente', 'Pulsar Anular, dejar la observación vacía y luego escribirla', 'Sin observación no se anula; con ella la cuenta queda Anulada, el residente recibe un aviso y ya no la ve', 'Crítica', 'RQ12'),
        ('UAT-32', 'Administrador', 'Cuenta pendiente', 'Pulsar Corregir, cambiar el valor y escribir la observación; abrir Historial', 'La cuenta cambia, el historial muestra antes y después con la observación y el residente recibe un aviso', 'Alta', 'RQ12'),
    ]),
    ('Inventario con documentos firmados', [
        ('UAT-33', 'Administrativo', 'Ítem con 500 unidades en su ubicación base', 'En Inventario pulsar Salida; indicar 120 unidades, destino, evento y quién recibe', 'Quedan 380 disponibles y 120 fuera; se crea el documento de salida; no deja sacar más de lo disponible', 'Crítica', 'RQ11'),
        ('UAT-34', 'Administrativo', 'Salida registrada', 'Ver / imprimir el documento para firma y adjuntar un PDF firmado; probar con un archivo que no es PDF', 'El documento muestra los datos y las firmas; el PDF se adjunta y se descarga; el otro archivo se rechaza', 'Alta', 'RQ11'),
        ('UAT-35', 'Administrativo', 'Salida con unidades pendientes', 'Registrar un retorno parcial, intentar devolver de más y luego devolver el resto', 'Repone la ubicación inicial, rechaza el exceso y genera el documento de entrada de cada retorno', 'Alta', 'RQ11'),
        ('UAT-36', 'Administrador', 'Sesión de Administrador y de Administrativo', 'Como Administrador registrar un ingreso y corregir una cantidad (sin y con motivo); como Administrativo intentar lo mismo', 'El Administrador lo hace y la corrección deja un ajuste con motivo; el Administrativo no puede', 'Alta', 'RQ11'),
    ]),
    ('Residentes y documentos', [
        ('UAT-26', 'Administrativo', 'Sesión de gestión', 'Registrar una persona, una unidad y la residencia con rol propietario o inquilino', 'La residencia queda activa y visible en las listas', 'Media', 'RQ05'),
        ('UAT-27', 'Administrativo', 'Un PDF válido y un archivo que no es PDF', 'En Documentos subir el PDF y luego el otro archivo', 'El PDF se guarda y se descarga con sesión; el archivo que no es PDF se rechaza', 'Media', 'RQ06'),
    ]),
]


# Los casos se presentan en orden numérico, dentro de cada grupo y entre grupos.
CASOS = [(grupo, sorted(casos, key=lambda c: int(c[0][4:]))) for grupo, casos in CASOS]
CASOS.sort(key=lambda g: int(g[1][0][0][4:]))


def construir(ruta):
    doc = Doc(ruta)
    h = []
    toc = TableOfContents()
    toc.levelStyles = [ParagraphStyle('t0', fontName='LS-B', fontSize=9.5, leading=12.5, leftIndent=0, spaceBefore=2),
                       ParagraphStyle('t1', fontName='LS', fontSize=8.5, leading=11, leftIndent=14)]
    toc.dotsMinLevel = 0

    # ---------------- portada
    h += [Spacer(1, 3.2 * cm), P('<font color="#64748B"><b>SERVICIO NACIONAL DE APRENDIZAJE · SENA · REGIONAL QUINDÍO</b></font>', 'centro'), Spacer(1, 1.3 * cm),
          Paragraph('Plan de capacitación y pruebas de aceptación del cliente', ParagraphStyle('pt', fontName='LS-B', fontSize=27, leading=33, alignment=TA_CENTER, textColor=PIZARRA, spaceAfter=10)),
          Paragraph('Horisoft · Administración de propiedad horizontal', ParagraphStyle('ps', fontName='LS', fontSize=15, leading=20, alignment=TA_CENTER, textColor=VERDE, spaceAfter=30)),
          P('Tecnólogo en Análisis y Desarrollo de Software · Ficha 3235904', 'centro'),
          P('Instructor: <b>Sebastián López Osorio</b>', 'centro'), Spacer(1, 1.2 * cm),
          P(f'<b>Versión 1.1 · {FECHA}</b>', 'centro'), Spacer(1, 1.2 * cm),
          P('<font color="#64748B"><b>Equipo de desarrollo</b></font>', 'centro')] + [P(n, 'centro') for n in EQUIPO]
    h.append(PageBreak())

    # ---------------- control y contenido
    h += [P('Información del documento', 'h1x')]
    h += ficha([('Documento', 'Plan de capacitación y pruebas de aceptación del cliente (UAT)'), ('Sistema', 'Horisoft · Administración de propiedad horizontal'),
                ('Versión del sistema', 'Kit de entrega horisoft-kit-entrega_v5 (versión que se debe congelar antes de la capacitación y de las pruebas)'),
                ('Instructor', 'Sebastián López Osorio'), ('Autores', '<br/>'.join(EQUIPO)),
                ('Base conceptual', 'Clase del 19 de noviembre de 2026: plan de capacitación, pruebas de aceptación (UAT), casos de prueba, hallazgos y aceptación formal')])
    h += [P('Control de versiones', 'h2')]
    h += T(['Versión', 'Fecha', 'Autor', 'Descripción'], [['1.0', '19 de noviembre de 2026', 'Equipo de desarrollo', 'Versión inicial del plan, con formatos de asistencia, evaluación, casos UAT, reporte de defectos y acta de aceptación.'],
                                                         ['1.1', FECHA, 'Equipo de desarrollo', 'Se agregan los casos UAT-28 a UAT-38 (visitas por unidad, cobro masivo, corrección de cuentas, inventario con documentos firmados, cámara del lector QR y acceso a PQR por rol) y se actualiza UAT-18.']], [2, 4, 4, 9])
    h += [P('Contenido', 'h1x'), toc, PageBreak()]

    # ---------------- 1. Introducción
    h += [P('1. Introducción', 'h1'), P('1.1 Contexto', 'h2'),
          P('Que el desarrollo esté terminado no garantiza que el sistema se use correctamente ni que responda a lo que el cliente espera. Antes de poner Horisoft en uso en una copropiedad se necesitan dos procesos que se complementan: capacitar a quienes lo van a usar y verificar con el cliente que el sistema cumple lo acordado.')]
    h += T(['1. Desarrollo', '2. Capacitación', '3. Aceptación', '4. Puesta en uso'],
           [['La solución se construye. Estado: terminado y documentado (manuales, diagramas y pruebas técnicas).', 'Los usuarios aprenden. Este plan define cómo, a quién, con qué recursos y cómo se comprueba.', 'El cliente valida con pruebas de aceptación (UAT) y decide formalmente.', 'Se autoriza la transición una vez firmada el acta de aceptación.']], [1, 1, 1, 1], zebra=False)
    h += caja('<b>Capacitar no demuestra que el software cumple; probar no garantiza que los usuarios sepan utilizarlo.</b> Por eso este plan cubre ambos procesos.')
    h += [P('1.2 Propósito y alcance', 'h2'),
          P('Este documento planifica la capacitación de los usuarios de Horisoft y la realización de las pruebas de aceptación del cliente antes de su puesta en uso. Cubre los cinco roles del sistema (Residente, Vigilante, Administrativo, Administrador y Proveedor) y las funciones de los requerimientos RQ01 a RQ12.'),
          P('Tres conceptos que no deben confundirse:', 'n')]
    h += T(['Concepto', 'Qué es', 'Quién lo hace'],
           [['<b>Plan de capacitación</b>', 'Documento que organiza las acciones para que los usuarios adquieran los conocimientos y habilidades para usar el sistema de forma adecuada.', 'Equipo de desarrollo, con la copropiedad'],
            ['<b>Pruebas de aceptación del cliente (UAT)</b>', 'Proceso en el que el cliente o los usuarios que lo representan comprueban, con escenarios acordados, que el sistema satisface sus necesidades y requisitos.', 'Cliente y usuarios finales; el equipo apoya'],
            ['<b>Aceptación formal</b>', 'Decisión documentada del cliente que confirma que los criterios acordados se cumplieron o que las excepciones fueron aceptadas.', 'Representante del cliente con autoridad designada']], [4, 9, 4])
    h += [P('1.3 Documentos de referencia', 'h2')] + bullets([
        '<b>Manual de usuario v1.1</b> (PDF): procedimientos paso a paso por rol; base de los contenidos de la capacitación.',
        '<b>Manual técnico v1.0</b>: instalación y puesta en marcha; lo usa el personal de soporte.',
        '<b>Casos de uso (RQ01 a RQ12)</b> y <b>diagrama de clases</b>: requisitos y modelo que se validan.',
        '<b>Plan de pruebas técnicas</b> (docs/plan-de-pruebas.md) y <b>trazabilidad</b> (docs/trazabilidad.md): pruebas del equipo previas a la aceptación y estado de cada requisito.'])

    # ---------------- 2. Capacitación
    h += [PageBreak(), P('2. Plan de capacitación', 'h1'),
          P('Un plan de capacitación no es solo una agenda: conecta las necesidades de los usuarios con contenidos, actividades y resultados medibles, y debe ser realista en tiempo, modalidad y condiciones del entorno. Se organiza en los siete componentes siguientes.'),
          P('2.1 Objetivos', 'h2'),
          P('<b>Objetivo general:</b> que cada usuario de Horisoft sepa realizar de forma autónoma y segura las tareas de su rol, para que el sistema se adopte con pocos errores y poca dependencia del soporte.')]
    h += T(['Objetivo', 'Qué se espera en Horisoft', 'Cómo se verifica'],
           [['<b>Conocimiento</b>', 'Comprende los módulos, reglas y vocabulario del sistema: cuentas de cobro, reporte de pago, reserva, código QR de un solo uso, PQR, comunicado, estados.', 'Cuestionario de comprensión (Anexo C)'],
            ['<b>Habilidad</b>', 'Ejecuta las operaciones de su rol con los datos y controles adecuados: comprobantes válidos, horarios, vigencias, validación de QR.', 'Evaluación práctica (Anexo B)'],
            ['<b>Autonomía</b>', 'Completa las tareas frecuentes sin asistencia permanente, usando el manual y la tabla de solución de problemas.', 'Tareas sin ayuda del facilitador'],
            ['<b>Uso responsable</b>', 'Protege su contraseña, no comparte códigos QR ni comprobantes, no ingresa datos de terceros sin necesidad y cierra sesión en equipos compartidos.', 'Preguntas del cuestionario y observación'],
            ['<b>Adopción</b>', 'Integra Horisoft a sus procedimientos de trabajo: el vigilante valida con QR, el residente reporta pagos y reservas en el sistema.', 'Encuesta de retroalimentación y uso posterior']], [3, 9, 5])
    h += [P('2.2 Público objetivo', 'h2'),
          P('Los perfiles de la clase (usuario operativo, administrador y supervisor o líder) se asignan a los roles de Horisoft así. La cantidad exacta de participantes la define la copropiedad; se recomiendan grupos de hasta 10 personas por sesión práctica.', 'n')]
    h += T(['Perfil', 'Rol en Horisoft', 'Qué necesita aprender', 'Conocimientos previos esperados'],
           [['Usuario operativo', '<b>Residente</b> (propietario o inquilino)', 'Consultar cuentas y reportar pagos con comprobante; reservar zonas; generar códigos QR para visitas; radicar PQR; leer comunicados y avisos.', 'Uso básico de celular o computador y navegador; saber adjuntar una foto o un PDF.'],
            ['Usuario operativo', '<b>Vigilante</b>', 'Validar códigos QR con cámara o a mano; interpretar los rechazos; consultar comunicados.', 'Uso básico de computador o celular; operación de la portería.'],
            ['Supervisor o líder', '<b>Administrativo</b>', 'Verificar pagos y reservas pagadas; gestionar cuentas de cobro, residentes y zonas; publicar comunicados; validar QR.', 'Conocimientos básicos de la administración de la copropiedad y de sus cuentas.'],
            ['Administrador', '<b>Administrador</b>', 'Todo lo del Administrativo, además de usuarios y roles, parámetros, política de visitas e intentos de QR.', 'Conocimiento de la gestión de la copropiedad; uso de herramientas web.'],
            ['Usuario de consulta', '<b>Proveedor</b>', 'Consultar los comunicados vigentes.', 'Uso básico de navegador.']], [3, 3.5, 7, 5])
    h += [P('2.3 Contenidos', 'h2'),
          P('Cada tema se enseña con el procedimiento del Manual de usuario v1.1. La tabla indica qué perfil debe dominar cada tema.', 'n')]
    h += T(['Tema', 'Manual (capítulo)', 'Residente', 'Vigilante', 'Administrativo', 'Administrador', 'Proveedor'],
           [['Acceso, menú y cierre de sesión', '3', 'X', 'X', 'X', 'X', 'X'], ['Consultar cuentas y pagos', '4.1', 'X', '', 'X', 'X', ''],
            ['Reportar un pago y revisar el resultado', '4.2 y 4.3', 'X', '', '', '', ''], ['Verificar pagos reportados', '5.3', '', '', 'X', 'X', ''],
            ['Reservar una zona común', '4.4', 'X', '', '', '', ''], ['Verificar reservas pagadas', '5.4', '', '', 'X', 'X', ''],
            ['Generar código QR para una visita', '4.5', 'X', '', '', '', ''], ['Validar un código QR', '6', '', 'X', 'X', 'X', ''],
            ['Política de visitas y trazabilidad de QR', '5.6 y 5.7', '', '', '', 'X', ''], ['Comunicados y avisos', '4.7 y 5.5', 'X', 'X', 'X', 'X', 'X'],
            ['PQR', '4.6 y 5.8', 'X', '', 'X', 'X', ''], ['Cuentas de cobro, residentes, zonas y usuarios', '5.2 y 5.8', '', '', 'X', 'X', ''],
            ['Estados, mensajes y solución de problemas', '7 y 8', 'X', 'X', 'X', 'X', '']], [7, 3, 2, 2, 2.4, 2.4, 2])
    h += [P('2.4 Metodología y modalidad', 'h2'),
          P('La modalidad se elige según el perfil, la complejidad del sistema y los recursos disponibles. Cada sesión sigue la misma secuencia: explicación breve (objetivo y reglas), demostración, práctica guiada con datos de prueba, práctica autónoma con evaluación y cierre con preguntas y retroalimentación.')]
    h += T(['Perfil', 'Modalidad', 'Estrategia', 'Por qué'],
           [['Residentes', 'Mixta: videoconferencia en vivo más video y manual', 'Demostración y práctica guiada en el entorno de pruebas; el video queda disponible para quien no asista.', 'Muchos usuarios dispersos y tareas de baja complejidad.'],
            ['Vigilantes', 'Presencial en la portería', 'Práctica con el equipo real, la cámara y códigos QR de prueba.', 'La validación depende del equipo y de la cámara del puesto.'],
            ['Administrativo y Administrador', 'Presencial o videoconferencia, con práctica completa', 'Recorrido por todos los flujos de gestión con casos de prueba y errores frecuentes.', 'Tienen las funciones más sensibles: aprobar pagos, publicar y configurar.'],
            ['Proveedores', 'Autoestudio', 'Guía rápida de una página.', 'Solo consultan comunicados.']], [3, 4.5, 6, 5])
    h += [P('2.5 Recursos', 'h2')]
    h += T(['Recurso', 'Detalle', 'Estado'],
           [['Manual de usuario v1.1', 'PDF de 31 páginas con procedimientos por rol, estados y solución de problemas', 'Disponible'],
            ['Manual técnico v1.0', 'Instalación y puesta en marcha para el personal de soporte', 'Disponible'],
            ['Entorno de práctica', 'Instancia separada de producción, con base de datos limpia, datos ficticios y un usuario por rol', 'Por preparar'],
            ['Video de demostración', 'Recorrido por los cinco roles', 'En elaboración'],
            ['Guías rápidas por rol', 'Una página por rol, derivada del manual', 'Por preparar'],
            ['Equipos', 'Un computador o celular por participante; proyector; cámara para el vigilante; conexión a internet', 'A cargo de la copropiedad'],
            ['Formatos', 'Asistencia, evaluación práctica, cuestionario y encuesta (Anexos A a C)', 'Disponibles en este documento']], [4, 10, 3.5])
    h += [P('2.6 Cronograma', 'h2'),
          P('Las fechas se acuerdan con el cliente. La capacitación se realiza antes de las pruebas de aceptación, de modo que quienes ejecuten los escenarios ya conozcan el sistema.', 'n')]
    h += T(['Sesión', 'Dirigida a', 'Duración', 'Modalidad', 'Contenidos', 'Responsable'],
           [['C1', 'Administrador y Administrativo', '3 h', 'Presencial o videoconferencia', 'Acceso, pagos, reservas, comunicados, residentes, PQR, política de visitas y QR', 'Facilitador del equipo de desarrollo'],
            ['C2', 'Vigilantes', '1,5 h', 'Presencial en portería', 'Validar QR con cámara y a mano, rechazos, comunicados', 'Facilitador y apoyo técnico'],
            ['C3', 'Residentes', '1,5 h', 'Videoconferencia más video', 'Cuentas, reporte de pago, reservas, QR de visitas, PQR y avisos', 'Facilitador'],
            ['C4', 'Proveedores', '30 min', 'Autoestudio', 'Guía rápida de comunicados', 'Administración'],
            ['C5', 'Todos los perfiles', '1 h', 'Mixta', 'Refuerzo según dudas y errores frecuentes detectados en la evaluación', 'Facilitador']], [1.4, 3.3, 1.7, 3.2, 5.6, 3.3])
    h += [P('2.7 Evaluación', 'h2'),
          P('Se comprueba que la capacitación fue efectiva con tres tipos de evaluación:', 'n')]
    h += T(['Tipo', 'Cómo se aplica', 'Evidencia'],
           [['<b>Comprensión</b>', 'Cuestionario corto por rol sobre conceptos y procedimientos (Anexo C).', 'Cuestionarios diligenciados'],
            ['<b>Práctica</b>', 'Cada participante realiza las tareas representativas de su rol en el entorno de pruebas (Anexo B).', 'Lista de chequeo de tareas por participante'],
            ['<b>Retroalimentación</b>', 'Encuesta de satisfacción y registro de dudas y errores frecuentes para el refuerzo (Anexo C).', 'Encuestas y registro de preguntas']], [3, 9, 5])
    h += caja('<b>Criterios de éxito propuestos (a acordar con el cliente):</b> un participante aprueba si completa las tareas de su rol sin ayuda del facilitador y acierta al menos el 80 % del cuestionario. La capacitación se considera efectiva si al menos el 80 % de los participantes aprueban y no quedan dudas críticas sin resolver.')

    # ---------------- 3. UAT
    h += [PageBreak(), P('3. Plan de pruebas de aceptación del cliente (UAT)', 'h1'),
          P('UAT significa <i>User Acceptance Testing</i>: pruebas de aceptación del usuario. Las realiza el cliente, o usuarios que lo representan, para determinar si el software satisface los requisitos, las reglas de negocio y las necesidades acordadas. Se hacen cuando existe una versión suficientemente completa y estable para evaluar los escenarios acordados.'),
          P('3.1 Objetivos', 'h2')] + bullets([
              'Comprobar que las funciones responden a los requisitos acordados.', 'Validar procesos completos desde el punto de vista del usuario.',
              'Verificar las reglas de negocio y los resultados esperados.', 'Identificar defectos, omisiones o diferencias frente a lo solicitado.',
              'Proporcionar información para decidir si el producto puede aceptarse.'])
    h += [P('3.2 Alcance', 'h2'), P('<b>Dentro del alcance:</b> los requerimientos RQ01 a RQ12 implementados: pagos y cartera, quejas y solicitudes (PQR), reservas de zonas comunes, comunicados y avisos, residentes y usuarios, documentos, reporte y verificación de pagos con comprobante, reservas de zonas con costo y visitas con código QR.', 'n'),
          P('<b>Fuera del alcance</b> (no existen en el sistema o no se validan en esta ronda; se declaran para evitar conflictos sobre lo acordado):', 'n')] + bullets([
              'Recibo de pago digital y pasarela de pago electrónica (PSE y tarjeta solo existen como método de pago registrado manualmente).',
              'Notificaciones por correo o push; solo hay avisos dentro de la aplicación, y no cubren las PQR.',
              'Archivos adjuntos en PQR, envío programado de comunicados, permisos por documento, autoedición de datos de contacto del residente y módulo de votaciones.',
              'Aplicación Android (solo inicio de sesión, zonas y reservas; sin validar en dispositivo real) y pruebas técnicas de infraestructura (Docker, MySQL 8.4), que son del equipo.'])
    h += [P('3.3 Tipos de validación', 'h2')]
    h += T(['Tipo', 'Qué verifica', 'Ejemplo en Horisoft'],
           [['<b>Aceptación funcional</b>', 'Que las operaciones solicitadas se puedan realizar y produzcan los resultados esperados.', 'Aprobar un pago actualiza el saldo; un QR usado no vuelve a servir.'],
            ['<b>Aceptación de usabilidad</b>', 'Que el usuario comprende la interfaz, encuentra las opciones y completa las tareas.', 'Un residente reporta un pago con solo el manual y sin ayuda.'],
            ['<b>Aceptación de negocio</b>', 'Que los flujos y resultados apoyan las reglas y objetivos del proceso del cliente.', 'Una reserva con costo se confirma solo con comprobante verificado y no se cruza con otra.']], [4, 7, 6])
    h += [P('3.4 Participantes y responsabilidades', 'h2')]
    h += T(['Rol en la UAT', 'Responsabilidad', 'Quién'],
           [['<b>Cliente o representante</b>', 'Define necesidades, valida los escenarios, reporta hallazgos y decide sobre la aceptación. La aceptación corresponde a quien tenga autoridad designada para aprobar.', 'Administrador de la copropiedad o la persona que designe (nombre y cargo a registrar en el acta)'],
            ['<b>Usuarios finales</b>', 'Ejecutan tareas reales y aportan observaciones sobre funcionalidad y facilidad de uso.', 'Un representante por rol: Residente, Vigilante, Administrativo, Administrador y Proveedor'],
            ['<b>Equipo de desarrollo y QA</b>', 'Prepara el ambiente y los datos, apoya la ejecución sin intervenir en las decisiones, analiza los defectos y entrega las correcciones.', 'Equipo de desarrollo de Horisoft']], [4, 8, 5])
    h += [P('3.5 Entorno y datos de prueba', 'h2'),
          P('La prueba debe usar datos controlados y un entorno autorizado para pruebas, nunca datos reales ni el sistema en producción.', 'n')] + bullets([
              '<b>Versión congelada:</b> kit de entrega v5; si se corrige un defecto, se registra la nueva versión en el acta.',
              '<b>Entorno separado:</b> instancia con base de datos limpia y datos ficticios de una copropiedad de demostración, con un usuario por rol (Administrador, Administrativo, Residente, Vigilante y Proveedor).',
              '<b>Archivos de ejemplo:</b> comprobantes válidos en JPG, PNG y PDF; un PDF corrupto y un archivo de más de 5 MB para los casos negativos.',
              '<b>Equipos:</b> navegador Chrome, Edge o Firefox actualizado; para la cámara del vigilante, una conexión segura (HTTPS) y un dispositivo con cámara.',
              '<b>Reglas de la política de visitas</b> definidas antes de empezar, para que el resultado de los casos de QR sea predecible.'])
    h += [P('3.6 Criterios de entrada y de aceptación', 'h2'), P('Criterios de entrada: lo que debe estar listo antes de iniciar la ejecución.', 'h3')]
    h += T(['Criterio de entrada', 'Estado actual'],
           [['Versión estable congelada (kit v5)', 'Lista'], ['Pruebas técnicas del equipo ejecutadas: 148 pruebas Django, última ejecución registrada el 10-nov-2026', 'Hecho; repetir antes de la UAT'],
            ['Casos CP-55 a CP-75 del plan técnico ejecutados en navegador con evidencia, incluido el lector QR con cámara bajo HTTPS (CP-75)', '<b>Pendiente</b>'],
            ['Entorno de pruebas y datos ficticios preparados', '<b>Pendiente</b>'], ['Manual de usuario disponible para los participantes', 'Listo'],
            ['Participantes convocados y capacitados (sesiones C1 a C4)', '<b>Pendiente</b>'], ['Representante del cliente designado y criterios de aceptación acordados', '<b>Pendiente</b>']], [12, 5])
    h += [P('Criterios de aceptación: cuándo se considera aprobado.', 'h3')]
    h += T(['Criterio', 'Qué se comprueba', 'Umbral propuesto'],
           [['<b>Funcionalidad</b>', 'La operación cumple el requisito definido.', 'Todos los casos de prioridad Crítica aprobados (100 %)'],
            ['<b>Exactitud</b>', 'Los datos y cálculos presentados son correctos: saldos, estados, horarios.', 'Sin diferencias entre lo esperado y lo obtenido'],
            ['<b>Usabilidad</b>', 'El usuario completa la tarea con claridad.', 'Al menos el 80 % de las tareas completadas sin ayuda'],
            ['<b>Seguridad y permisos</b>', 'Cada perfil accede solo a las funciones autorizadas.', 'Ningún acceso indebido (casos UAT-03, UAT-20)'],
            ['<b>Resultado de negocio</b>', 'El proceso termina con el resultado que espera el cliente.', 'Flujos de punta a punta (pago, reserva, visita) aprobados']], [3.5, 8, 6])
    h += caja('<b>Condición global propuesta:</b> al menos el 90 % de los casos aprobados, ningún defecto crítico o alto abierto, y plan acordado para los defectos medios y bajos. No se marca como aprobado un caso que no cumple su resultado esperado.')

    h += [P('3.7 Formato del caso de prueba', 'h2'),
          P('Un caso de prueba describe de forma organizada una situación que se probará, con condiciones iniciales, pasos y resultados esperados.', 'n')]
    h += T(['Campo', 'Descripción'],
           [['ID', 'Código único del caso (UAT-01, UAT-02…).'], ['Rol', 'Perfil que ejecuta el caso.'], ['Precondición', 'Estado o datos necesarios antes de comenzar.'], ['Pasos', 'Acciones que ejecutará el usuario.'],
            ['Resultado esperado', 'Qué debería ocurrir si el sistema cumple.'], ['Resultado obtenido', 'Qué ocurrió realmente durante la prueba (se registra en el Anexo D).'],
            ['Estado', 'Aprobado, rechazado o bloqueado.'], ['Evidencia', 'Captura, fecha, hora y usuario que ejecutó.']], [4, 13])
    h += [P('3.8 Casos de prueba de aceptación', 'h2'),
          P('Los 38 casos cubren los cinco roles y los requerimientos RQ01 a RQ12. Las columnas «Resultado obtenido» y «Estado» se diligencian durante la ejecución en el Anexo D.', 'n')]
    for grupo, filas in CASOS:
        h += [P(grupo, 'h3')]
        h += T(['ID', 'Rol', 'Precondición', 'Pasos', 'Resultado esperado', 'Prioridad', 'Req.'],
               [list(f) for f in filas], [1.9, 2.7, 3, 4.6, 4.6, 1.7, 1.6], fs=7.5)
    h += [P('3.9 Trazabilidad entre requerimientos y casos', 'h2')]
    h += T(['Requerimiento', 'Casos UAT'],
           [['RQ01 · Pagos y cartera', 'UAT-05, UAT-10'], ['RQ02 · PQR', 'UAT-24, UAT-25, UAT-38'], ['RQ03 · Reservas de zonas comunes', 'UAT-11, UAT-13, UAT-16'],
            ['RQ04 · Comunicación y notificaciones', 'UAT-23'], ['RQ05 · Residentes e información', 'UAT-26'], ['RQ06 · Gestión documental', 'UAT-27'],
            ['RQ07 · Reportar y verificar un pago', 'UAT-06 a UAT-09'], ['RQ08 · Reservar una zona con costo', 'UAT-12, UAT-14, UAT-15'],
            ['RQ09 · Visitas con código QR', 'UAT-17 a UAT-22, UAT-28, UAT-37'], ['RQ10 · Cobro masivo de administración', 'UAT-29, UAT-30'],
            ['RQ11 · Inventario con documentos firmados', 'UAT-33 a UAT-36'], ['RQ12 · Corrección de cuentas de cobro', 'UAT-31, UAT-32'],
            ['Acceso, permisos y sesión (transversal)', 'UAT-01 a UAT-04']], [9, 8])

    h += [P('3.10 Proceso general de las pruebas', 'h2')]
    h += T(['Etapa', 'Qué se hace en Horisoft', 'Resultado'],
           [['<b>1. Planificar</b>', 'Definir alcance, participantes, criterios, ambiente y calendario (este documento).', 'Plan aprobado por el cliente'],
            ['<b>2. Preparar</b>', 'Congelar la versión, crear el entorno y los datos ficticios, imprimir o compartir los casos y capacitar a los participantes.', 'Entorno y casos listos'],
            ['<b>3. Ejecutar</b>', 'El cliente y los usuarios realizan los escenarios por rol y observan los resultados; el equipo apoya sin guiar las respuestas.', 'Casos ejecutados'],
            ['<b>4. Registrar</b>', 'Documentar resultados, evidencias (capturas con fecha y usuario), defectos y observaciones en los Anexos D y E.', 'Registro completo'],
            ['<b>5. Cerrar</b>', 'Corregir, repetir los casos rechazados, verificar y obtener la decisión formal de aceptación (Anexo F).', 'Acta firmada']], [3, 10, 4])
    h += [P('3.11 Gestión de hallazgos', 'h2'), P('Cuando una prueba falla se sigue siempre el mismo camino:', 'n')]
    h += T(['1. Registrar el hallazgo', '2. Analizar y corregir', '3. Repetir la prueba'],
           [['Describir el caso, los pasos, los datos usados, el resultado esperado y el resultado obtenido, con evidencia (Anexo E).', 'El equipo determina la causa, prioriza el defecto según su severidad y realiza el ajuste correspondiente.', 'Se ejecuta de nuevo el caso y se verifica que la corrección funcione sin afectar otras áreas (también los casos relacionados).']], [1, 1, 1], zebra=False)
    h += T(['Severidad', 'Definición', 'Tratamiento propuesto'],
           [['<b>Crítica</b>', 'Impide completar un flujo principal o permite ver o hacer lo que el rol no debe (permisos, datos de otra copropiedad).', 'Corregir antes de continuar; bloquea la aceptación'],
            ['<b>Alta</b>', 'Falla una función importante con una alternativa difícil.', 'Corregir antes del cierre; bloquea la aceptación'],
            ['<b>Media</b>', 'Falla parcial o dato incorrecto con alternativa razonable.', 'Corregir o acordar plan en el acta'],
            ['<b>Baja</b>', 'Detalle de texto, formato o comodidad.', 'Registrar para una versión posterior']], [2.5, 9, 5.5])
    h += [P('3.12 Aceptación formal', 'h2'),
          P('Al terminar, el representante autorizado del cliente registra su decisión en el acta (Anexo F) con una de tres opciones:', 'n')] + bullets([
              '<b>Aceptado:</b> los criterios de aceptación se cumplieron.',
              '<b>Aceptado con condiciones:</b> existen defectos medios o bajos con plan, fecha y responsable acordados.',
              '<b>No aceptado:</b> hay defectos críticos o altos abiertos; se corrige y se repite la UAT de los casos afectados.'])

    # ---------------- 4. Documentos
    h += [P('4. Documentos y evidencias', 'h1'), P('La documentación permite demostrar qué se enseñó, qué se probó y qué decisión se tomó.')]
    h += T(['Capacitación', 'Aceptación del cliente'],
           [['• Plan de capacitación (este documento)<br/>• Material de apoyo: Manual de usuario, guías rápidas y video<br/>• Cronograma y responsables (sección 2.6)<br/>• Registro de asistencia (Anexo A)<br/>• Evaluación y retroalimentación (Anexos B y C)',
             '• Plan de pruebas de aceptación (este documento)<br/>• Casos y datos de prueba (sección 3.8 y entorno)<br/>• Registro de resultados (Anexo D)<br/>• Evidencias y reporte de defectos (Anexo E)<br/>• Acta de aprobación formal del cliente (Anexo F)']], [1, 1], zebra=False)
    h += [P('Las evidencias se guardan en la carpeta compartida del proyecto, con el nombre de cada documento y la fecha de la sesión.', 'nota')]

    # ---------------- 5. Riesgos
    h += [P('5. Riesgos y mitigación', 'h1'), P('No planificar la capacitación ni la aceptación genera los riesgos siguientes; el plan los atiende así:', 'n')]
    h += T(['Riesgo', 'Efecto', 'Mitigación'],
           [['Usuarios que desconocen las funciones', 'Errores operativos: comprobantes inválidos, reservas mal hechas', 'Capacitación por rol, práctica con datos de prueba y manual con solución de problemas'],
            ['Baja adopción y resistencia al cambio', 'El sistema se usa poco o se vuelve al proceso anterior', 'Sesiones cortas, apoyo de la administración, guías rápidas y refuerzo (C5)'],
            ['Requisitos importantes sin detectar antes de la puesta en uso', 'Defectos descubiertos con usuarios reales', 'UAT con casos por rol ejecutados por el cliente antes de autorizar el uso'],
            ['Conflicto sobre lo acordado y sobre qué significa aceptar', 'Disputas al final del proyecto', 'Criterios de aceptación y alcance escritos y acordados antes de ejecutar; acta firmada'],
            ['Costos por correcciones tardías, soporte y reprocesos', 'Mayor esfuerzo posterior', 'Hallazgos registrados con severidad y repetición de las pruebas afectadas'],
            ['Pruebas con datos reales o en el sistema de producción', 'Exposición de datos personales y financieros', 'Entorno autorizado separado y datos ficticios'],
            ['Cámara sin conexión segura o dispositivo inadecuado', 'No se puede escanear QR', 'Validar CP-75 antes; alternativa de ingresar el código a mano'],
            ['Funciones esperadas que no existen (pasarela de pago, correo o push)', 'Expectativas no cubiertas', 'Declarar el alcance y las exclusiones (sección 3.2) antes de iniciar'],
            ['Poca disponibilidad del cliente o de los usuarios', 'Retrasos en capacitación o UAT', 'Cronograma acordado, sesiones grabadas y grupos pequeños']], [5, 5, 7.5])

    # ---------------- 6. Ejemplo integrado
    h += [P('6. Ejemplo integrado con Horisoft', 'h1')]
    h += T(['Antes de usar', 'Durante la aceptación', 'Al finalizar'],
           [['Se capacita a residentes, vigilantes, administrativo y administrador sobre acceso, pagos, reservas, QR, PQR y comunicados.',
             'El cliente verifica que un pago aprobado descuente el saldo, que una reserva ocupe el horario y no se cruce, y que un QR sirva una sola vez.',
             'Se documentan resultados, se resuelven hallazgos y el representante autorizado registra la aceptación o las condiciones pendientes.']], [1, 1, 1], zebra=False)

    # ---------------- Anexos
    h += [PageBreak(), P('Anexo A. Registro de asistencia', 'h1')]
    h += ficha([('Sesión (C1 a C5)', ''), ('Fecha y lugar o enlace', ''), ('Modalidad', ''), ('Facilitador', '')])
    h += T(['N.º', 'Nombre', 'Rol en Horisoft', 'Firma o confirmación'], [[str(i), '', '', ''] for i in range(1, 13)], [1, 7, 4, 5])

    h += [P('Anexo B. Evaluación práctica por rol', 'h1'),
          P('El facilitador marca si el participante completó la tarea sin ayuda. Se califica en el entorno de pruebas.', 'n')]
    tareas = [('Residente', [('Reportar un pago con comprobante en una cuenta pendiente', 'Reporte «Por verificar»'), ('Reservar una zona con costo con comprobante', 'Reserva «Pendiente»'),
                             ('Generar un código QR dentro del horario permitido', 'Código «Activa»'), ('Radicar una PQR', 'PQR «Abierta»')]),
              ('Vigilante', [('Validar un código QR válido con cámara o código manual', 'Ingreso autorizado y registrado'), ('Validar de nuevo el mismo código', 'Rechazo por ya usado; no autoriza el ingreso')]),
              ('Administrativo', [('Aprobar un pago reportado después de revisar el comprobante', 'Pago «Aprobado» y saldo actualizado'), ('Rechazar un pago con motivo', 'Pago «Rechazado» con motivo'),
                                  ('Verificar o rechazar una reserva pagada', 'Reserva «Confirmada» o rechazada con horario libre'), ('Publicar un comunicado', 'Comunicado publicado')]),
              ('Administrador', [('Configurar la política de visitas', 'Valores guardados'), ('Crear un usuario y asignarle un rol', 'Usuario con su rol'), ('Consultar los intentos de QR', 'Lista de intentos con resultado')])]
    for rol, ts in tareas:
        h += [P(rol, 'h3')]
        h += T(['Tarea', 'Resultado esperado', 'Sin ayuda (Sí/No)', 'Observaciones'], [[a, b, '', ''] for a, b in ts], [6.5, 5, 2.5, 3.5])
    h += ficha([('Participante y rol', ''), ('Fecha', ''), ('Resultado', 'Aprobado [   ]    No aprobado [   ]')])

    h += [P('Anexo C. Cuestionario de comprensión y encuesta', 'h1'), P('Cuestionario de comprensión', 'h3')]
    h += T(['N.º', 'Pregunta', 'Respuesta esperada'],
           [['1', '¿Cuántas veces sirve un código QR de visita?', 'Una sola vez.'], ['2', '¿Qué formatos de comprobante se aceptan y de qué tamaño máximo?', 'JPG, PNG o PDF, de hasta 5 MB.'],
            ['3', '¿Dónde ve el residente si su pago fue aprobado o rechazado?', 'En Mis avisos y en Mis cuentas y pagos.'], ['4', '¿Qué debe escribir el administrativo al rechazar un pago?', 'El motivo, que es obligatorio.'],
            ['5', '¿Qué pasa con el horario cuando se rechaza una reserva pagada?', 'Se libera y queda disponible para otros residentes.'], ['6', '¿Quién puede configurar la política de visitas?', 'Solo el Administrador.'],
            ['7', 'Si el sistema muestra «ya usado» al validar un QR, ¿qué hace el vigilante?', 'No autoriza el ingreso; el residente debe generar un código nuevo.'],
            ['8', '¿Para qué sirve Marcar como pagada y qué exige?', 'Registrar un pago por el saldo restante; exige método y nota, y queda en auditoría.']], [1, 9, 7])
    h += [P('Encuesta de retroalimentación (1 = muy en desacuerdo, 5 = muy de acuerdo)', 'h3')]
    h += T(['N.º', 'Afirmación', '1', '2', '3', '4', '5'],
           [['1', 'Los contenidos fueron claros y útiles para mi trabajo.', '', '', '', '', ''], ['2', 'Pude practicar las tareas de mi rol en el entorno de pruebas.', '', '', '', '', ''],
            ['3', 'El manual de usuario me ayudaría a resolver dudas sin pedir ayuda.', '', '', '', '', ''], ['4', 'El ritmo y la duración de la sesión fueron adecuados.', '', '', '', '', ''],
            ['5', 'Me siento capaz de usar Horisoft en mi trabajo diario.', '', '', '', '', '']], [1, 10, 1.2, 1.2, 1.2, 1.2, 1.2])
    h += T(None, [['¿Qué temas necesitan refuerzo? ¿Qué errores o dudas tuvo?', '']], [8, 9], zebra=False)

    h += [P('Anexo D. Registro de resultados de la UAT', 'h1'),
          P('Ejecución: fecha ______  Versión del sistema: ______  Representante del cliente: ______________________', 'n')]
    todos = [c[0] for _, fs in CASOS for c in fs]
    h += T(['ID', 'Fecha', 'Ejecutó (rol)', 'Resultado obtenido', 'Estado', 'Evidencia / defecto'], [[i, '', '', '', '', ''] for i in todos], [1.6, 2, 2.8, 6, 2.2, 3.4], fs=8)
    h += [P('Estado: Aprobado, Rechazado o Bloqueado.', 'nota')]

    h += [P('Anexo E. Reporte de defecto', 'h1')]
    h += ficha([('ID del defecto', 'DEF-___'), ('Caso UAT relacionado', ''), ('Fecha y reportado por', ''), ('Severidad', 'Crítica [   ]  Alta [   ]  Media [   ]  Baja [   ]'),
                ('Pasos para reproducir', '<br/><br/>'), ('Datos usados', ''), ('Resultado esperado', ''), ('Resultado obtenido', ''),
                ('Evidencia', 'Captura o archivo: '), ('Responsable de la corrección', ''), ('Estado', 'Abierto [   ]  En corrección [   ]  Corregido [   ]  Verificado [   ]  Cerrado [   ]'),
                ('Repetición de la prueba', 'Fecha: ______  Resultado: ______')])

    bloque = [P('Anexo F. Acta de aceptación del cliente', 'h1')]
    bloque += ficha([('Lugar y fecha', ''), ('Sistema y versión', 'Horisoft · kit de entrega: ______'), ('Alcance probado', 'Casos UAT-01 a UAT-38 (RQ01 a RQ12)'),
                     ('Resumen de resultados', 'Ejecutados: ___   Aprobados: ___   Rechazados: ___   Bloqueados: ___'), ('Defectos abiertos', 'Críticos: ___  Altos: ___  Medios: ___  Bajos: ___'),
                     ('Condiciones pendientes', '<br/><br/>'), ('Decisión', 'Aceptado [   ]     Aceptado con condiciones [   ]     No aceptado [   ]'), ('Observaciones', '<br/><br/>')])
    bloque += T(['Representante del cliente', 'Equipo de desarrollo y QA'],
                [['Nombre: ____________________<br/>Cargo: _____________________<br/><br/><br/>Firma: ____________________', 'Nombre: ____________________<br/>Rol: ________________________<br/><br/><br/>Firma: ____________________']], [1, 1], zebra=False)
    h += [KeepTogether(bloque)]
    doc.multiBuild_h = h
    return doc, h


if __name__ == '__main__':
    destino = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / 'docs' / 'Plan_Capacitacion_y_Pruebas_Aceptacion_Horisoft.pdf'
    documento, historia = construir(destino)
    # La portada usa su plantilla; el resto, la de cuerpo.
    from reportlab.platypus import NextPageTemplate
    historia.insert(0, NextPageTemplate('cuerpo'))
    documento.multiBuild(historia)
    print('Generado', destino)
