#!/usr/bin/env python3
"""Genera el libro de Excel «Plan de negocio. Modelo financiero» de Horisoft (GA10-240201529-AA3-EV01).

Adapta la plantilla guía (presupuesto de ventas, compras, costos, nómina, activos, gastos, depreciación,
flujo de caja y estado de resultados) con los supuestos del Modelo Canvas y agrega la proyección a
36 meses y los indicadores de viabilidad (VAN, TIR, recuperación y punto de equilibrio).

    python scripts/generar_modelo_financiero.py [salida.xlsx]
"""
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.properties import PageSetupProperties

FUENTE = 'Arial'
AZUL = Font(name=FUENTE, size=10, color='0000FF')
NEGRO = Font(name=FUENTE, size=10, color='000000')
VERDE_F = Font(name=FUENTE, size=10, color='008000')
NEGRITA = Font(name=FUENTE, size=10, bold=True)
BLANCA = Font(name=FUENTE, size=10, bold=True, color='FFFFFF')
GRIS = Font(name=FUENTE, size=9, italic=True, color='64748B')
TITULO = Font(name=FUENTE, size=16, bold=True, color='0B1F5C')
RELLENO_ENC = PatternFill('solid', fgColor='0B1F5C')
RELLENO_SEC = PatternFill('solid', fgColor='2F7D1A')
RELLENO_CLAVE = PatternFill('solid', fgColor='FFFF00')
RELLENO_TOTAL = PatternFill('solid', fgColor='E8F3E4')
RELLENO_SUB = PatternFill('solid', fgColor='F1F5F9')
BORDE = Border(top=Side(style='thin', color='CBD5E1'), bottom=Side(style='thin', color='CBD5E1'),
               left=Side(style='thin', color='CBD5E1'), right=Side(style='thin', color='CBD5E1'))
COP = '#,##0;(#,##0);-'
UND = '#,##0.0;(#,##0.0);-'
ENT = '#,##0;(#,##0);-'
PCT = '0.0%;(0.0%);-'
MESES = ['Ene 2027', 'Feb 2027', 'Mar 2027', 'Abr 2027', 'May 2027', 'Jun 2027', 'Jul 2027', 'Ago 2027', 'Sep 2027', 'Oct 2027', 'Nov 2027', 'Dic 2027']
EQUIPO = ['Bileyner de Jesús Barrios Charris', 'Karen Tatiana Prieto Martínez', 'Santiago Palma Hospital',
          'Fredy Samuel Imbachi Fernández', 'Camilo Alberto González Quintero']
FECHA = '21 de noviembre de 2026'

wb = Workbook()


def poner(ws, ref, valor, fuente=NEGRO, fmt=None, relleno=None, alin=None, borde=False):
    c = ws[ref]
    c.value = valor
    c.font = fuente
    if fmt:
        c.number_format = fmt
    if relleno:
        c.fill = relleno
    if alin:
        c.alignment = alin
    if borde:
        c.border = BORDE
    return c


def titulo_seccion(ws, fila, texto, ultima_col):
    for col in range(4, ultima_col + 1):
        ws.cell(row=fila, column=col).fill = RELLENO_SEC
    c = ws.cell(row=fila, column=4, value=texto)
    c.font = BLANCA
    ws.row_dimensions[fila].height = 20


def encabezado(ws, fila, textos, col0=4):
    for i, t in enumerate(textos):
        c = ws.cell(row=fila, column=col0 + i, value=t)
        c.font = BLANCA
        c.fill = RELLENO_ENC
        c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        c.border = BORDE


# =====================================================================================================
# HOJA: Supuestos
# =====================================================================================================
sp = wb.active
sp.title = 'Supuestos'
P = {}          # clave -> referencia absoluta con hoja


def seccion_sup(fila, texto):
    for col in range(1, 5):
        sp.cell(row=fila, column=col).fill = RELLENO_SEC
    sp.cell(row=fila, column=1, value=texto).font = BLANCA


def parametro(fila, clave, etiqueta, valor, unidad, nota, fmt=COP, clave_sup=False, formula=False):
    poner(sp, f'A{fila}', etiqueta, NEGRO, borde=True)
    c = poner(sp, f'B{fila}', valor, NEGRO if formula else AZUL, fmt, RELLENO_CLAVE if clave_sup else None, borde=True)
    c.alignment = Alignment(horizontal='right')
    poner(sp, f'C{fila}', unidad, NEGRO, borde=True)
    poner(sp, f'D{fila}', nota, GRIS, borde=True, alin=Alignment(wrap_text=True, vertical='top'))
    P[clave] = f'Supuestos!$B${fila}'


poner(sp, 'A1', 'Horisoft · Supuestos del modelo financiero', TITULO)
poner(sp, 'A2', 'Todas las cifras de este libro salen de esta hoja. Azul = dato de entrada; amarillo = supuesto clave; negro = fórmula.', GRIS)
for i, t in enumerate(['Concepto', 'Valor', 'Unidad', 'Fuente o justificación']):
    c = sp.cell(row=4, column=1 + i, value=t)
    c.font = BLANCA
    c.fill = RELLENO_ENC
r = 5
seccion_sup(r, 'Escenario'); r += 1
parametro(r, 'escenario', 'Escenario seleccionado (1 = Pesimista, 2 = Base, 3 = Optimista)', 2, 'n.º', 'Cambia este valor para que el Modelo financiero muestre otro escenario. La hoja Viabilidad compara los tres a la vez.', ENT, True); r += 1
fila_mult = r
for nombre, mult in [('Pesimista', 0.5), ('Base', 1), ('Optimista', 1.5)]:
    poner(sp, f'A{r}', f'Multiplicador de nuevas copropiedades · {nombre}', NEGRO, borde=True)
    poner(sp, f'B{r}', mult, AZUL, '0.00', borde=True)
    poner(sp, f'C{r}', 'veces', NEGRO, borde=True)
    poner(sp, f'D{r}', 'Supuesto del equipo: multiplica el calendario de nuevas copropiedades de cada mes.', GRIS, borde=True)
    r += 1
P['mult_pes'], P['mult_base'], P['mult_opt'] = [f'Supuestos!$B${fila_mult + i}' for i in range(3)]
rango_mult = f'Supuestos!$B${fila_mult}:$B${fila_mult + 2}'
parametro(r, 'mult_sel', 'Multiplicador del escenario seleccionado', f'=INDEX($B${fila_mult}:$B${fila_mult + 2},$B$6)', 'veces', 'Fórmula: toma el multiplicador del escenario elegido.', '0.00', formula=True); r += 2

seccion_sup(r, 'Referencias legales y laborales (Colombia)'); r += 1
parametro(r, 'smmlv', 'Salario mínimo legal mensual vigente (2026)', 1750905, 'COP', 'Decreto 1469 de 2025, mantenido por el Decreto 0159 de 2026 (hay demandas en el Consejo de Estado). Se supone constante en 2027.'); r += 1
parametro(r, 'aux', 'Auxilio de transporte (2026)', 249095, 'COP', 'Decreto 1470 de 2025. Aplica a quien devenga hasta 2 salarios mínimos.'); r += 1
parametro(r, 'tope_aux', 'Tope del auxilio de transporte', 2, 'veces SMMLV', 'Veces el salario mínimo.', '0.0'); r += 1
parametro(r, 'salud', 'Aporte de salud a cargo del empleador', 0.085, '% del salario', 'Valor de la plantilla guía. Es conservador: algunas empresas están exoneradas (Ley 1607 de 2012).', PCT); r += 1
parametro(r, 'pension', 'Aporte de pensión a cargo del empleador', 0.12, '% del salario', 'Plantilla guía y régimen general de pensiones.', PCT); r += 1
parametro(r, 'arl', 'ARL (riesgo I)', 0.00522, '% del salario', 'Plantilla guía; actividades de oficina.', '0.000%'); r += 1
parametro(r, 'caja', 'Caja de compensación familiar', 0.04, '% del salario', 'Plantilla guía.', PCT); r += 1
parametro(r, 'int_ces', 'Intereses sobre cesantías', 0.12, '% de cesantías', 'Plantilla guía.', PCT); r += 1
parametro(r, 'dotacion', 'Dotación anual por trabajador (veces SMMLV)', 1.2, 'veces SMMLV', 'Plantilla guía: 1,2 salarios mínimos al año, solo para quien devenga hasta 2 SMMLV.', '0.0'); r += 1
parametro(r, 'impuesto', 'Tasa de impuestos', 0.03, '% de la utilidad', 'Valor de la plantilla guía. Se debe ajustar al régimen tributario que elija la empresa (por ejemplo, Régimen Simple o renta ordinaria).', PCT, True); r += 2

seccion_sup(r, 'Oferta y mercado (del Modelo Canvas)'); r += 1
parametro(r, 'precio', 'Precio por unidad residencial al mes', 3000, 'COP', 'Modelo Canvas (evidencia GA10-240201529-AA2-EV02): supuesto de trabajo, sin IVA. Es la hipótesis más sensible.', COP, True); r += 1
parametro(r, 'unidades', 'Unidades residenciales por copropiedad', 100, 'unidades', 'Modelo Canvas: tamaño promedio supuesto de un conjunto pequeño o mediano.', ENT, True); r += 1
parametro(r, 'tarifa_impl', 'Tarifa de implementación y capacitación', 500000, 'COP por copropiedad', 'Modelo Canvas: pago único por copropiedad nueva.', COP, True); r += 1
parametro(r, 'churn', 'Cancelación mensual de copropiedades', 0.01, '% de las activas', 'Supuesto del equipo; por validar con el piloto.', PCT, True); r += 1
parametro(r, 'aum_precio', 'Incremento anual del precio', 0.05, '% anual', 'Supuesto: ajuste por inflación.', PCT); r += 1
parametro(r, 'cobro', 'Ventas cobradas en el mismo mes', 0.8, '% de las ventas', 'Supuesto: el resto se cobra al mes siguiente.', PCT); r += 1
parametro(r, 'pago', 'Compras pagadas en el mismo mes', 0.7, '% de las compras', 'Supuesto: el resto se paga al mes siguiente.', PCT); r += 1
parametro(r, 'nuevas2', 'Nuevas copropiedades por mes en el año 2 (escenario base)', 5, 'copropiedades', 'Supuesto de crecimiento; el año 1 va mes a mes en el calendario.', ENT, True); r += 1
parametro(r, 'nuevas3', 'Nuevas copropiedades por mes en el año 3 (escenario base)', 6, 'copropiedades', 'Supuesto de crecimiento.', ENT, True); r += 2

