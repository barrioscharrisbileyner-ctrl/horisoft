#!/usr/bin/env python3
"""Genera el PDF «Modelo Canvas del emprendimiento» de Horisoft (evidencia GA10-240201529-AA2-EV02).

Incluye el Lean Canvas (los nueve elementos de la guía) y el Modelo CANVAS sobre la plantilla del SENA,
con su análisis por áreas, viabilidad preliminar y plan de validación.

    python scripts/generar_canvas.py <plantilla_modelo_canvas.pdf> [salida.pdf]
"""
import io
import sys
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as lienzo
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, NextPageTemplate, PageBreak, PageTemplate, Paragraph, Spacer, Table,
                                TableStyle)

FUENTES = Path('/usr/share/fonts/truetype/liberation')
for nombre, archivo in [('LS', 'LiberationSans-Regular'), ('LS-B', 'LiberationSans-Bold'), ('LS-I', 'LiberationSans-Italic'),
                        ('LS-BI', 'LiberationSans-BoldItalic')]:
    pdfmetrics.registerFont(TTFont(nombre, str(FUENTES / f'{archivo}.ttf')))
pdfmetrics.registerFontFamily('LS', normal='LS', bold='LS-B', italic='LS-I', boldItalic='LS-BI')

NAVY = colors.HexColor('#0B1F5C')
VERDE = colors.HexColor('#39A900')
VERDE_OSC = colors.HexColor('#2F7D1A')
GRIS = colors.HexColor('#64748B')
FECHA = '19 de noviembre de 2026'
EQUIPO = ['Bileyner de Jesús Barrios Charris', 'Karen Tatiana Prieto Martínez', 'Santiago Palma Hospital',
          'Fredy Samuel Imbachi Fernández', 'Camilo Alberto González Quintero']
ANCHO = 17 * cm

E = {
    'n': ParagraphStyle('n', fontName='LS', fontSize=10, leading=14, spaceAfter=6),
    'b': ParagraphStyle('b', fontName='LS', fontSize=10, leading=14, leftIndent=14, bulletIndent=2, spaceAfter=3),
    'h1': ParagraphStyle('h1', fontName='LS-B', fontSize=18, leading=22, textColor=NAVY, spaceBefore=2, spaceAfter=10, keepWithNext=1),
    'h2': ParagraphStyle('h2', fontName='LS-B', fontSize=12.5, leading=16, textColor=VERDE_OSC, spaceBefore=10, spaceAfter=5, keepWithNext=1),
    'c': ParagraphStyle('c', fontName='LS', fontSize=8.5, leading=11),
    'ch': ParagraphStyle('ch', fontName='LS-B', fontSize=8.5, leading=11, textColor=colors.white),
    'nota': ParagraphStyle('nota', fontName='LS-I', fontSize=9, leading=12, textColor=GRIS, spaceAfter=6),
    'centro': ParagraphStyle('centro', fontName='LS', fontSize=11, leading=15, alignment=TA_CENTER, spaceAfter=4),
}


def P(t, e='n'):
    return Paragraph(t, E[e])


def bullets(items):
    return [Paragraph(i, E['b'], bulletText='•') for i in items]


def T(enc, filas, anchos, fs=None):
    total = sum(anchos)
    cw = [ANCHO * a / total for a in anchos]
    est, esth = E['c'], E['ch']
    if fs:
        est = ParagraphStyle('cx', parent=E['c'], fontSize=fs, leading=fs + 2.5)
    datos = [[Paragraph(h, esth) for h in enc]] if enc else []
    datos += [[Paragraph(str(c), est) for c in f] for f in filas]
    t = Table(datos, colWidths=cw, repeatRows=1 if enc else 0)
    estilo = [('VALIGN', (0, 0), (-1, -1), 'TOP'), ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#CBD5E1')),
              ('LEFTPADDING', (0, 0), (-1, -1), 5), ('RIGHTPADDING', (0, 0), (-1, -1), 5), ('TOPPADDING', (0, 0), (-1, -1), 3.5),
              ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5)]
    if enc:
        estilo.append(('BACKGROUND', (0, 0), (-1, 0), NAVY))
    for i in range(1 if enc else 0, len(datos)):
        if (i % 2 == 0) == bool(enc):
            estilo.append(('BACKGROUND', (0, i), (-1, i), colors.HexColor('#F1F5F9')))
    t.setStyle(TableStyle(estilo))
    return [t, Spacer(1, 8)]


def caja(texto):
    t = Table([[Paragraph(texto, E['c'])]], colWidths=[ANCHO])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#EAF4E6')), ('LINEBEFORE', (0, 0), (0, -1), 3, VERDE),
                           ('LEFTPADDING', (0, 0), (-1, -1), 9), ('TOPPADDING', (0, 0), (-1, -1), 6), ('BOTTOMPADDING', (0, 0), (-1, -1), 6)]))
    return [t, Spacer(1, 8)]