seccion_sup(r, 'Costos de prestación del servicio'); r += 1
parametro(r, 'infra_fija', 'Infraestructura fija mensual (servidor, copias, dominio y HTTPS)', 150000, 'COP al mes', 'Modelo Canvas: base de infraestructura.'); r += 1
parametro(r, 'infra_var', 'Infraestructura variable por copropiedad activa', 10000, 'COP al mes', 'Modelo Canvas: almacenamiento de comprobantes y capacidad.'); r += 1
parametro(r, 'costo_impl', 'Costo directo de implementación por copropiedad nueva', 100000, 'COP', 'Supuesto: desplazamientos, materiales y horas de apoyo no incluidas en nómina.'); r += 2

seccion_sup(r, 'Gastos de administración mensuales'); r += 1
parametro(r, 'alquiler', 'Alquiler de local (espacio de coworking)', 450000, 'COP al mes', 'Supuesto: el equipo trabaja en un espacio compartido.'); r += 1
parametro(r, 'seguros', 'Seguros (responsabilidad y ciberseguridad)', 120000, 'COP al mes', 'Supuesto.'); r += 1
parametro(r, 'limpieza', 'Limpieza y mantenimiento', 0, 'COP al mes', 'No aplica: incluido en el coworking.'); r += 1
parametro(r, 'servicios', 'Servicios básicos (internet y energía)', 250000, 'COP al mes', 'Supuesto.'); r += 1
parametro(r, 'utiles', 'Útiles de oficina', 60000, 'COP al mes', 'Supuesto.'); r += 1
parametro(r, 'software', 'Software y herramientas (licencias, correo, almacenamiento)', 200000, 'COP al mes', 'Supuesto.'); r += 1
parametro(r, 'contador', 'Contador externo y asesoría legal (datos personales)', 500000, 'COP al mes', 'Supuesto: contabilidad, renovación mercantil y cumplimiento de la Ley 1581 de 2012.'); r += 2

seccion_sup(r, 'Gastos de ventas mensuales'); r += 1
parametro(r, 'comision', 'Comisión sobre las ventas', 0.05, '% de las ventas', 'Supuesto: comisión del ejecutivo comercial.', PCT); r += 1
parametro(r, 'transporte', 'Transporte y desplazamientos (reemplaza «fletes»)', 150000, 'COP al mes', 'Supuesto: visitas a copropiedades.'); r += 1
parametro(r, 'publicidad', 'Promoción y publicidad', 400000, 'COP al mes', 'Supuesto: material, demostraciones y redes.'); r += 2

seccion_sup(r, 'Inversión, financiación y valoración'); r += 1
parametro(r, 'constitucion', 'Gastos de constitución y registro de marca (mes 1)', 2500000, 'COP', 'Supuesto: constitución de la empresa y registro de marca.'); r += 1
parametro(r, 'caja_inicial', 'Aporte de socios en efectivo (saldo inicial de caja)', 140000000, 'COP', 'Supuesto: cubre la necesidad de financiación del escenario base (ver hoja Viabilidad). Fuentes posibles: aportes de los socios y Fondo Emprender del SENA.', COP, True); r += 1
parametro(r, 'vida_mob', 'Vida útil del mobiliario', 10, 'años', 'Estatuto Tributario (depreciación fiscal 10 %); línea recta.', ENT); r += 1
parametro(r, 'vida_comp', 'Vida útil de equipos de cómputo', 5, 'años', 'Estatuto Tributario (depreciación fiscal 20 %); línea recta.', ENT); r += 1
parametro(r, 'gfin', 'Gastos financieros mensuales', 0, 'COP al mes', 'Supuesto: sin deuda; se financia con aportes.'); r += 1
parametro(r, 'tasa_desc', 'Tasa de descuento anual (costo de oportunidad)', 0.15, '% anual', 'Supuesto del equipo para el VAN.', PCT, True); r += 1
parametro(r, 'mu', 'Margen de utilidad objetivo (para el precio sugerido)', 0.35, '% del precio', 'Plantilla guía: margen del 35 %.', PCT); r += 2

# Factores por año
seccion_sup(r, 'Factores de crecimiento por año'); r += 1
for i, t in enumerate(['Año', 'Factor de nómina', 'Factor de costos', 'Factor de precio']):
    c = sp.cell(row=r, column=1 + i, value=t)
    c.font = BLANCA
    c.fill = RELLENO_ENC
r += 1
parametro_nom2, parametro_nom3, parametro_infl = r, r + 1, r + 2   # filas auxiliares (se completan abajo)
poner(sp, f'A{r}', 'Incremento de nómina año 2 (aumentos y nuevas contrataciones)', NEGRO, borde=True)
poner(sp, f'B{r}', 0.12, AZUL, PCT, RELLENO_CLAVE, borde=True); poner(sp, f'D{r}', 'Supuesto del equipo.', GRIS, borde=True); P['g_nom2'] = f'Supuestos!$B${r}'; r += 1
poner(sp, f'A{r}', 'Incremento de nómina año 3', NEGRO, borde=True)
poner(sp, f'B{r}', 0.15, AZUL, PCT, RELLENO_CLAVE, borde=True); poner(sp, f'D{r}', 'Supuesto del equipo.', GRIS, borde=True); P['g_nom3'] = f'Supuestos!$B${r}'; r += 1
poner(sp, f'A{r}', 'Inflación anual de costos y gastos', NEGRO, borde=True)
poner(sp, f'B{r}', 0.05, AZUL, PCT, borde=True); poner(sp, f'D{r}', 'Supuesto.', GRIS, borde=True); P['infl'] = f'Supuestos!$B${r}'; r += 2
fila_fact = r
for a in (1, 2, 3):
    poner(sp, f'A{r}', a, NEGRO, ENT, borde=True)
    poner(sp, f'B{r}', 1 if a == 1 else (f'=1+{P["g_nom2"].split("!")[1]}' if a == 2 else f'=(1+{P["g_nom2"].split("!")[1]})*(1+{P["g_nom3"].split("!")[1]})'), NEGRO, '0.000', borde=True)
    poner(sp, f'C{r}', f'=(1+{P["infl"].split("!")[1]})^(A{r}-1)', NEGRO, '0.000', borde=True)
    poner(sp, f'D{r}', f'=(1+{P["aum_precio"].split("!")[1]})^(A{r}-1)', NEGRO, '0.000', borde=True)
    r += 1
FACT_NOM = f'Supuestos!$B${fila_fact}:$B${fila_fact + 2}'
FACT_COS = f'Supuestos!$C${fila_fact}:$C${fila_fact + 2}'
FACT_PRE = f'Supuestos!$D${fila_fact}:$D${fila_fact + 2}'
r += 1

# Calendario de nuevas copropiedades
seccion_sup(r, 'Calendario de nuevas copropiedades (escenario base)'); r += 1
for i, t in enumerate(['Mes', 'Año', 'Nuevas copropiedades', 'Nota']):
    c = sp.cell(row=r, column=1 + i, value=t)
    c.font = BLANCA
    c.fill = RELLENO_ENC
r += 1
fila_cal = r
nuevas_y1 = [1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4]
for m in range(1, 37):
    poner(sp, f'A{r}', m, NEGRO, ENT, borde=True)
    poner(sp, f'B{r}', f'=ROUNDUP(A{r}/12,0)', NEGRO, ENT, borde=True)
    if m <= 12:
        poner(sp, f'C{r}', nuevas_y1[m - 1], AZUL, ENT, borde=True)
        poner(sp, f'D{r}', 'Año 1: crecimiento gradual (piloto, referidos y alianzas).' if m == 1 else None, GRIS, borde=True)
    else:
        poner(sp, f'C{r}', f'={P["nuevas2"].split("!")[1] if m <= 24 else P["nuevas3"].split("!")[1]}', NEGRO, ENT, borde=True)
    r += 1
CAL_BASE = f'Supuestos!$C${fila_cal}:$C${fila_cal + 35}'
sp.column_dimensions['A'].width = 62
sp.column_dimensions['B'].width = 18
sp.column_dimensions['C'].width = 20
sp.column_dimensions['D'].width = 90
sp.freeze_panes = 'A5'

# =====================================================================================================
# HOJA: Modelo financiero  (estructura de la plantilla guía, 12 meses)
# =====================================================================================================
mf = wb.create_sheet('Modelo financiero')
M0, M1, TOT = 5, 16, 17            # columnas E..P = meses; Q = total del año 1
ULT = 23                           # hasta la columna W (tabla de nómina)
R = {}                             # filas importantes


def cols_mes():
    return range(M0, M1 + 1)


def fila_mensual(fila, etiqueta, fn, fmt=COP, fuente=NEGRO, total='sum', negrita=False, relleno=None):
    """Escribe una fila de 12 meses con la fórmula fn(col_letra, col_anterior)."""
    c = poner(mf, f'D{fila}', etiqueta, NEGRITA if negrita else NEGRO, relleno=relleno)
    for col in cols_mes():
        poner(mf, f'{L(col)}{fila}', fn(L(col), L(col - 1)), fuente, fmt, relleno)
        if negrita:
            mf[f'{L(col)}{fila}'].font = Font(name=FUENTE, size=10, bold=True, color=fuente.color.rgb[2:] if fuente.color else '000000')
    if total == 'sum':
        poner(mf, f'Q{fila}', f'=SUM(E{fila}:P{fila})', NEGRITA, fmt, relleno)
    elif total == 'last':
        poner(mf, f'Q{fila}', f'=P{fila}', NEGRITA, fmt, relleno)
    elif total == 'min':
        poner(mf, f'Q{fila}', f'=MIN(E{fila}:P{fila})', NEGRITA, fmt, relleno)
    if relleno:
        mf[f'Q{fila}'].fill = relleno


def encabezado_meses(fila):
    for i, t in enumerate(MESES):
        c = mf.cell(row=fila, column=M0 + i, value=t)
        c.font = BLANCA
        c.fill = RELLENO_ENC
        c.alignment = Alignment(horizontal='center')
    c = mf.cell(row=fila, column=TOT, value='Año 1')
    c.font = BLANCA
    c.fill = RELLENO_ENC
    c.alignment = Alignment(horizontal='center')
    mf.cell(row=fila, column=4).fill = RELLENO_ENC


poner(mf, 'D1', 'Horisoft · Plan de negocio · Modelo financiero (año 1, mes a mes)', TITULO)
poner(mf, 'D2', f'="Escenario seleccionado: "&INDEX({{"Pesimista","Base","Optimista"}},{P["escenario"]})&"  ·  cifras en pesos colombianos (COP), sin IVA"', GRIS)
poner(mf, 'D3', 'N.º de mes', GRIS)
for i, col in enumerate(cols_mes()):
    poner(mf, f'{L(col)}3', i + 1, GRIS, ENT)
R['mes'] = 3

r = 5
# ---------------- Presupuesto de ventas
titulo_seccion(mf, r, 'Presupuesto de ventas', ULT); r += 1
encabezado_meses(r); r += 1
R['nuevas'] = r
fila_mensual(r, 'Copropiedades nuevas', lambda c, p: f'=INDEX({CAL_BASE},{c}$3)*{P["mult_sel"]}', UND, VERDE_F); r += 1
R['cancel'] = r
R['activas'] = r + 1
fila_mensual(r, 'Copropiedades que cancelan', lambda c, p: f'=N({p}{R["activas"]})*{P["churn"]}', UND); r += 1
fila_mensual(r, 'Copropiedades activas (fin de mes)', lambda c, p: f'=N({p}{r})+{c}{R["nuevas"]}-{c}{R["cancel"]}', UND, total='last', negrita=True); r += 1
poner(mf, f'D{r}', 'Suscripción mensual', NEGRITA, relleno=RELLENO_SUB); r += 1
R['uni'] = r
fila_mensual(r, 'Unidades (unidades residenciales activas)', lambda c, p: f'={c}{R["activas"]}*{P["unidades"]}', UND); r += 1
R['pv'] = r
fila_mensual(r, 'Precio de venta (por unidad al mes)', lambda c, p: f'={P["precio"]}*INDEX({FACT_PRE},1)', COP, VERDE_F, total=None); r += 1
R['v_sus'] = r
fila_mensual(r, 'Total suscripciones', lambda c, p: f'={c}{R["uni"]}*{c}{R["pv"]}'); r += 1
poner(mf, f'D{r}', 'Implementación y capacitación', NEGRITA, relleno=RELLENO_SUB); r += 1
R['uni_i'] = r
fila_mensual(r, 'Unidades (copropiedades nuevas)', lambda c, p: f'={c}{R["nuevas"]}', UND); r += 1
R['pv_i'] = r
fila_mensual(r, 'Precio de venta (por copropiedad)', lambda c, p: f'={P["tarifa_impl"]}*INDEX({FACT_PRE},1)', COP, VERDE_F, total=None); r += 1
R['v_imp'] = r
fila_mensual(r, 'Total implementación', lambda c, p: f'={c}{R["uni_i"]}*{c}{R["pv_i"]}'); r += 1
R['ventas'] = r
fila_mensual(r, 'Total ventas', lambda c, p: f'={c}{R["v_sus"]}+{c}{R["v_imp"]}', negrita=True, relleno=RELLENO_TOTAL); r += 3

# ---------------- Presupuesto de compras
titulo_seccion(mf, r, 'Presupuesto de Compras (costos directos de prestación del servicio)', ULT); r += 1
encabezado_meses(r); r += 1
poner(mf, f'D{r}', 'Infraestructura variable', NEGRITA, relleno=RELLENO_SUB); r += 1
R['c_u1'] = r
fila_mensual(r, 'Unidades (copropiedades activas)', lambda c, p: f'={c}{R["activas"]}', UND); r += 1
R['c_p1'] = r
fila_mensual(r, 'Precio de compra (por copropiedad al mes)', lambda c, p: f'={P["infra_var"]}', COP, VERDE_F, total=None); r += 1
R['c_t1'] = r
fila_mensual(r, 'Total', lambda c, p: f'={c}{R["c_u1"]}*{c}{R["c_p1"]}'); r += 1
poner(mf, f'D{r}', 'Implementación directa', NEGRITA, relleno=RELLENO_SUB); r += 1
R['c_u2'] = r
fila_mensual(r, 'Unidades (copropiedades nuevas)', lambda c, p: f'={c}{R["nuevas"]}', UND); r += 1
R['c_p2'] = r
fila_mensual(r, 'Precio de compra (por copropiedad nueva)', lambda c, p: f'={P["costo_impl"]}', COP, VERDE_F, total=None); r += 1
R['c_t2'] = r
fila_mensual(r, 'Total', lambda c, p: f'={c}{R["c_u2"]}*{c}{R["c_p2"]}'); r += 1
poner(mf, f'D{r}', 'Infraestructura fija', NEGRITA, relleno=RELLENO_SUB); r += 1
R['c_u3'] = r
fila_mensual(r, 'Unidades (meses)', lambda c, p: '=1', ENT); r += 1
R['c_p3'] = r
fila_mensual(r, 'Precio de compra (por mes)', lambda c, p: f'={P["infra_fija"]}', COP, VERDE_F, total=None); r += 1
R['c_t3'] = r
fila_mensual(r, 'Total', lambda c, p: f'={c}{R["c_u3"]}*{c}{R["c_p3"]}'); r += 1
R['compras'] = r
fila_mensual(r, 'Total compras', lambda c, p: f'={c}{R["c_t1"]}+{c}{R["c_t2"]}+{c}{R["c_t3"]}', negrita=True, relleno=RELLENO_TOTAL); r += 3

# ---------------- reservas de filas para tablas que dependen de otras secciones
# (se completan después de crear la nómina y los gastos)
R['sec_costos'] = r;      r += 11
R['sec_precio'] = r;      r += 18
R['sec_admin'] = r;       r += 12
R['sec_nomina'] = r;      r += 11
R['sec_activos'] = r;     r += 14
R['sec_ventas'] = r;      r += 11
R['sec_dep'] = r;         r += 8
R['sec_caja'] = r;        r += 20
R['sec_er'] = r

# ---------------- Presupuesto de gastos de administración (lista mensual) y nómina
ra = R['sec_admin']
titulo_seccion(mf, ra, 'Presupuesto Gastos de Administración (por mes)', ULT)
encabezado(mf, ra + 1, ['Descripción', 'Valor mensual', 'Tipo'])
R['adm_sueldos'] = ra + 2
items_admin = [('Sueldos (nómina de administración)', None, 'Fijo'), ('Alquiler de local (coworking)', P['alquiler'], 'Fijo'), ('Seguros', P['seguros'], 'Fijo'),
               ('Limpieza y mantenimiento', P['limpieza'], 'Fijo'), ('Servicios básicos', P['servicios'], 'Fijo'), ('Útiles de oficina', P['utiles'], 'Variable'),
               ('Software y herramientas', P['software'], 'Fijo'), ('Contador externo y asesoría legal', P['contador'], 'Fijo')]
for i, (desc, ref, tipo) in enumerate(items_admin):
    fila = ra + 2 + i
    poner(mf, f'D{fila}', desc, NEGRO, borde=True)
    if ref:
        poner(mf, f'E{fila}', f'={ref}', VERDE_F, COP, borde=True)
    poner(mf, f'F{fila}', tipo, NEGRO, borde=True)
R['adm_total'] = ra + 2 + len(items_admin)
poner(mf, f'D{R["adm_total"]}', 'Total gastos de administración por mes', NEGRITA, relleno=RELLENO_TOTAL, borde=True)
poner(mf, f'E{R["adm_total"]}', f'=SUM(E{ra + 2}:E{R["adm_total"] - 1})', NEGRITA, COP, RELLENO_TOTAL, borde=True)

rn = R['sec_nomina']
titulo_seccion(mf, rn, 'Nómina y prestaciones sociales (valores mensuales)', ULT)
cab = ['Área/Dependencia', 'Cargo', 'No. personas', 'Salario Básico', 'sub. Transp', 'salud', 'pensión', 'arl', 'cesantías', 'int/ces', 'vacaciones', 'prima',
       'caja compensación', 'subtotal', 'Total trabajadores', 'Tiempo Suplementario', 'Valor tiempo suplem.', 'Dotación', 'Total M.O', 'Subtotal por área']
encabezado(mf, rn + 1, cab)
mf.row_dimensions[rn + 1].height = 30
roles = [('Administración', 'Gerente general y líder de producto', 1, 2500000, 0), ('Tecnología', 'Desarrollador de software y soporte', 1, 2500000, 0),
         ('Ventas', 'Ejecutivo comercial', 1, 1800000, 0)]