# ---------------------------------------------------------------- texto que se ajusta a un recuadro
def ajustar(c, textos, x, y_sup, w, h, max_pt=7.6, min_pt=5.2, color=colors.HexColor('#0F172A'), pad=4):
    """Dibuja viñetas dentro de un recuadro (x, y_sup hacia abajo) reduciendo la letra hasta que quepan."""
    pt = max_pt
    while pt >= min_pt:
        est = ParagraphStyle('aj', fontName='LS', fontSize=pt, leading=pt * 1.22, leftIndent=7, bulletIndent=0, spaceAfter=pt * 0.35, textColor=color)
        parrafos = [Paragraph(t, est, bulletText='•') for t in textos]
        alturas = [p.wrap(w - 2 * pad, h)[1] + est.spaceAfter for p in parrafos]
        if sum(alturas) <= h - pad:
            y = y_sup - pad
            for p, al in zip(parrafos, alturas):
                p.drawOn(c, x + pad, y - al + est.spaceAfter)
                y -= al
            return pt
        pt -= 0.2
    raise ValueError(f'No cabe el texto en el recuadro: {textos[0][:40]}')


# ---------------------------------------------------------------- Lean Canvas
LEAN = {
    'problema': (1, 'Problema', [
        'Cartera y pagos manuales: comprobantes dispersos en chats, sin verificación ni trazabilidad.',
        'Reservas de zonas comunes con cruces y conflictos entre vecinos.',
        'Visitas controladas con libros o llamadas, sin un registro confiable.',
        'Comunicados y PQR en grupos de WhatsApp, sin seguimiento.']),
    'alternativas': (None, 'Alternativas existentes', ['Excel y cuadernos', 'Grupos de WhatsApp', 'Software contable genérico', 'Plataformas de administración de PH']),
    'solucion': (2, 'Solución', [
        '<b>Pagos:</b> el residente reporta con comprobante; el administrativo aprueba o rechaza y el saldo se actualiza.',
        '<b>Reservas:</b> horario bloqueado, sin cruces, con verificación de comprobante.',
        '<b>Visitas:</b> código QR de un solo uso, validado en portería.',
        '<b>Además:</b> comunicados, PQR, avisos, roles y auditoría.']),
    'metricas': (3, 'Métricas clave', [
        'Copropiedades y unidades activas', '% de pagos reportados en la plataforma', 'Tiempo de verificación de un pago',
        'Reservas y QR validados por mes', 'Retención mensual y NPS', 'Ingreso mensual recurrente']),
    'uvp': (4, 'Propuesta única de valor', [
        '<b>Toda la administración de tu conjunto en un solo lugar:</b> pagos verificados, reservas sin cruces y visitas con QR, con trazabilidad desde el primer día.',
        'Para el administrador: cartera ordenada y menos llamadas.', 'Para el residente: resolver desde el celular, sin filas.',
        'Para el vigilante: validar una visita en segundos.']),
    'concepto': (None, 'Concepto de alto nivel', ['El «todo en uno» para administrar conjuntos residenciales']),
    'ventaja': (5, 'Ventaja injusta', [
        'Sistema ya construido y probado, con roles, auditoría y bloqueos contra doble pago, doble reserva y doble uso de QR.',
        'Conocimiento directo del dominio de la propiedad horizontal local.', 'Costo de operación bajo: equipo propio y tecnología abierta.',
        '<i>A construir:</i> datos, alianzas con administradoras y reputación.']),
    'canales': (6, 'Canales', [
        'Demostraciones directas a administradores', 'Alianzas con empresas administradoras y asesores', 'Referidos entre administradores',
        'Sitio web y redes sociales', 'Piloto gratuito para el primer conjunto']),
    'segmento': (7, 'Segmento de clientes', [
        '<b>Quien paga:</b> administradores de conjuntos y edificios; empresas administradoras con varias copropiedades.',
        '<b>Quien usa:</b> residentes, vigilantes y proveedores.']),
    'iniciales': (None, 'Clientes iniciales', ['Conjuntos pequeños y medianos de Cartagena y Bolívar cuyo administrador hoy usa Excel y WhatsApp']),
    'costos': (8, 'Estructura de costos', [
        '<b>Más importantes:</b> tiempo del equipo (desarrollo y soporte), servidor y copias de seguridad, almacenamiento de comprobantes.',
        '<b>Una sola vez:</b> desarrollo inicial, constitución legal, términos y política de datos personales.',
        '<b>Recurrentes:</b> dominio y certificado HTTPS, herramientas, soporte y capacitación por copropiedad.',
        '<b>Comercial:</b> demostraciones, material y presencia en redes.']),
    'ingresos': (9, 'Flujos de ingresos', [
        '<b>Suscripción mensual</b> por unidad residencial (plan base): la fuente principal.',
        '<b>Pago único</b> por implementación y capacitación.',
        '<b>Módulos futuros:</b> pasarela de pago, notificaciones por correo o WhatsApp y app móvil completa.',
        '<b>Plan para administradoras</b> con varias copropiedades.']),
}