smmlv, aux = P['smmlv'], P['aux']
for i, (area, cargo, n, sal, he) in enumerate(roles):
    f = rn + 2 + i
    poner(mf, f'D{f}', area, NEGRO, borde=True)
    poner(mf, f'E{f}', cargo, NEGRO, borde=True)
    poner(mf, f'F{f}', n, AZUL, ENT, borde=True)
    poner(mf, f'G{f}', sal, AZUL, COP, RELLENO_CLAVE, borde=True)
    poner(mf, f'H{f}', f'=IF(G{f}<={P["tope_aux"]}*{smmlv},{aux},0)', NEGRO, COP, borde=True)
    poner(mf, f'I{f}', f'=G{f}*{P["salud"]}', NEGRO, COP, borde=True)
    poner(mf, f'J{f}', f'=G{f}*{P["pension"]}', NEGRO, COP, borde=True)
    poner(mf, f'K{f}', f'=G{f}*{P["arl"]}', NEGRO, COP, borde=True)
    poner(mf, f'L{f}', f'=((G{f}+H{f})*30)/360', NEGRO, COP, borde=True)
    poner(mf, f'M{f}', f'=L{f}*{P["int_ces"]}', NEGRO, COP, borde=True)
    poner(mf, f'N{f}', f'=(G{f}*30)/720', NEGRO, COP, borde=True)
    poner(mf, f'O{f}', f'=(G{f}+H{f})*30/360', NEGRO, COP, borde=True)
    poner(mf, f'P{f}', f'=G{f}*{P["caja"]}', NEGRO, COP, borde=True)
    poner(mf, f'Q{f}', f'=SUM(G{f}:P{f})', NEGRO, COP, borde=True)
    poner(mf, f'R{f}', f'=Q{f}*F{f}', NEGRO, COP, borde=True)
    poner(mf, f'S{f}', he, AZUL, PCT, borde=True)
    poner(mf, f'T{f}', f'=R{f}*S{f}', NEGRO, COP, borde=True)
    poner(mf, f'U{f}', f'=IF(G{f}<={P["tope_aux"]}*{smmlv},(({smmlv}*{P["dotacion"]})/12)*F{f},0)', NEGRO, COP, borde=True)
    poner(mf, f'V{f}', f'=R{f}+T{f}+U{f}', NEGRO, COP, borde=True)
    poner(mf, f'W{f}', f'=V{f}', NEGRITA, COP, RELLENO_TOTAL, borde=True)
R['nom_adm'], R['nom_tec'], R['nom_ven'] = rn + 2, rn + 3, rn + 4
R['nom_total'] = rn + 5
poner(mf, f'D{R["nom_total"]}', 'Total nómina mensual', NEGRITA, relleno=RELLENO_TOTAL)
poner(mf, f'V{R["nom_total"]}', f'=SUM(V{rn + 2}:V{rn + 4})', NEGRITA, COP, RELLENO_TOTAL)
poner(mf, f'W{R["nom_total"]}', f'=SUM(W{rn + 2}:W{rn + 4})', NEGRITA, COP, RELLENO_TOTAL)
poner(mf, f'D{rn + 7}', 'Los salarios (celdas amarillas) son supuestos del equipo; la salud del 8,5 % es conservadora (puede haber exoneración, Ley 1607 de 2012). '
      'La nómina de Tecnología se registra como mano de obra directa (costo de ventas).', GRIS)
poner(mf, f'E{R["adm_sueldos"]}', f'=W{R["nom_adm"]}', NEGRO, COP, borde=True)

# ---------------- Activos fijos
rs = R['sec_activos']
titulo_seccion(mf, rs, 'Activos fijos necesarios para el emprendimiento', ULT)
encabezado(mf, rs + 1, ['Descripción', 'Cantidad', 'Valor Unitario', 'Valor Total', 'Clase (depreciación)'])
activos = [('Computadores portátiles', 4, 3200000, 'Cómputo'), ('Teléfonos celulares de prueba (Android)', 2, 900000, 'Cómputo'), ('Monitores', 3, 700000, 'Cómputo'),
           ('Impresora multifuncional', 1, 900000, 'Cómputo'), ('Sillas ergonómicas', 4, 350000, 'Mobiliario'), ('Escritorios', 4, 450000, 'Mobiliario'),
           ('Archivadores', 1, 300000, 'Mobiliario')]
for i, (d, q, v, cl) in enumerate(activos):
    f = rs + 2 + i
    poner(mf, f'D{f}', d, NEGRO, borde=True)
    poner(mf, f'E{f}', q, AZUL, ENT, borde=True)
    poner(mf, f'F{f}', v, AZUL, COP, borde=True)
    poner(mf, f'G{f}', f'=+F{f}*E{f}', NEGRO, COP, borde=True)
    poner(mf, f'H{f}', cl, AZUL, borde=True)
R['act_ini'], R['act_fin'] = rs + 2, rs + 1 + len(activos)
R['act_total'] = rs + 2 + len(activos)
poner(mf, f'D{R["act_total"]}', 'Total de aportes en capital', NEGRITA, relleno=RELLENO_TOTAL)
poner(mf, f'G{R["act_total"]}', f'=SUM(G{R["act_ini"]}:G{R["act_fin"]})', NEGRITA, COP, RELLENO_TOTAL)
poner(mf, f'D{R["act_total"] + 1}', 'Supuesto: los socios aportan estos activos en especie (no hay desembolso de caja); precios de referencia del equipo.', GRIS)

# ---------------- Gastos de ventas
rv = R['sec_ventas']
titulo_seccion(mf, rv, 'Presupuesto de gastos de Ventas', ULT)
encabezado_meses(rv + 1)
R['gv_sueldos'] = rv + 2
fila_mensual(rv + 2, 'Sueldos (nómina de ventas)', lambda c, p: f'=$W${R["nom_ven"]}')
fila_mensual(rv + 3, 'Comisiones', lambda c, p: f'={c}{R["ventas"]}*{P["comision"]}')
fila_mensual(rv + 4, 'Transporte y desplazamientos', lambda c, p: f'={P["transporte"]}', COP, VERDE_F)
fila_mensual(rv + 5, 'Promoción y Publicidad', lambda c, p: f'={P["publicidad"]}', COP, VERDE_F)
R['gv_com'], R['gv_tra'], R['gv_pub'] = rv + 3, rv + 4, rv + 5
R['gv_total'] = rv + 6
fila_mensual(rv + 6, 'Total', lambda c, p: f'=SUM({c}{rv + 2}:{c}{rv + 5})', negrita=True, relleno=RELLENO_TOTAL)

# ---------------- Depreciación
rd = R['sec_dep']
titulo_seccion(mf, rd, 'Depreciación', ULT)
encabezado_meses(rd + 1)
rng_v = f'$G${R["act_ini"]}:$G${R["act_fin"]}'
rng_c = f'$H${R["act_ini"]}:$H${R["act_fin"]}'
fila_mensual(rd + 2, 'Mobiliario', lambda c, p: f'=SUMIF({rng_c},"Mobiliario",{rng_v})/({P["vida_mob"]}*12)')
fila_mensual(rd + 3, 'Cómputo', lambda c, p: f'=SUMIF({rng_c},"Cómputo",{rng_v})/({P["vida_comp"]}*12)')
R['dep_total'] = rd + 4
fila_mensual(rd + 4, 'Total', lambda c, p: f'={c}{rd + 2}+{c}{rd + 3}', negrita=True, relleno=RELLENO_TOTAL)

# ---------------- Estado de resultados (antes del flujo de caja porque los impuestos salen de aquí)
re_ = R['sec_er']
titulo_seccion(mf, re_, 'Presupuesto Operativo (Estado de Resultados Proyectado)', ULT)
encabezado_meses(re_ + 1)
R['er_ventas'] = re_ + 2
fila_mensual(re_ + 2, 'Ventas', lambda c, p: f'={c}{R["ventas"]}', negrita=True)
fila_mensual(re_ + 3, '   Compras (costos directos)', lambda c, p: f'={c}{R["compras"]}')
fila_mensual(re_ + 4, '   Mano de obra directa (tecnología y soporte)', lambda c, p: f'=$W${R["nom_tec"]}')
R['er_cv'] = re_ + 5
fila_mensual(re_ + 5, 'Costo de ventas', lambda c, p: f'={c}{re_ + 3}+{c}{re_ + 4}', negrita=True)
R['er_ub'] = re_ + 6
fila_mensual(re_ + 6, 'Utilidad Bruta', lambda c, p: f'={c}{re_ + 2}-{c}{re_ + 5}', negrita=True, relleno=RELLENO_TOTAL)
R['er_adm'] = re_ + 8
fila_mensual(re_ + 8, 'Gastos Administrativos', lambda c, p: f'=$E${R["adm_total"]}')
R['er_ven'] = re_ + 9
fila_mensual(re_ + 9, 'Gastos de ventas', lambda c, p: f'={c}{R["gv_total"]}')
R['er_dep'] = re_ + 10
fila_mensual(re_ + 10, 'Depreciacion', lambda c, p: f'={c}{R["dep_total"]}')
R['er_fin'] = re_ + 11
fila_mensual(re_ + 11, 'Gastos financieros', lambda c, p: f'={P["gfin"]}', COP, VERDE_F)
R['er_ebt'] = re_ + 13
fila_mensual(re_ + 13, 'Utilidad antes de impuestos', lambda c, p: f'={c}{re_ + 6}-{c}{re_ + 8}-{c}{re_ + 9}-{c}{re_ + 10}-{c}{re_ + 11}', negrita=True)
R['er_imp'] = re_ + 15
fila_mensual(re_ + 15, 'Impuestos', lambda c, p: f'=MAX(0,{c}{re_ + 13})*{P["impuesto"]}')
mf[f'D{re_ + 15}'].value = f'="Impuestos ("&TEXT({P["impuesto"]},"0.0%")&")"'
R['er_un'] = re_ + 16
fila_mensual(re_ + 16, 'Utilidad neta', lambda c, p: f'={c}{re_ + 13}-{c}{re_ + 15}', negrita=True, relleno=RELLENO_TOTAL)
R['er_mn'] = re_ + 17
fila_mensual(re_ + 17, 'Margen neto', lambda c, p: f'=IF({c}{re_ + 2}=0,0,{c}{re_ + 16}/{c}{re_ + 2})', PCT, total=None)
poner(mf, f'Q{re_ + 17}', f'=IF(Q{re_ + 2}=0,0,Q{re_ + 16}/Q{re_ + 2})', NEGRITA, PCT)

# ---------------- Flujo de caja
rc = R['sec_caja']
titulo_seccion(mf, rc, 'Presupuesto de Efectivo (Flujo de caja Proyectado)', ULT)
encabezado_meses(rc + 1)
R['caja_ini'] = rc + 2
R['caja_fin'] = rc + 18
fila_mensual(rc + 2, 'Saldo inicial de caja', lambda c, p: f'=IF({c}$3=1,{P["caja_inicial"]},{p}{R["caja_fin"]})', COP, total=None)
mf[f'Q{rc + 2}'] = f'=E{rc + 2}'
mf[f'Q{rc + 2}'].font = NEGRITA
mf[f'Q{rc + 2}'].number_format = COP
poner(mf, f'D{rc + 3}', 'Ingresos', NEGRITA, relleno=RELLENO_SUB)
R['cxc'] = rc + 4
fila_mensual(rc + 4, 'Cuentas por cobrar (cobros de ventas)', lambda c, p: f'={c}{R["ventas"]}*{P["cobro"]}+N({p}{R["ventas"]})*(1-{P["cobro"]})')
R['ing_tot'] = rc + 5
fila_mensual(rc + 5, 'Total Ingresos', lambda c, p: f'={c}{rc + 4}', negrita=True)
poner(mf, f'D{rc + 6}', 'Egresos', NEGRITA, relleno=RELLENO_SUB)
fila_mensual(rc + 7, 'Cuentas por pagar (pago de compras)', lambda c, p: f'={c}{R["compras"]}*{P["pago"]}+N({p}{R["compras"]})*(1-{P["pago"]})')
fila_mensual(rc + 8, 'Mano de obra directa (tecnología y soporte)', lambda c, p: f'=$W${R["nom_tec"]}')
fila_mensual(rc + 9, 'Gastos administrativos', lambda c, p: f'=$E${R["adm_total"]}')
fila_mensual(rc + 10, 'Gastos de ventas', lambda c, p: f'={c}{R["gv_total"]}')
fila_mensual(rc + 11, 'Gastos de constitución y puesta en marcha', lambda c, p: f'=IF({c}$3=1,{P["constitucion"]},0)')
fila_mensual(rc + 12, 'Gastos financieros', lambda c, p: f'={P["gfin"]}', COP, VERDE_F)
fila_mensual(rc + 13, 'Pago de impuestos', lambda c, p: f'={c}{R["er_imp"]}')
R['egr_tot'] = rc + 14
fila_mensual(rc + 14, 'Total Egresos', lambda c, p: f'=SUM({c}{rc + 7}:{c}{rc + 13})', negrita=True)
R['flujo'] = rc + 16
fila_mensual(rc + 16, 'Flujo de caja', lambda c, p: f'={c}{rc + 5}-{c}{rc + 14}', negrita=True, relleno=RELLENO_TOTAL)
R['flujo_acum'] = rc + 17
fila_mensual(rc + 17, 'Flujo de caja acumulado', lambda c, p: f'=N({p}{rc + 17})+{c}{rc + 16}', total='last')
fila_mensual(rc + 18, 'Saldo final de caja', lambda c, p: f'={c}{rc + 2}+{c}{rc + 16}', total='last', negrita=True)
fila_mensual(rc + 19, 'Control: saldo mínimo de caja (debe ser mayor o igual a 0)', lambda c, p: f'={c}{rc + 18}', COP, total='min')

# ---------------- Costos fijos y variables (año 1)
rk = R['sec_costos']
titulo_seccion(mf, rk, 'Costos fijos y Variables (año 1)', ULT)
encabezado(mf, rk + 1, ['Descripcion', 'Costos fijos', 'Costos Variables', 'Costo Total'])
filas_costos = [
    ('Gastos de fabricacion (costos de prestación del servicio)', f'=Q{R["c_t3"]}+$W${R["nom_tec"]}*12', f'=Q{R["c_t1"]}+Q{R["c_t2"]}'),
    ('Gastos de administracion', f'=$E${R["adm_total"]}*12', '=0'),
    ('Gastos de venta', f'=$W${R["nom_ven"]}*12+Q{R["gv_tra"]}+Q{R["gv_pub"]}', f'=Q{R["gv_com"]}'),
    ('Gastos financieros', f'=Q{R["er_fin"]}', '=0'),
    ('Depreciacion', f'=Q{R["dep_total"]}', '=0'),
]
for i, (d, fijo, var) in enumerate(filas_costos):
    f = rk + 2 + i
    poner(mf, f'D{f}', d, NEGRO, borde=True)
    poner(mf, f'E{f}', fijo, NEGRO, COP, borde=True)
    poner(mf, f'F{f}', var, NEGRO, COP, borde=True)
    poner(mf, f'G{f}', f'=E{f}+F{f}', NEGRO, COP, borde=True)
R['k_total'] = rk + 7
poner(mf, f'D{R["k_total"]}', 'total', NEGRITA, relleno=RELLENO_TOTAL, borde=True)
for col in 'EFG':
    poner(mf, f'{col}{R["k_total"]}', f'=SUM({col}{rk + 2}:{col}{rk + 6})', NEGRITA, COP, RELLENO_TOTAL, borde=True)
poner(mf, f'D{rk + 8}', 'Control: el costo total debe igualar ventas menos utilidad antes de impuestos del año 1 (diferencia = 0)', GRIS)
poner(mf, f'G{rk + 8}', f'=ROUND(G{R["k_total"]}-(Q{R["er_ventas"]}-Q{R["er_ebt"]}),0)', NEGRO, COP)
R['k_control'] = rk + 8

# ---------------- Precio de venta unitario (año 1) y precio sugerido
rp = R['sec_precio']
titulo_seccion(mf, rp, 'Precio de Venta Unitario (año 1)', ULT)
encabezado(mf, rp + 1, ['Bien y / o Servicio', 'Precio del Bien y/o Servicio', 'Cantidad de Bienes y / o Servicios', 'Margen de Contribucion', 'Total Ventas', '% margen'])
mf.row_dimensions[rp + 1].height = 42
filas_p = [
    ('Suscripción mensual por unidad residencial', f'=AVERAGE(E{R["pv"]}:P{R["pv"]})', f'=Q{R["uni"]}', f'=H{rp + 2}-Q{R["c_t1"]}-{P["comision"]}*H{rp + 2}'),
    ('Implementación y capacitación por copropiedad', f'=AVERAGE(E{R["pv_i"]}:P{R["pv_i"]})', f'=Q{R["uni_i"]}', f'=H{rp + 3}-Q{R["c_t2"]}-{P["comision"]}*H{rp + 3}'),
]
for i, (d, precio, cant, marg) in enumerate(filas_p):
    f = rp + 2 + i
    poner(mf, f'D{f}', d, NEGRO, borde=True)
    poner(mf, f'E{f}', precio, NEGRO, COP, borde=True)
    poner(mf, f'F{f}', cant, NEGRO, UND, borde=True)
    poner(mf, f'G{f}', marg, NEGRO, COP, borde=True)
    poner(mf, f'H{f}', f'=+E{f}*F{f}', NEGRO, COP, borde=True)
    poner(mf, f'I{f}', f'=IF(H{f}=0,0,G{f}/H{f})', NEGRO, PCT, borde=True)
R['p_total'] = rp + 4
poner(mf, f'D{R["p_total"]}', 'Total =', NEGRITA, relleno=RELLENO_TOTAL, borde=True)
for col, fmt in (('F', UND), ('G', COP), ('H', COP)):
    poner(mf, f'{col}{R["p_total"]}', f'=SUM({col}{rp + 2}:{col}{rp + 3})', NEGRITA, fmt, RELLENO_TOTAL, borde=True)
poner(mf, f'I{R["p_total"]}', f'=IF(H{R["p_total"]}=0,0,G{R["p_total"]}/H{R["p_total"]})', NEGRITA, PCT, RELLENO_TOTAL, borde=True)
poner(mf, f'D{rp + 6}', 'Cálculo del precio sugerido (método de la plantilla: PV = CT × 1 / (1 − MU))', NEGRITA)
R['ps_ct'] = rp + 7
R['ps_mu'] = rp + 8
R['ps_pv'] = rp + 9
R['ps_act'] = rp + 10
R['ps_hol'] = rp + 11
poner(mf, f'D{rp + 7}', 'CT = costo total por unidad residencial al mes (año 3, ritmo estable)', NEGRO)
poner(mf, f'D{rp + 8}', 'MU = margen de utilidad objetivo', NEGRO)
poner(mf, f'E{rp + 8}', f'={P["mu"]}', VERDE_F, PCT)
poner(mf, f'D{rp + 9}', 'PV = precio sugerido por unidad al mes', NEGRITA)
poner(mf, f'E{rp + 9}', f'=E{rp + 7}/(1-E{rp + 8})', NEGRITA, COP)
poner(mf, f'D{rp + 10}', 'Precio actual por unidad al mes (año 3, con incremento)', NEGRO)
poner(mf, f'D{rp + 11}', 'Holgura = precio actual − precio sugerido', NEGRO)
poner(mf, f'E{rp + 11}', f'=E{rp + 10}-E{rp + 9}', NEGRITA, COP)
poner(mf, f'D{rp + 12}', 'El costo del año 3 sale de la hoja Proyección 36 meses (escenario seleccionado).', GRIS)