class LeanCanvas(Flowable):
    ancho, alto = 786, 468

    def wrap(self, aw, ah):
        return self.ancho, self.alto

    def caja(self, x, y, w, h, clave, relleno=None):
        c = self.canv
        num, titulo, textos = LEAN[clave]
        if relleno:
            c.setFillColor(relleno)
            c.rect(x, y, w, h, stroke=0, fill=1)
        c.setStrokeColor(NAVY)
        c.setLineWidth(0.9)
        c.rect(x, y, w, h, stroke=1, fill=0)
        cx = x + 9
        if num:
            c.setFillColor(VERDE)
            c.circle(x + 11, y + h - 11, 6.5, stroke=0, fill=1)
            c.setFillColor(colors.white)
            c.setFont('LS-B', 8)
            c.drawCentredString(x + 11, y + h - 13.8, str(num))
            cx = x + 21
        c.setFillColor(NAVY)
        c.setFont('LS-B', 8.6)
        c.drawString(cx, y + h - 14, titulo)
        ajustar(c, textos, x, y + h - 19, w, h - 19, max_pt=9)

    def draw(self):
        W, H = self.ancho, self.alto
        cw = W / 5
        fila_sup = H * 0.72
        yb = H - fila_sup
        # columnas superiores: (alto de la caja principal en proporción)
        self.caja(0, yb + fila_sup * 0.40, cw, fila_sup * 0.60, 'problema')
        self.caja(0, yb, cw, fila_sup * 0.40, 'alternativas', relleno=colors.HexColor('#F1F5F9'))
        self.caja(cw, yb + fila_sup * 0.46, cw, fila_sup * 0.54, 'solucion')
        self.caja(cw, yb, cw, fila_sup * 0.46, 'metricas')
        self.caja(2 * cw, yb + fila_sup * 0.22, cw, fila_sup * 0.78, 'uvp')
        self.caja(2 * cw, yb, cw, fila_sup * 0.22, 'concepto', relleno=colors.HexColor('#F1F5F9'))
        self.caja(3 * cw, yb + fila_sup * 0.5, cw, fila_sup * 0.5, 'ventaja')
        self.caja(3 * cw, yb, cw, fila_sup * 0.5, 'canales')
        self.caja(4 * cw, yb + fila_sup * 0.38, cw, fila_sup * 0.62, 'segmento')
        self.caja(4 * cw, yb, cw, fila_sup * 0.38, 'iniciales', relleno=colors.HexColor('#F1F5F9'))
        self.caja(0, 0, W / 2, yb, 'costos')
        self.caja(W / 2, 0, W / 2, yb, 'ingresos')