mf.column_dimensions['A'].width = 2
mf.column_dimensions['B'].width = 2
mf.column_dimensions['C'].width = 2
mf.column_dimensions['D'].width = 54
for col in range(5, ULT + 1):
    mf.column_dimensions[L(col)].width = 15
mf.column_dimensions['E'].width = 22
mf.freeze_panes = 'E4'
mf.sheet_view.zoomScale = 90

# =====================================================================================================
# HOJA: Proyección 36 meses (tres escenarios)
# =====================================================================================================
py = wb.create_sheet('Proyección 36 meses')
poner(py, 'A1', 'Horisoft · Proyección a 36 meses por escenario', TITULO)
poner(py, 'A2', 'Mismas fórmulas del Modelo financiero, ampliadas a tres años. Año 1 usa los valores del Modelo financiero; años 2 y 3 aplican los factores de crecimiento de Supuestos.', GRIS)
FM, LM = 2, 37          # columnas B..AK
A1, A2, A3 = 39, 40, 41  # columnas AM, AN, AO (totales por año)
poner(py, 'A3', 'N.º de mes', GRIS)
poner(py, 'A4', 'Año', GRIS)
for m in range(1, 37):
    poner(py, f'{L(FM + m - 1)}3', m, GRIS, ENT)
    poner(py, f'{L(FM + m - 1)}4', f'=ROUNDUP({L(FM + m - 1)}3/12,0)', GRIS, ENT)
for k, t in zip((A1, A2, A3), ('Año 1', 'Año 2', 'Año 3')):
    c = py.cell(row=3, column=k, value=t)
    c.font = BLANCA
    c.fill = RELLENO_ENC
    c.alignment = Alignment(horizontal='center')
    poner(py, f'{L(k)}4', int(t[-1]), GRIS, ENT)

ESC = {}   # escenario -> diccionario de filas
nom_a, nom_t, nom_v = (f"'Modelo financiero'!$W${R[k]}" for k in ('nom_adm', 'nom_tec', 'nom_ven'))
adm_otros = f"('Modelo financiero'!$E${R['adm_total']}-'Modelo financiero'!$E${R['adm_sueldos']})"
dep_m = f"'Modelo financiero'!$E${R['dep_total']}"
bloque = 6
for idx, (nombre, mult) in enumerate((('Pesimista', P['mult_pes']), ('Base', P['mult_base']), ('Optimista', P['mult_opt']))):
    b = bloque + idx * 26
    for col in range(1, LM + 1):
        py.cell(row=b, column=col).fill = RELLENO_SEC
    py.cell(row=b, column=1, value=f'Escenario {nombre}').font = BLANCA
    f = {k: b + i + 1 for i, k in enumerate(['nuevas', 'cancel', 'activas', 'uni', 'precio', 'v_sus', 'v_imp', 'ventas', 'compras', 'mod', 'cv', 'adm', 'ven', 'dep', 'fin', 'ebt', 'imp', 'un', 'pos', 'flujo', 'acum'])}
    ESC[nombre] = f
    etiquetas = {'nuevas': 'Copropiedades nuevas', 'cancel': 'Copropiedades que cancelan', 'activas': 'Copropiedades activas (fin de mes)', 'uni': 'Unidades residenciales activas',
                 'precio': 'Precio por unidad al mes', 'v_sus': 'Ventas por suscripción', 'v_imp': 'Ventas por implementación', 'ventas': 'Total ventas',
                 'compras': 'Compras (costos directos)', 'mod': 'Mano de obra directa', 'cv': 'Costo de ventas', 'adm': 'Gastos administrativos', 'ven': 'Gastos de ventas',
                 'dep': 'Depreciación', 'fin': 'Gastos financieros', 'ebt': 'Utilidad antes de impuestos', 'imp': 'Impuestos', 'un': 'Utilidad neta',
                 'pos': 'Mes con utilidad neta positiva', 'flujo': 'Flujo de caja simplificado (utilidad neta + depreciación)', 'acum': 'Flujo de caja simplificado acumulado'}
    for k, fila in f.items():
        poner(py, f'A{fila}', etiquetas[k], NEGRITA if k in ('ventas', 'un', 'activas') else NEGRO)
    for m in range(1, 37):
        c, p = L(FM + m - 1), L(FM + m - 2)
        y = f'{c}$4'
        fx = {
            'nuevas': f'=INDEX({CAL_BASE},{c}$3)*{mult}',
            'cancel': f'=N({p}{f["activas"]})*{P["churn"]}',
            'activas': f'=N({p}{f["activas"]})+{c}{f["nuevas"]}-{c}{f["cancel"]}',
            'uni': f'={c}{f["activas"]}*{P["unidades"]}',
            'precio': f'={P["precio"]}*INDEX({FACT_PRE},{y})',
            'v_sus': f'={c}{f["uni"]}*{c}{f["precio"]}',
            'v_imp': f'={c}{f["nuevas"]}*{P["tarifa_impl"]}*INDEX({FACT_PRE},{y})',
            'ventas': f'={c}{f["v_sus"]}+{c}{f["v_imp"]}',
            'compras': f'=({c}{f["activas"]}*{P["infra_var"]}+{c}{f["nuevas"]}*{P["costo_impl"]}+{P["infra_fija"]})*INDEX({FACT_COS},{y})',
            'mod': f'={nom_t}*INDEX({FACT_NOM},{y})',
            'cv': f'={c}{f["compras"]}+{c}{f["mod"]}',
            'adm': f'={nom_a}*INDEX({FACT_NOM},{y})+{adm_otros}*INDEX({FACT_COS},{y})',
            'ven': f'={nom_v}*INDEX({FACT_NOM},{y})+{P["comision"]}*{c}{f["ventas"]}+({P["transporte"]}+{P["publicidad"]})*INDEX({FACT_COS},{y})',
            'dep': f'={dep_m}',
            'fin': f'={P["gfin"]}',
            'ebt': f'={c}{f["ventas"]}-{c}{f["cv"]}-{c}{f["adm"]}-{c}{f["ven"]}-{c}{f["dep"]}-{c}{f["fin"]}',
            'imp': f'=MAX(0,{c}{f["ebt"]})*{P["impuesto"]}',
            'un': f'={c}{f["ebt"]}-{c}{f["imp"]}',
            'pos': f'=IF({c}{f["un"]}>0,{c}$3,"")',
            'flujo': f'={c}{f["un"]}+{c}{f["dep"]}',
            'acum': f'=N({p}{f["acum"]})+{c}{f["flujo"]}',
        }
        for k, fila in f.items():
            fmt = UND if k in ('nuevas', 'cancel', 'activas', 'uni') else (ENT if k == 'pos' else COP)
            poner(py, f'{c}{fila}', fx[k], NEGRO, fmt)
    # Totales anuales
    for k, fila in f.items():
        if k in ('precio', 'pos', 'acum'):
            continue
        for col_a, anio in ((A1, 1), (A2, 2), (A3, 3)):
            if k == 'activas':
                fila_f = f'=INDEX($B{fila}:$AK{fila},{anio * 12})'
            else:
                fila_f = f'=SUMIF($B$4:$AK$4,{L(col_a)}$4,$B{fila}:$AK{fila})'
            poner(py, f'{L(col_a)}{fila}', fila_f, NEGRITA, UND if k in ('nuevas', 'cancel', 'activas', 'uni') else COP)
    for col_a in (A1, A2, A3):
        poner(py, f'{L(col_a)}{f["acum"]}', f'=INDEX($B{f["acum"]}:$AK{f["acum"]},{(col_a - A1 + 1) * 12})', NEGRITA, COP)
    poner(py, f'{L(A1)}{f["pos"]}', f'=IF(COUNT($B{f["pos"]}:$AK{f["pos"]})=0,"Sin utilidad en 36 meses",MIN($B{f["pos"]}:$AK{f["pos"]}))', NEGRITA, ENT)
py.column_dimensions['A'].width = 52
for col in range(2, A3 + 1):
    py.column_dimensions[L(col)].width = 14
py.freeze_panes = 'B5'
py.sheet_view.zoomScale = 90

# enlace del costo unitario (año 3) del escenario seleccionado al Modelo financiero
sel = lambda campo: f'CHOOSE({P["escenario"]},\'Proyección 36 meses\'!{{c0}},\'Proyección 36 meses\'!{{c1}},\'Proyección 36 meses\'!{{c2}})'
def elegir(col, campo):
    refs = [f"'Proyección 36 meses'!{L(col)}{ESC[n][campo]}" for n in ('Pesimista', 'Base', 'Optimista')]
    return f'CHOOSE({P["escenario"]},{refs[0]},{refs[1]},{refs[2]})'
costo_y3 = f'({elegir(A3, "cv")}+{elegir(A3, "adm")}+{elegir(A3, "ven")}+{elegir(A3, "dep")}+{elegir(A3, "fin")})'
poner(mf, f'E{R["ps_ct"]}', f'={costo_y3}/{elegir(A3, "uni")}', VERDE_F, COP)
poner(mf, f'E{R["ps_act"]}', f"={P['precio']}*INDEX({FACT_PRE},3)", VERDE_F, COP)

# =====================================================================================================
# HOJA: Viabilidad financiera
# =====================================================================================================
vb = wb.create_sheet('Viabilidad financiera')
poner(vb, 'A1', 'Horisoft · Viabilidad financiera del emprendimiento', TITULO)
poner(vb, 'A2', 'VAN, TIR, recuperación de la inversión y punto de equilibrio a tres años, por escenario. Los resultados se recalculan al cambiar los supuestos.', GRIS)


def enc_v(fila, textos, col0=1):
    for i, t in enumerate(textos):
        c = vb.cell(row=fila, column=col0 + i, value=t)
        c.font = BLANCA
        c.fill = RELLENO_ENC
        c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)


def sec_v(fila, texto, n=6):
    for col in range(1, n + 1):
        vb.cell(row=fila, column=col).fill = RELLENO_SEC
    vb.cell(row=fila, column=1, value=texto).font = BLANCA


mfq = lambda ref: f"'Modelo financiero'!{ref}"
pyq = lambda col, campo, nom: f"'Proyección 36 meses'!{L(col)}{ESC[nom][campo]}"

# 1. Resumen del año 1
v = 4
sec_v(v, '1. Resumen del año 1 (escenario seleccionado en Supuestos)'); v += 1
resumen = [
    ('Ventas del año 1 (COP)', f'={mfq("Q" + str(R["er_ventas"]))}', COP),
    ('Utilidad bruta del año 1 (COP)', f'={mfq("Q" + str(R["er_ub"]))}', COP),
    ('Utilidad neta del año 1 (COP)', f'={mfq("Q" + str(R["er_un"]))}', COP),
    ('Margen neto del año 1', f'=IF(B{v}=0,0,B{v + 2}/B{v})', PCT),
    ('Copropiedades activas a diciembre de 2027', f'={mfq("Q" + str(R["activas"]))}', UND),
    ('Saldo mínimo de caja en el año 1 (COP)', f'={mfq("Q" + str(rc + 19))}', COP),
    ('Control del modelo: costos del año 1 cuadran con el estado de resultados (0 = correcto)', f'={mfq("G" + str(R["k_control"]))}', COP),
    ('Control del modelo: utilidad neta del año 1 igual a la de la proyección a 36 meses (0 = correcto)',
     f'=ROUND({mfq("Q" + str(R["er_un"]))}-CHOOSE({P["escenario"]},{pyq(A1, "un", "Pesimista")},{pyq(A1, "un", "Base")},{pyq(A1, "un", "Optimista")}),0)', COP),
]
for i, (t, fx, fmt) in enumerate(resumen):
    poner(vb, f'A{v + i}', t, NEGRO, borde=True)
    poner(vb, f'B{v + i}', fx, VERDE_F if i != 3 else NEGRO, fmt, borde=True)
R_V1 = v
v += len(resumen) + 1

# 2. Comparación por escenario
sec_v(v, '2. Proyección a 3 años por escenario (COP)'); v += 1
enc_v(v, ['Concepto', 'Año 0', 'Año 1', 'Año 2', 'Año 3']); v += 1
VB = {}
inv0 = f"-({mfq('G' + str(R['act_total']))}+{P['constitucion']})"
for nom in ('Pesimista', 'Base', 'Optimista'):
    poner(vb, f'A{v}', f'Escenario {nom}', NEGRITA, relleno=RELLENO_SUB)
    for col in range(2, 6):
        vb.cell(row=v, column=col).fill = RELLENO_SUB
    v += 1
    filas = {}
    for k, etiqueta, campo in (('ventas', 'Ventas', 'ventas'), ('un', 'Utilidad neta', 'un'), ('dep', 'Depreciación', 'dep')):
        poner(vb, f'A{v}', etiqueta, NEGRO, borde=True)
        for j, col_a in enumerate((A1, A2, A3)):
            poner(vb, f'{L(3 + j)}{v}', f'={pyq(col_a, campo, nom)}', VERDE_F, COP, borde=True)
        poner(vb, f'B{v}', None, NEGRO, borde=True)
        filas[k] = v
        v += 1
    poner(vb, f'A{v}', 'Flujo de caja libre (utilidad neta + depreciación; año 0 = inversión inicial)', NEGRITA, borde=True)
    poner(vb, f'B{v}', f'={inv0}', VERDE_F, COP, borde=True)
    for j in range(3):
        poner(vb, f'{L(3 + j)}{v}', f'={L(3 + j)}{filas["un"]}+{L(3 + j)}{filas["dep"]}', NEGRO, COP, borde=True)
    filas['fcl'] = v
    v += 1
    poner(vb, f'A{v}', 'Flujo acumulado', NEGRO, borde=True)
    poner(vb, f'B{v}', f'=B{filas["fcl"]}', NEGRO, COP, borde=True)
    for j in range(3):
        poner(vb, f'{L(3 + j)}{v}', f'={L(2 + j)}{v}+{L(3 + j)}{filas["fcl"]}', NEGRO, COP, borde=True)
    filas['acum'] = v
    v += 1
    VB[nom] = filas
v += 1

# 3. Indicadores
sec_v(v, '3. Indicadores de viabilidad por escenario'); v += 1
enc_v(v, ['Indicador', 'Pesimista', 'Base', 'Optimista', 'Cómo se interpreta']); v += 1
ind = {}


def fila_ind(clave, etiqueta, fn, fmt, nota):
    global v
    poner(vb, f'A{v}', etiqueta, NEGRO, borde=True)
    for j, nom in enumerate(('Pesimista', 'Base', 'Optimista')):
        poner(vb, f'{L(2 + j)}{v}', fn(nom, VB[nom], L(2 + j)), NEGRO, fmt, borde=True)
        vb[f'{L(2 + j)}{v}'].alignment = Alignment(horizontal='right')
    poner(vb, f'E{v}', nota, GRIS, borde=True, alin=Alignment(wrap_text=True, vertical='top'))
    ind[clave] = v
    v += 1


tasa = P['tasa_desc']
fila_ind('van', 'VAN (valor actual neto, COP)', lambda n, f, c: f'=B{f["fcl"]}+NPV({tasa},C{f["fcl"]}:E{f["fcl"]})', COP, 'Mayor que 0: el proyecto crea valor por encima de la tasa de descuento en 3 años (sin valor residual).')
fila_ind('tir', 'TIR (tasa interna de retorno)', lambda n, f, c: f'=IFERROR(IRR(B{f["fcl"]}:E{f["fcl"]}),"No aplica")', PCT, 'Mayor que la tasa de descuento: conviene invertir. «No aplica» si los flujos no se recuperan.')
fila_ind('pri', 'Periodo de recuperación (años)', lambda n, f, c: f'=IF(B{f["acum"]}>=0,0,IF(C{f["acum"]}>=0,-B{f["acum"]}/C{f["fcl"]},IF(D{f["acum"]}>=0,1-C{f["acum"]}/D{f["fcl"]},IF(E{f["acum"]}>=0,2-D{f["acum"]}/E{f["fcl"]},"No se recupera en 3 años"))))', '0.0', 'Tiempo que tarda el flujo acumulado en volverse positivo.')
fila_ind('rbc', 'Relación beneficio / costo', lambda n, f, c: f'=IFERROR(NPV({tasa},C{f["ventas"]}:E{f["ventas"]})/(NPV({tasa},C{f["ventas"]}:E{f["ventas"]})-NPV({tasa},C{f["un"]}:E{f["un"]})-B{f["fcl"]}),0)', '0.00', 'Valor actual de las ventas sobre el valor actual de los costos más la inversión. Mayor que 1: los ingresos superan los costos.')
fila_ind('mn3', 'Margen neto del año 3', lambda n, f, c: f'=IF(E{f["ventas"]}=0,0,E{f["un"]}/E{f["ventas"]})', PCT, 'Utilidad neta sobre ventas en el tercer año.')
fila_ind('act3', 'Copropiedades activas a fin del año 3', lambda n, f, c: f'={pyq(A3, "activas", n)}', UND, 'Tamaño de la cartera de clientes al cierre de 2029.')
fila_ind('mes', 'Primer mes con utilidad neta positiva (n.º de mes)', lambda n, f, c: f'={pyq(A1, "pos", n)}', ENT, 'Mes de la proyección (1 = enero de 2027) en que el negocio deja de perder dinero.')
fila_ind('fin', 'Necesidad máxima de financiación (COP)', lambda n, f, c: f'={P["constitucion"]}-MIN(0,MIN(\'Proyección 36 meses\'!$B{ESC[n]["acum"]}:$AK{ESC[n]["acum"]}))', COP, 'Capital de trabajo para cubrir las pérdidas iniciales y la constitución, sin contar activos aportados en especie.')
fila_ind('cob', '¿El aporte de socios cubre esa necesidad?', lambda n, f, c: f'=IF({P["caja_inicial"]}>={c}{ind["fin"]},"Sí","No: falta financiación")', None, 'Compara el aporte de socios en efectivo (Supuestos) con la necesidad máxima de financiación.')
for k in ind.values():
    vb.row_dimensions[k].height = 30
v += 1