# ---------------------------------------------------------------- Modelo CANVAS sobre la plantilla del SENA
# Celdas de la plantilla (coordenadas de la página sin girar, origen arriba a la izquierda).
CELDAS = {
    'socios': ((110, 617.4, 445.5, 760.4), 34, [
        'Proveedores de nube y hosting: servidor, copias de seguridad y HTTPS',
        'Empresas administradoras de PH y asesores de copropiedades (alianza comercial)',
        'Pasarelas de pago y operadores de correo o WhatsApp (módulos futuros)',
        'Proveedores de portería y seguridad (cámaras, control de acceso)',
        'SENA y ecosistema de emprendimiento: asesoría y contactos',
        'Asesoría legal y contable: datos personales y contratos']),
    'actividades': ((110, 472.8, 277.3, 617.4), 38, [
        'Desarrollo y mantenimiento del sistema', 'Soporte y capacitación a los usuarios',
        'Implementación en cada copropiedad: datos iniciales, roles y pruebas', 'Ventas: demostraciones y pilotos',
        'Seguridad, copias de seguridad y cumplimiento de datos personales']),
    'recursos': ((277.3, 472.8, 445.5, 617.4), 38, [
        'Plataforma Horisoft: código, base de datos y manuales', 'Equipo de desarrollo de cinco personas',
        'Servidor y servicios en la nube', 'Documentación, guías y marca', 'Conocimiento del dominio de la propiedad horizontal']),
    'propuesta': ((110, 328.3, 445.5, 472.8), 34, [
        '<b>Administrador:</b> cartera verificada, reservas sin cruces y visitas con trazabilidad en un solo sistema.',
        '<b>Residente:</b> reportar pagos, reservar y autorizar visitas sin llamadas ni filas.',
        '<b>Vigilante:</b> validar visitas con un QR de un solo uso.',
        '<b>Problemas que ayudamos a resolver:</b> pagos manuales, cruces de reservas, control de visitantes y comunicación dispersa.',
        '<b>Necesidades que satisfacemos:</b> orden, transparencia, ahorro de tiempo y control por roles.',
        '<b>Paquete:</b> suscripción más implementación y capacitación.']),
    'relaciones': ((110, 183.7, 277.3, 328.3), 50, [
        'Acompañamiento personal en la implementación', 'Soporte por correo y WhatsApp',
        'Autoservicio: manual de usuario y guías rápidas', 'Seguimiento periódico y recolección de mejoras',
        'Costo bajo: incluido en la suscripción']),
    'canales': ((277.3, 183.7, 445.5, 328.3), 30, [
        'Demostraciones directas a administradores', 'Alianzas con empresas administradoras', 'Referidos entre administradores',
        'Sitio web y redes sociales', 'Piloto gratuito para el primer conjunto', 'Hoy: contacto directo. Más eficaces: referidos y demostraciones.']),
    'segmentos': ((110, 39.4, 445.5, 183.7), 34, [
        '<b>Quien paga:</b> administradores de conjuntos y edificios; empresas administradoras con varias copropiedades.',
        '<b>Quien usa:</b> residentes, vigilantes y proveedores.',
        '<b>Primer foco:</b> conjuntos pequeños y medianos de Cartagena y Bolívar.']),
    'costos': ((445.5, 405.0, 574.0, 760.4), 24, [
        '<b>Más importantes:</b> tiempo del equipo (desarrollo y soporte), servidor y copias de seguridad, almacenamiento de comprobantes.',
        '<b>Recursos más caros:</b> infraestructura y herramientas. <b>Actividades más caras:</b> soporte, implementación y ventas.',
        '<b>Una sola vez:</b> desarrollo inicial, constitución legal y política de datos. <b>Comercial:</b> demostraciones y redes.']),
    'ingresos': ((445.5, 39.4, 574.0, 405.0), 24, [
        '<b>Suscripción mensual por unidad residencial:</b> la fuente principal.',
        '<b>Pago único</b> por implementación y capacitación.',
        '<b>Módulos futuros:</b> pasarela de pago, notificaciones y app móvil completa.',
        '<b>Plan para administradoras</b> con varias copropiedades.',
        'Hoy se paga por hojas de cálculo, software contable y tiempo del administrador. Forma de pago preferida: hipótesis por validar.']),
}


def rellenar_plantilla(ruta_plantilla):
    """Devuelve una página de la plantilla del SENA con el contenido, girada para leerse en horizontal."""
    lector = PdfReader(str(ruta_plantilla))
    pagina = lector.pages[1]
    alto = float(pagina.mediabox.height)
    buf = io.BytesIO()
    c = lienzo.Canvas(buf, pagesize=(float(pagina.mediabox.width), alto))
    for clave, ((x0, t, x1, b), pad_sup, textos) in CELDAS.items():
        y0, y1 = alto - b, alto - t          # a coordenadas de reportlab
        c.saveState()
        c.translate(x1, y0)
        c.rotate(90)                           # el texto de la plantilla se lee de abajo hacia arriba
        largo, ancho = y1 - y0, x1 - x0        # eje del texto y apilado de líneas
        ajustar(c, textos, 0, ancho - pad_sup, largo, ancho - pad_sup, max_pt=8.4, min_pt=4.8, color=NAVY, pad=5)
        c.restoreState()
    # El título de la plantilla se reemplaza por el del emprendimiento.
    c.setFillColor(colors.white)
    c.rect(46, alto - 525, 40, 255, stroke=0, fill=1)
    c.saveState()
    c.translate(70, alto - 397 - 100)
    c.rotate(90)
    c.setFillColor(NAVY)
    c.setFont('LS-B', 17)
    c.drawString(0, 0, 'Modelo CANVAS · Horisoft')
    c.restoreState()
    c.save()
    buf.seek(0)
    pagina.merge_page(PdfReader(buf).pages[0])
    pagina.rotate(90)
    return pagina


# ---------------------------------------------------------------- documento
class Doc(BaseDocTemplate):
    def __init__(self, ruta):
        super().__init__(str(ruta), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2.2 * cm, bottomMargin=2 * cm,
                         title='Modelo Canvas del emprendimiento · Horisoft', author='Equipo Horisoft',
                         subject='GA10-240201529-AA2-EV02 · Lean Canvas y Modelo CANVAS')
        v = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id='v')
        ap = landscape(A4)
        h = Frame(28, 40, ap[0] - 56, ap[1] - 100, id='h', leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates([PageTemplate(id='portada', frames=[v], onPage=lambda c, d: None),
                               PageTemplate(id='cuerpo', frames=[v], onPage=self.pie),
                               PageTemplate(id='lean', frames=[h], pagesize=ap, onPage=self.pie_lean),
                               PageTemplate(id='marcador', frames=[h], pagesize=ap, onPage=lambda c, d: None)])

    def pie(self, c, d):
        c.saveState()
        c.setFont('LS', 8)
        c.setFillColor(GRIS)
        c.drawString(2 * cm, A4[1] - 1.4 * cm, 'Horisoft · Modelo Canvas del emprendimiento')
        c.setStrokeColor(VERDE)
        c.setLineWidth(1.2)
        c.line(2 * cm, A4[1] - 1.55 * cm, A4[0] - 2 * cm, A4[1] - 1.55 * cm)
        c.drawCentredString(A4[0] / 2, 1.1 * cm, f'GA10-240201529-AA2-EV02 · {FECHA} · Página {d.page}')
        c.restoreState()

    def pie_lean(self, c, d):
        ap = landscape(A4)
        c.saveState()
        c.setFont('LS-B', 15)
        c.setFillColor(NAVY)
        c.drawString(28, ap[1] - 38, 'Lean Canvas · Horisoft')
        c.setFont('LS', 9)
        c.setFillColor(GRIS)
        c.drawString(28, ap[1] - 52, 'Análisis de oportunidades para emprender · los números verdes siguen el orden de los nueve elementos de la guía')
        c.drawCentredString(ap[0] / 2, 18, f'GA10-240201529-AA2-EV02 · {FECHA} · Página {d.page}')
        c.restoreState()


def construir(ruta_salida):
    doc = Doc(ruta_salida)
    h = [NextPageTemplate('cuerpo')]
    # --- portada
    h += [Spacer(1, 3.4 * cm), P('<font color="#64748B"><b>SERVICIO NACIONAL DE APRENDIZAJE · SENA · REGIONAL QUINDÍO</b></font>', 'centro'), Spacer(1, 1.2 * cm),
          Paragraph('Modelo Canvas del emprendimiento', ParagraphStyle('pt', fontName='LS-B', fontSize=29, leading=35, alignment=TA_CENTER, textColor=NAVY, spaceAfter=10)),
          Paragraph('Horisoft · Administración de propiedad horizontal', ParagraphStyle('ps', fontName='LS', fontSize=15, leading=20, alignment=TA_CENTER, textColor=VERDE_OSC, spaceAfter=26)),
          P('<b>Evidencia GA10-240201529-AA2-EV02</b>', 'centro'), P('Lean Canvas y Modelo CANVAS del emprendimiento', 'centro'), Spacer(1, 1.2 * cm),
          P(f'<b>{FECHA}</b>', 'centro'), Spacer(1, 1.2 * cm), P('<font color="#64748B"><b>Equipo emprendedor</b></font>', 'centro')] + [P(n, 'centro') for n in EQUIPO]
    h.append(PageBreak())

    # --- 1. El emprendimiento
    h += [P('1. El emprendimiento', 'h1'),
          P('Horisoft es un sistema web para administrar propiedades horizontales (conjuntos residenciales y edificios). Nació como proyecto formativo de Análisis y Desarrollo de Software y hoy es también una oportunidad de negocio: una plataforma por suscripción que ordena la cartera, las reservas de zonas comunes, las visitas y la comunicación de una copropiedad.'),
          P('Qué existe hoy', 'h2')] + bullets([
              'Sistema web funcional con cinco roles (Administrador, Administrativo, Residente, Vigilante y Proveedor), cuentas de cobro, reporte y verificación de pagos con comprobante, reservas sin cruces, visitas con código QR de un solo uso, comunicados, PQR y auditoría.',
              'Aplicación Android complementaria (inicio de sesión, zonas y reservas), manual de usuario, manual técnico, casos de uso, diagrama de clases y plan de capacitación y pruebas de aceptación.',
              'Pruebas técnicas automatizadas (148 pruebas Django en la última ejecución registrada, del 10 de noviembre de 2026).'])
    h += [P('Qué todavía no existe', 'h2')] + bullets([
        'Pasarela de pago electrónica, notificaciones por correo o push y recibo de pago digital: están fuera del alcance actual y se tratan como módulos futuros.',
        'Validación con clientes reales: ninguna copropiedad lo usa todavía; por eso el modelo se presenta como un conjunto de hipótesis por validar (sección 6).'])
    h += [P('Las cuatro áreas del modelo', 'h2'),
          P('La guía resume el modelo en cuatro áreas. Así se reparten los elementos de cada matriz:', 'n')]
    h += T(['Área', 'Pregunta que responde', 'Lean Canvas', 'Modelo CANVAS'],
           [['<b>Clientes</b>', '¿Para quién creamos valor y cómo llegamos a ellos?', 'Segmento de clientes · Canales', 'Segmentos de clientes · Relaciones con los clientes · Canales'],
            ['<b>Oferta</b>', '¿Qué problema resolvemos y qué ofrecemos?', 'Problema · Solución · Propuesta única de valor', 'Propuesta de valor'],
            ['<b>Infraestructura</b>', '¿Qué necesitamos para entregar la oferta y cómo sabemos que funciona?', 'Ventaja injusta · Métricas clave', 'Socios clave · Actividades clave · Recursos clave'],
            ['<b>Viabilidad económica</b>', '¿Cuánto cuesta y cómo genera dinero?', 'Estructura de costos · Flujos de ingresos', 'Estructura de costos · Fuente de ingresos']], [3, 5.5, 4.5, 5.5])

    # --- 2. Lean Canvas (horizontal)
    h += [NextPageTemplate('lean'), PageBreak(), LeanCanvas(), NextPageTemplate('cuerpo'), PageBreak()]

    # --- 3. Análisis de los nueve elementos
    h += [P('2. Análisis de los nueve elementos del Lean Canvas', 'h1')]
    h += T(['N.º', 'Elemento', 'Análisis', 'Supuesto que hay que validar'],
           [['1', '<b>Problema</b>', 'Los administradores de propiedad horizontal gestionan pagos, reservas, visitas y comunicados con herramientas separadas. El dolor más visible es la cartera: los comprobantes llegan por chat y nadie puede demostrar quién pagó qué y cuándo. Las reservas y las visitas generan conflictos cuando no hay un registro único.', 'Los administradores perciben estos problemas como urgentes y no solo como molestias.'],
            ['2', '<b>Solución</b>', 'Un solo sistema con control por roles: el residente reporta el pago con comprobante, el administrativo lo verifica y el saldo se actualiza; las reservas bloquean el horario; las visitas usan un QR de un solo uso; todo queda en auditoría.', 'Los residentes y vigilantes adoptan el flujo sin capacitación extensa.'],
            ['3', '<b>Métricas clave</b>', 'Se miden adopción (copropiedades y unidades activas, % de pagos reportados en la plataforma), eficiencia (tiempo de verificación, reservas y QR validados) y negocio (retención, NPS e ingreso mensual recurrente).', 'Un piloto produce datos suficientes en dos meses.'],
            ['4', '<b>Propuesta única de valor</b>', 'Toda la administración de la copropiedad en un solo lugar, con trazabilidad desde el primer día. Se diferencia de una hoja de cálculo por los controles (roles, auditoría, un solo uso del QR) y de un software contable por cubrir la vida diaria del conjunto.', 'El administrador valora más el orden y la trazabilidad que el precio más bajo.'],
            ['5', '<b>Ventaja injusta</b>', 'Hoy es una ventaja modesta: producto ya construido y probado, conocimiento del dominio local y bajo costo de operación. Lo que sí será difícil de copiar es lo que se construya con el uso: datos, alianzas con administradoras y reputación.', 'Las alianzas con administradoras se logran con un piloto exitoso.'],
            ['6', '<b>Canales</b>', 'Demostraciones directas, alianzas con empresas administradoras, referidos y presencia en redes. Un piloto gratuito reduce la barrera de entrada del primer conjunto.', 'Los referidos entre administradores son el canal más barato y eficaz.'],
            ['7', '<b>Segmento de clientes</b>', 'Paga el administrador (o la empresa administradora); usan el sistema residentes, vigilantes y proveedores. El primer foco son conjuntos pequeños y medianos de Cartagena y Bolívar con administración que hoy usa Excel y WhatsApp.', 'Existe un grupo de conjuntos dispuesto a cambiar de herramienta este año.'],
            ['8', '<b>Estructura de costos</b>', 'El costo dominante es el tiempo del equipo (desarrollo, soporte y ventas). La infraestructura es barata y crece poco con cada copropiedad. Hay costos únicos legales y de implementación.', 'El soporte por copropiedad es manejable con autoservicio y manuales.'],
            ['9', '<b>Flujos de ingresos</b>', 'Suscripción mensual por unidad residencial como ingreso recurrente, pago único por implementación y capacitación, y módulos adicionales cuando existan (pasarela de pago, notificaciones, app completa).', 'Las copropiedades aceptan pagar por unidad al mes y los módulos futuros justifican un cobro adicional.']], [0.8, 3, 9.3, 4.5], fs=8)

    # --- 4. Marcador del Modelo CANVAS (se reemplaza por la plantilla del SENA)
    h += [NextPageTemplate('marcador'), PageBreak(), Spacer(1, 1), NextPageTemplate('cuerpo'), PageBreak()]

    # --- 5. Análisis por áreas
    h += [P('3. Análisis por áreas del modelo', 'h1'),
          P('Clientes', 'h2'),
          P('El cliente que paga y el usuario que usa son personas distintas. El administrador compra para ordenar su trabajo y para responder ante los copropietarios; el residente y el vigilante usan el sistema todos los días y deciden si se adopta. Por eso la relación con el cliente combina acompañamiento personal en la implementación con autoservicio (manuales y guías) para que el soporte no crezca a la misma velocidad que las ventas. Llegar al primer conjunto requiere confianza: demostración, piloto gratuito y referencias.'),
          P('Oferta', 'h2'),
          P('La oferta resuelve cuatro problemas concretos (cartera, reservas, visitas y comunicación) con un conjunto de funciones ya construido. Su fortaleza es la integración: un pago aprobado actualiza el saldo y avisa al residente; una reserva con costo se confirma con el comprobante; un QR sirve una sola vez. Su debilidad es el alcance: no tiene pasarela de pago ni notificaciones externas, algo que otros productos del mercado sí ofrecen. Conviene declararlo desde la venta y planear esos módulos como segunda etapa.'),
          P('Infraestructura', 'h2'),
          P('El modelo necesita pocos recursos físicos: un servidor, copias de seguridad, un certificado HTTPS y un equipo que mantenga el sistema. Las actividades críticas son el desarrollo, la implementación en cada copropiedad y el soporte. Los socios clave son los proveedores de nube, las empresas administradoras (que multiplican la llegada a copropiedades) y, a futuro, pasarelas de pago. La seguridad y el manejo de datos personales no son un extra: los comprobantes y datos de residentes obligan a cumplir la Ley 1581 de 2012 (protección de datos personales).'),
          P('Viabilidad económica', 'h2'),
          P('El ingreso recurrente por unidad permite crecer con la cantidad de copropiedades sin aumentar mucho el costo de infraestructura; el costo dominante es el tiempo del equipo. La sección siguiente muestra con supuestos explícitos cuántas copropiedades hacen falta para que el negocio sea sostenible.')]

    # --- 6. Viabilidad económica preliminar
    h += [P('4. Viabilidad económica preliminar', 'h1'),
          P('Los valores siguientes son <b>supuestos de trabajo</b> para ilustrar el modelo; no son datos de mercado. Se corrigen con las entrevistas y el piloto de la sección 6.', 'n')]
    h += T(['Supuesto', 'Valor de trabajo'],
           [['Precio de referencia', 'COP 3.000 por unidad residencial al mes'], ['Tamaño promedio de una copropiedad', '100 unidades'],
            ['Ingreso mensual por copropiedad', 'COP 300.000 (100 unidades × COP 3.000)'], ['Pago único de implementación y capacitación', 'COP 500.000 por copropiedad'],
            ['Costo mensual de infraestructura', 'COP 150.000 base más COP 10.000 por copropiedad (servidor, copias, comprobantes, dominio y certificado)']], [6, 11])
    h += [P('Escenarios ilustrativos de ingreso mensual recurrente', 'h2')]
    h += T(['Copropiedades', 'Ingreso mensual', 'Infraestructura', 'Margen antes del trabajo del equipo'],
           [['5', 'COP 1.500.000', 'COP 200.000', 'COP 1.300.000'], ['10', 'COP 3.000.000', 'COP 250.000', 'COP 2.750.000'],
            ['20', 'COP 6.000.000', 'COP 350.000', 'COP 5.650.000'], ['50', 'COP 15.000.000', 'COP 650.000', 'COP 14.350.000']], [3, 4.5, 4.5, 5])
    h += caja('<b>Lectura:</b> la infraestructura casi no limita el negocio; lo que decide la viabilidad es cuánto tiempo de soporte, implementación y ventas exige cada copropiedad. Los márgenes no descuentan el trabajo del equipo, la publicidad ni los impuestos. El precio por unidad es la hipótesis más sensible y la primera que se debe validar.')
    h += [P('Consideraciones legales', 'h2')] + bullets([
        '<b>Ley 675 de 2001</b> (régimen de propiedad horizontal): define las funciones del administrador y de la asamblea; el sistema debe apoyar esas funciones y no reemplazar decisiones que corresponden a la asamblea.',
        '<b>Ley 1581 de 2012</b> (protección de datos personales): se requieren política de tratamiento de datos, autorización de los titulares y medidas de seguridad para los datos de residentes y los comprobantes.',
        'Contrato de servicio con términos claros de soporte, disponibilidad y propiedad de los datos de cada copropiedad.'])

    # --- 7. Riesgos y validación
    h += [P('5. Riesgos', 'h1')]
    h += T(['Riesgo', 'Efecto', 'Respuesta'],
           [['Competencia de plataformas de administración de PH ya conocidas', 'El cliente no ve razón para cambiar', 'Enfocar a conjuntos pequeños y medianos, piloto gratuito y diferenciar por trazabilidad y costo'],
            ['Baja adopción de residentes y vigilantes', 'El administrador no recupera el beneficio', 'Capacitación por rol, guías rápidas y seguimiento (plan de capacitación)'],
            ['Soporte que crece más rápido que las ventas', 'Se agota el tiempo del equipo', 'Autoservicio, manuales y límites claros de soporte en el contrato'],
            ['Fallas de seguridad o fuga de datos personales', 'Daño reputacional y sanciones', 'Control por roles, auditoría, copias de seguridad, HTTPS y política de datos'],
            ['Funciones esperadas que aún no existen (pasarela de pago, correo o push)', 'Pérdida de ventas', 'Declarar el alcance y planear esos módulos en una segunda etapa'],
            ['Dependencia de un equipo pequeño', 'Retrasos y rotación', 'Documentación completa, pruebas automatizadas y reparto de responsabilidades']], [5.5, 4.5, 7])
    h += [P('6. Plan de validación de las hipótesis', 'h1'),
          P('Un modelo de negocio es un conjunto de hipótesis. Cada una se prueba con un experimento corto y un criterio de éxito definido antes de empezar.', 'n')]
    h += T(['Hipótesis', 'Experimento', 'Criterio de éxito'],
           [['H1. Los administradores sufren por pagos, reservas y visitas manuales', 'Entrevistar a 10 administradores de conjuntos de Cartagena y Bolívar', 'Al menos 7 describen el problema como frecuente y costoso'],
            ['H2. Pagarían una suscripción por unidad', 'Presentar el precio de referencia en las entrevistas y demostraciones', 'Al menos 3 aceptan un piloto y confirman un rango de precio'],
            ['H3. Los residentes reportan pagos en la plataforma', 'Piloto de dos meses en un conjunto', 'Al menos 60 % de los pagos se reportan en el sistema el segundo mes'],
            ['H4. El QR agiliza la portería', 'Medir el tiempo de ingreso de una visita antes y durante el piloto', 'El tiempo promedio baja y el vigilante lo valora en la encuesta'],
            ['H5. El soporte es manejable', 'Registrar consultas y horas de soporte por copropiedad', 'Menos de 4 horas semanales por copropiedad después del primer mes']], [5.5, 6, 5.5])
    h += [P('7. Conclusiones y próximos pasos', 'h1')] + bullets([
        'Horisoft tiene un problema claro, una solución funcional y una estructura de costos liviana; falta lo más importante: validar con clientes reales que están dispuestos a usarlo y a pagar.',
        'Las dos matrices coinciden: la propuesta de valor es la integración de pagos, reservas, visitas y comunicación con trazabilidad, dirigida al administrador que hoy usa Excel y WhatsApp.',
        'Próximos pasos: entrevistas (H1 y H2), piloto gratuito en un conjunto, completar las pruebas de aceptación y el despliegue con HTTPS, y definir los módulos de segunda etapa (pasarela de pago y notificaciones).'])
    h += [P('Los precios, volúmenes y metas de este documento son supuestos de trabajo del equipo y se actualizan con los resultados de la validación.', 'nota')]
    doc.build(h)


def ensamblar(ruta_base, ruta_plantilla, ruta_final):
    lector = PdfReader(str(ruta_base))
    escritor = PdfWriter()
    for i, pag in enumerate(lector.pages):
        if i == marcador(lector):
            escritor.add_page(rellenar_plantilla(ruta_plantilla))
        else:
            escritor.add_page(pag)
    escritor.add_metadata({'/Title': 'Modelo Canvas del emprendimiento · Horisoft', '/Author': 'Equipo Horisoft'})
    with open(ruta_final, 'wb') as f:
        escritor.write(f)


def marcador(lector):
    """El marcador es la única página horizontal en blanco (sin texto)."""
    for i, pag in enumerate(lector.pages):
        if float(pag.mediabox.width) > float(pag.mediabox.height) and not (pag.extract_text() or '').strip():
            return i
    raise RuntimeError('No se encontró la página marcador del Modelo CANVAS')


if __name__ == '__main__':
    plantilla = Path(sys.argv[1])
    final = Path(sys.argv[2]) if len(sys.argv) > 2 else Path('Modelo_Canvas_Horisoft.pdf')
    base = final.with_suffix('.base.pdf')
    construir(base)
    ensamblar(base, plantilla, final)
    base.unlink()
    print('Generado', final)