# 4. Punto de equilibrio
sec_v(v, '4. Punto de equilibrio (estructura de costos del año 1)'); v += 1
pe0 = v
filas_pe = [
    ('Costos fijos mensuales (infraestructura fija, nómina, administración, ventas fijas y depreciación)',
     f"={P['infra_fija']}+{mfq('W' + str(R['nom_total']))}+{mfq('E' + str(R['adm_total']))}-{mfq('E' + str(R['adm_sueldos']))}+{P['transporte']}+{P['publicidad']}+{mfq('E' + str(R['dep_total']))}+{P['gfin']}", COP),
    ('Ingreso mensual por copropiedad activa (unidades × precio)', f"={P['unidades']}*{P['precio']}", COP),
    ('Margen de contribución por copropiedad activa al mes (después de comisión e infraestructura variable)', f'=B{pe0 + 1}*(1-{P["comision"]})-{P["infra_var"]}', COP),
    ('Punto de equilibrio: copropiedades activas necesarias', f'=IF(B{pe0 + 2}<=0,"No aplica",B{pe0}/B{pe0 + 2})', UND),
    ('Punto de equilibrio: unidades residenciales', f'=IF(ISNUMBER(B{pe0 + 3}),B{pe0 + 3}*{P["unidades"]},"No aplica")', ENT),
    ('Punto de equilibrio: ventas mensuales por suscripción (COP)', f'=IF(ISNUMBER(B{pe0 + 3}),B{pe0 + 3}*B{pe0 + 1},"No aplica")', COP),
]
for i, (t, fx, fmt) in enumerate(filas_pe):
    poner(vb, f'A{pe0 + i}', t, NEGRO, borde=True, alin=Alignment(wrap_text=True, vertical='top'))
    poner(vb, f'B{pe0 + i}', fx, NEGRO, fmt, borde=True)
    vb.row_dimensions[pe0 + i].height = 28
v = pe0 + len(filas_pe) + 1

# 5. Conclusión automática
sec_v(v, '5. Lectura de resultados (escenario base)'); v += 1
base = ind
textos = [
    f'="VAN a 3 años: COP "&TEXT(C{ind["van"]},"#,##0")&" con una tasa de descuento de "&TEXT({tasa},"0.0%")&". "&IF(C{ind["van"]}>0,"Es positivo: el escenario base es viable.","Es negativo: el escenario base no recupera la inversión en 3 años.")',
    f'="TIR: "&IF(ISNUMBER(C{ind["tir"]}),TEXT(C{ind["tir"]},"0.0%"),"no aplica")&". Recuperación de la inversión: "&IF(ISNUMBER(C{ind["pri"]}),TEXT(C{ind["pri"]},"0.0")&" años","no se recupera en 3 años")&"."',
    f'="Necesidad máxima de financiación: COP "&TEXT(C{ind["fin"]},"#,##0")&". Aporte de socios previsto: COP "&TEXT({P["caja_inicial"]},"#,##0")&" ("&C{ind["cob"]}&")."',
    f'="Punto de equilibrio: "&IF(ISNUMBER(B{pe0 + 3}),TEXT(B{pe0 + 3},"0")&" copropiedades activas","no aplica")&" (cartera prevista a fin del año 3: "&TEXT(C{ind["act3"]},"0")&")."',
    f'="Con el escenario pesimista el VAN es COP "&TEXT(B{ind["van"]},"#,##0")&": el modelo depende de conseguir nuevas copropiedades al ritmo previsto y de validar el precio por unidad."',
]
for t in textos:
    poner(vb, f'A{v}', t, NEGRO, alin=Alignment(wrap_text=True, vertical='top'))
    vb.merge_cells(start_row=v, start_column=1, end_row=v, end_column=5)
    vb.row_dimensions[v].height = 32
    v += 1
v += 1
poner(vb, f'A{v}', 'Limitaciones: horizonte de 3 años sin valor residual; el flujo de caja libre simplifica el capital de trabajo (cobros y pagos) y los impuestos usan la tasa de la plantilla. Todas las cifras son supuestos del equipo por validar con clientes reales.', GRIS, alin=Alignment(wrap_text=True, vertical='top'))
vb.merge_cells(start_row=v, start_column=1, end_row=v, end_column=5)
vb.row_dimensions[v].height = 40
v += 2

# Gráfico: utilidad neta por año y escenario
tab = v
sec_v(v, 'Datos del gráfico: utilidad neta anual por escenario (COP)', 4); v += 1
enc_v(v, ['Escenario', 'Año 1', 'Año 2', 'Año 3']); v += 1
for nom in ('Pesimista', 'Base', 'Optimista'):
    poner(vb, f'A{v}', nom, NEGRO, borde=True)
    for j in range(3):
        poner(vb, f'{L(2 + j)}{v}', f'={L(3 + j)}{VB[nom]["un"]}', NEGRO, COP, borde=True)
    v += 1
ch = BarChart()
ch.type = 'col'
ch.title = 'Utilidad neta anual por escenario (COP)'
ch.y_axis.title = 'COP'
ch.x_axis.title = 'Escenario'
ch.add_data(Reference(vb, min_col=2, max_col=4, min_row=tab + 1, max_row=tab + 4), titles_from_data=True)
ch.set_categories(Reference(vb, min_col=1, min_row=tab + 2, max_row=tab + 4))
ch.roundedCorners = False
ch.legend.overlay = False
ch.title.overlay = False
ch.x_axis.title.overlay = False
ch.y_axis.title.overlay = False
ch.x_axis.delete = False
ch.y_axis.delete = False
ch.y_axis.number_format = '#,##0'
ch.height, ch.width = 9, 20
vb.add_chart(ch, f'G4')
vb.column_dimensions['A'].width = 74
for col in 'BCD':
    vb.column_dimensions[col].width = 20
vb.column_dimensions['E'].width = 60
vb.freeze_panes = 'A4'

# =====================================================================================================
# HOJA: Portada
# =====================================================================================================
pt = wb.create_sheet('Portada', 0)
pt.sheet_view.showGridLines = False
poner(pt, 'B2', 'SERVICIO NACIONAL DE APRENDIZAJE · SENA · REGIONAL QUINDÍO', GRIS)
poner(pt, 'B4', 'Plan de negocio. Modelo financiero', Font(name=FUENTE, size=22, bold=True, color='0B1F5C'))
poner(pt, 'B5', 'Proyectar viabilidad financiera del emprendimiento', Font(name=FUENTE, size=14, color='2F7D1A'))
poner(pt, 'B7', 'Emprendimiento', NEGRITA); poner(pt, 'C7', 'Horisoft · Administración de propiedad horizontal')
poner(pt, 'B8', 'Evidencia', NEGRITA); poner(pt, 'C8', 'GA10-240201529-AA3-EV01 · Plan de negocio. Modelo financiero. Proyectar viabilidad financiera del emprendimiento')
poner(pt, 'B9', 'Instructor', NEGRITA); poner(pt, 'C9', 'Jaime Alberto Londoño')
poner(pt, 'B10', 'Fecha', NEGRITA); poner(pt, 'C10', FECHA)
poner(pt, 'B11', 'Equipo emprendedor', NEGRITA)
for i, n in enumerate(EQUIPO):
    poner(pt, f'C{11 + i}', n)
poner(pt, 'B17', 'Base', NEGRITA); poner(pt, 'C17', 'Modelo Canvas de Horisoft (GA10-240201529-AA2-EV02) y plantilla guía «Modelo guía de estado financiero»')
poner(pt, 'B19', 'Contenido del libro', Font(name=FUENTE, size=12, bold=True, color='0B1F5C'))
hojas = [('Supuestos', 'Todos los datos de entrada, con su fuente. Aquí se cambia el escenario (1, 2 o 3).'),
         ('Modelo financiero', 'Estructura de la plantilla guía para el año 1, mes a mes: ventas, compras, costos, precio, administración y nómina, activos, gastos de ventas, depreciación, flujo de caja y estado de resultados.'),
         ('Proyección 36 meses', 'Los mismos cálculos en tres años y tres escenarios (pesimista, base, optimista).'),
         ('Viabilidad financiera', 'VAN, TIR, recuperación de la inversión, punto de equilibrio, necesidad de financiación y lectura de resultados.')]
for i, (h, d) in enumerate(hojas):
    poner(pt, f'B{20 + i}', h, NEGRITA)
    poner(pt, f'C{20 + i}', d, NEGRO, alin=Alignment(wrap_text=True, vertical='top'))
    pt.row_dimensions[20 + i].height = 32 if i == 1 else 18
poner(pt, 'B25', 'Cómo leer los colores', Font(name=FUENTE, size=12, bold=True, color='0B1F5C'))
poner(pt, 'B26', 'Azul', AZUL); poner(pt, 'C26', 'Dato de entrada que se puede cambiar.')
poner(pt, 'B27', 'Negro', NEGRO); poner(pt, 'C27', 'Fórmula. No se debe sobrescribir.')
poner(pt, 'B28', 'Verde', VERDE_F); poner(pt, 'C28', 'Vínculo a otra hoja.')
poner(pt, 'B29', 'Fondo amarillo', NEGRO, relleno=RELLENO_CLAVE); poner(pt, 'C29', 'Supuesto clave: el resultado es especialmente sensible a este valor.')
poner(pt, 'B31', 'Aviso', Font(name=FUENTE, size=12, bold=True, color='0B1F5C'))
poner(pt, 'B32', 'Horisoft todavía no tiene clientes reales. Los precios, volúmenes, salarios y costos son supuestos de trabajo del equipo, tomados del Modelo Canvas o razonados para este ejercicio, '
      'y deben validarse con entrevistas y un piloto. El salario mínimo y el auxilio de transporte son los decretados para 2026.', NEGRO, alin=Alignment(wrap_text=True, vertical='top'))
pt.merge_cells('B32:C32')
pt.row_dimensions[32].height = 52
pt.column_dimensions['A'].width = 3
pt.column_dimensions['B'].width = 24
pt.column_dimensions['C'].width = 110

for hoja in wb.worksheets:
    hoja.page_setup.orientation = 'landscape'
    hoja.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    hoja.page_setup.fitToWidth = 1
    hoja.page_setup.fitToHeight = 0

wb.move_sheet('Supuestos', offset=0)
destino = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('Modelo_Financiero_Horisoft.xlsx')
wb.save(destino)
print('Guardado', destino, '| hojas:', wb.sheetnames)
