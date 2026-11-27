#!/usr/bin/env python3
"""Genera los diagramas del manual técnico en docs/diagramas/.

Requisitos: Graphviz (comando `dot`), matplotlib, y una base MySQL/MariaDB ya migrada
con las variables MYSQL_* configuradas (el MER se lee del esquema real).

    python scripts/generar_diagramas.py                 # todo (el MER se lee de la base)
    python scripts/generar_diagramas.py --sql           # el MER se lee de docs/sql/02_esquema_mysql.sql
    python scripts/generar_diagramas.py --solo mer,secuencias   # solo algunos grupos

Grupos: componentes, casos_de_uso, actividades, secuencias, mer.
"""
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'horisoft.settings')
SALIDA = RAIZ / 'docs' / 'diagramas'
SALIDA.mkdir(parents=True, exist_ok=True)
FUENTE = 'DejaVu Sans'
COLORES = {'Estructura': '#1e3a8a', 'Reservas': '#047857', 'Atención': '#b45309', 'Finanzas': '#6d28d9',
           'Seguridad': '#be123c', 'Operación': '#0f766e', 'Trazabilidad': '#475569', 'Avisos': '#0369a1', 'Django': '#64748b'}
MODULO_APP = {'residentes': 'Estructura', 'usuarios': 'Estructura', 'reservas': 'Reservas', 'pqrs': 'Atención',
              'comunicaciones': 'Atención', 'documental': 'Atención', 'financiera': 'Finanzas', 'seguridad': 'Seguridad',
              'inventario': 'Operación', 'proveedores': 'Operación', 'configuracion': 'Operación',
              'auditoria': 'Trazabilidad', 'notificaciones': 'Avisos'}


def dot(nombre, codigo, dpi=130):
    ruta = SALIDA / f'{nombre}.png'
    subprocess.run(['dot', '-Tpng', f'-Gdpi={dpi}', '-o', str(ruta)], input=codigo.encode('utf-8'), check=True)
    print('  ', ruta.name)


def esc(t):
    return str(t).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


# ------------------------------------------------------------------ componentes
def componentes():
    def caja(id_, titulo, detalle='', color='#e2e8f0', borde='#475569'):
        det = f'<br/><font point-size="9" color="#334155">{esc(detalle)}</font>' if detalle else ''
        return f'{id_} [label=<<b>{esc(titulo)}</b>{det}> fillcolor="{color}" color="{borde}"];'
    apps = ('residentes · usuarios · reservas · pqrs<br/>financiera · comunicaciones · documental<br/>'
            'seguridad · inventario · proveedores<br/>configuracion · notificaciones · auditoria · api_v1')
    codigo = f'''digraph G {{
  graph [rankdir=TB fontname="{FUENTE}" fontsize=11 nodesep=0.4 ranksep=0.6 pad=0.3 compound=true];
  node [shape=box style="rounded,filled" fontname="{FUENTE}" fontsize=11 margin="0.15,0.1"];
  edge [fontname="{FUENTE}" fontsize=9 color="#334155"];
  subgraph cluster_cliente {{ label="Clientes"; style="rounded,dashed"; color="#94a3b8"; fontname="{FUENTE}";
    {caja('web', 'Navegador web', 'Plantillas Django + Bootstrap 5 + html5-qrcode (cámara)', '#dbeafe', '#1e3a8a')}
    {caja('movil', 'App Android', 'Login, zonas y reservas (consume api/v1)', '#dbeafe', '#1e3a8a')}
  }}
  subgraph cluster_servidor {{ label="Servidor de aplicación"; style="rounded,dashed"; color="#94a3b8"; fontname="{FUENTE}";
    {caja('nginx', 'Nginx', 'Proxy inverso · límite de login', '#fef3c7', '#b45309')}
    {caja('gunicorn', 'Gunicorn + WhiteNoise', 'WSGI y archivos estáticos', '#fef3c7', '#b45309')}
    django [label=<<b>Django 5.2 · Horisoft</b><br/><font point-size="9" color="#334155">{apps}</font>> fillcolor="#d1fae5" color="#047857"];
    {caja('drf', 'API REST /api/v1', 'DRF + SimpleJWT', '#d1fae5', '#047857')}
    {caja('servicios', 'Servicios transversales', 'file_validation · qrcode[pil] · select_for_update', '#d1fae5', '#047857')}
  }}
  subgraph cluster_datos {{ label="Datos"; style="rounded,dashed"; color="#94a3b8"; fontname="{FUENTE}";
    {caja('mysql', 'MySQL 8', '30 modelos propios + tablas de Django', '#ede9fe', '#6d28d9')}
    {caja('media', 'private_media/', 'Comprobantes y documentos privados', '#ede9fe', '#6d28d9')}
    {caja('redis', 'Redis (opcional)', 'Estado de throttling compartido', '#ede9fe', '#6d28d9')}
  }}
  {caja('express', 'backend-node (Express)', 'Prototipo independiente, no usado en producción', '#f1f5f9', '#94a3b8')}
  web -> nginx [label="HTTPS"]; movil -> nginx [label="HTTPS + JWT"];
  nginx -> gunicorn; gunicorn -> django; gunicorn -> drf; django -> servicios; drf -> django [label="reglas de negocio"];
  django -> mysql [label="ORM"]; django -> media [label="descarga autenticada"]; django -> redis [style=dashed];
}}'''
    dot('componentes', codigo, dpi=200)


# ------------------------------------------------------------------ casos de uso
def casos_de_uso():
    actores = {'adm': 'Administrador', 'ads': 'Administrativo', 'res': 'Residente', 'vig': 'Vigilante'}
    casos = {
        'Estructura y configuración': [('u1', 'Gestionar usuarios y parámetros', ['adm']), ('u2', 'Gestionar residentes,\\nunidades y residencias', ['adm']),
                                       ('u3', 'Consultar panel administrativo', ['adm', 'ads'])],
        'Finanzas': [('f1', 'Gestionar cuentas de cobro', ['adm', 'ads']), ('f2', 'Verificar pagos reportados', ['adm', 'ads']),
                     ('f3', 'Reportar pago', ['res']), ('f4', 'Adjuntar comprobante', []),
                     ('f5', 'Generar cobro masivo\\nde administración', ['adm', 'ads']),
                     ('f6', 'Corregir o anular\\ncuenta de cobro', ['adm'])],
        'Reservas': [('r1', 'Reservar zona común', ['res']), ('r2', 'Verificar reservas pagadas', ['adm', 'ads']), ('r3', 'Consultar disponibilidad', [])],
        'Visitas': [('v1', 'Definir política de visitas', ['adm']), ('v2', 'Generar QR de visita', ['res']), ('v3', 'Validar QR', ['vig', 'ads', 'adm']),
                    ('v4', 'Registrar intento de validación', []), ('v5', 'Registrar ingreso y salida', ['vig', 'ads', 'adm'])],
        'Comunicación y atención': [('c1', 'Publicar comunicados', ['adm', 'ads']), ('c2', 'Consultar comunicados y avisos', ['res', 'vig']),
                                    ('c3', 'Radicar y gestionar PQR', ['res', 'adm', 'ads']), ('c4', 'Gestionar documentos', ['adm', 'ads'])],
        'Inventario': [('i1', 'Registrar salida y retorno\\ncon documento firmable', ['adm', 'ads']),
                       ('i2', 'Registrar ingreso y\\ncorregir ítems', ['adm']),
                       ('i3', 'Adjuntar documento firmado', [])],
    }
    lineas = []
    for g, items in casos.items():
        lineas.append(f'subgraph "cluster_{g}" {{ label="{g}"; style="rounded"; color="#94a3b8"; fontname="{FUENTE}"; fontsize=10;')
        for i, t, _ in items:
            lineas.append(f'{i} [label="{t}" shape=ellipse style=filled fillcolor="#e0f2fe" color="#0369a1" fontname="{FUENTE}" fontsize=9];')
        lineas.append('}')
    for a, n in actores.items():
        lineas.append(f'{a} [label="{n}" shape=box style="filled,bold" fillcolor="#fef3c7" color="#b45309" fontname="{FUENTE}" fontsize=11 width=1.4];')
    for g, items in casos.items():
        for i, t, acts in items:
            for a in acts:
                lineas.append(f'{a} -> {i} [arrowhead=none color="#475569"];')
    lineas += [f'f3 -> f4 [style=dashed label="«include»" fontname="{FUENTE}" fontsize=8];', f'r1 -> r3 [style=dashed label="«include»" fontname="{FUENTE}" fontsize=8];',
               f'v3 -> v4 [style=dashed label="«include»" fontname="{FUENTE}" fontsize=8];', f'r1 -> f4 [style=dashed label="«include»" fontname="{FUENTE}" fontsize=8];',
               f'i1 -> i3 [style=dashed label="«include»" fontname="{FUENTE}" fontsize=8];',
               f'f6 -> f1 [style=dashed label="«extend»" fontname="{FUENTE}" fontsize=8];']
    dot('casos_de_uso', 'digraph G { graph [rankdir=LR nodesep=0.25 ranksep=1.2 pad=0.3 splines=true]; ' + '\n'.join(lineas) + '}', dpi=190)


# ------------------------------------------------------------------ MER
def esquema_desde_bd():
    import django
    django.setup()
    from django.db import connection
    base = connection.settings_dict['NAME']

    def q(sql, p=None):
        with connection.cursor() as c:
            c.execute(sql, p or [])
            cols = [x[0].lower() for x in c.description]
            return [dict(zip(cols, r)) for r in c.fetchall()]
    cols = q('SELECT table_name t, column_name c, column_key k, is_nullable n FROM information_schema.columns WHERE table_schema=%s ORDER BY table_name, ordinal_position', [base])
    fks = q('SELECT table_name t, column_name c, referenced_table_name rt FROM information_schema.key_column_usage WHERE table_schema=%s AND referenced_table_name IS NOT NULL', [base])
    return cols, fks


def esquema_desde_sql(ruta=None):
    """Misma información que esquema_desde_bd(), leída del volcado docs/sql/02_esquema_mysql.sql."""
    import re
    texto = (ruta or RAIZ / 'docs' / 'sql' / '02_esquema_mysql.sql').read_text(encoding='utf-8')
    cols, fks = [], []
    for tabla, cuerpo in re.findall(r'CREATE TABLE `(\w+)` \((.*?)\n\) ENGINE', texto, flags=re.S):
        pk = re.search(r'PRIMARY KEY \(`(\w+)`\)', cuerpo)
        pk = pk.group(1) if pk else None
        for linea in cuerpo.split('\n'):
            m = re.match(r'\s+`(\w+)` (.+?),?$', linea)
            if m:
                cols.append({'t': tabla, 'c': m.group(1), 'k': 'PRI' if m.group(1) == pk else '',
                             'n': 'NO' if 'NOT NULL' in m.group(2) else 'YES'})
        for c, rt in re.findall(r'FOREIGN KEY \(`(\w+)`\) REFERENCES `(\w+)`', cuerpo):
            fks.append({'t': tabla, 'c': c, 'rt': rt})
    return cols, fks


def mer(desde_sql=False):
    cols, fks = esquema_desde_sql() if desde_sql else esquema_desde_bd()
    tablas = {}
    for c in cols:
        tablas.setdefault(c['t'], []).append(c)
    fkcols = {(f['t'], f['c']) for f in fks}
    proyecto = {t for t in tablas if t.split('_')[0] in MODULO_APP}
    modulo = lambda t: MODULO_APP.get(t.split('_')[0], 'Django')  # noqa: E731

    def nodo_completo(t):
        color = COLORES[modulo(t)]
        filas = ''.join(
            f'<tr><td align="left" port="{esc(c["c"])}"><font point-size="9">{"<b>PK</b> " if c["k"] == "PRI" else ("<b>FK</b> " if (t, c["c"]) in fkcols else "      ")}{esc(c["c"])}</font></td></tr>'
            for c in tablas[t])
        return (f'"{t}" [shape=plain label=<<table border="0" cellborder="1" cellspacing="0" cellpadding="3">'
                f'<tr><td bgcolor="{color}"><font color="white" point-size="10"><b>{esc(t)}</b></font></td></tr>{filas}</table>>];')

    def nodo_compacto(t):
        color = COLORES[modulo(t)]
        return f'"{t}" [shape=box style=filled fillcolor="{color}" fontcolor=white fontname="{FUENTE}" fontsize=10 label="{t}"];'

    def edge(f):
        return f'"{f["t"]}" -> "{f["rt"]}" [dir=both arrowtail=crow arrowhead=tee color="#475569" arrowsize=0.7];'

    # MER general (solo nombres, agrupado por módulo)
    nodos = sorted(proyecto | {'auth_user'})
    por_modulo = {}
    for t in nodos:
        por_modulo.setdefault(modulo(t), []).append(t)
    lineas = []
    for m, ts in por_modulo.items():
        lineas.append(f'subgraph "cluster_{m}" {{ label="{m}"; fontname="{FUENTE}"; fontsize=12; style="rounded,dashed"; color="{COLORES[m]}"; fontcolor="{COLORES[m]}";')
        lineas += [nodo_compacto(t) for t in ts]
        lineas.append('}')
    for f in fks:
        if f['t'] in nodos and f['rt'] in nodos:
            if f['rt'] == 'auth_user':
                lineas.append(f'"{f["t"]}" -> "auth_user" [dir=both arrowtail=crow arrowhead=tee color="#94a3b8" style=dotted constraint=false arrowsize=0.6];')
            else:
                lineas.append(edge(f))
    dot('mer_general', f'digraph G {{ graph [rankdir=LR nodesep=0.25 ranksep=0.8 pad=0.3 splines=true compound=true]; node [fontname="{FUENTE}"]; {" ".join(lineas)} }}', dpi=180)

    grupos = {
        'mer_estructura': ['residentes', 'usuarios'],
        'mer_finanzas': ['financiera'],
        'mer_seguridad': ['seguridad'],
        'mer_servicios': ['reservas', 'pqrs', 'comunicaciones', 'documental', 'notificaciones'],
        'mer_operacion': ['inventario', 'proveedores', 'configuracion', 'auditoria'],
    }
    for nombre, apps in grupos.items():
        principales = sorted(t for t in proyecto if t.split('_')[0] in apps)
        vecinos = set()
        for f in fks:
            if f['t'] in principales and f['rt'] not in principales:
                vecinos.add(f['rt'])
        lineas = [nodo_completo(t) for t in principales] + [nodo_compacto(t) for t in sorted(vecinos)]
        lineas += [edge(f) for f in fks if f['t'] in principales and f['rt'] in set(principales) | vecinos]
        dot(nombre, f'digraph G {{ graph [rankdir=LR nodesep=0.35 ranksep=0.9 pad=0.3 splines=true]; node [fontname="{FUENTE}"]; {" ".join(lineas)} }}', dpi=110)


# ------------------------------------------------------------------ actividades
def actividades():
    est = f'fontname="{FUENTE}" fontsize=10'
    reserva = f'''digraph G {{ graph [rankdir=TB nodesep=0.5 ranksep=0.45 pad=0.3]; node [{est} style=filled]; edge [{est} fontsize=9];
 ini [shape=circle label="" fillcolor="#0f172a" width=0.25]; fin [shape=doublecircle label="" fillcolor="#0f172a" width=0.25];
 a1 [shape=box style="rounded,filled" fillcolor="#dbeafe" label="Residente elige zona, fecha y horario"];
 d1 [shape=diamond fillcolor="#fef3c7" label="¿La zona tiene costo?"];
 a2 [shape=box style="rounded,filled" fillcolor="#dbeafe" label="Adjunta comprobante\\n(JPG, PNG o PDF, máx. 5 MB)"];
 a3 [shape=box style="rounded,filled" fillcolor="#d1fae5" label="Sistema bloquea la zona y\\nrevalida cruces (transacción)"];
 d2 [shape=diamond fillcolor="#fef3c7" label="¿Horario libre y\\narchivo válido?"];
 e1 [shape=box style="rounded,filled" fillcolor="#fee2e2" label="Rechaza la solicitud con mensaje"];
 a4 [shape=box style="rounded,filled" fillcolor="#d1fae5" label="Crea reserva Pendiente\\n(horario apartado para todos)"];
 a5 [shape=box style="rounded,filled" fillcolor="#e0f2fe" label="Administrador revisa el comprobante"];
 d3 [shape=diamond fillcolor="#fef3c7" label="¿Comprobante válido?"];
 a6 [shape=box style="rounded,filled" fillcolor="#d1fae5" label="Reserva Confirmada\\ny aviso al residente"];
 a7 [shape=box style="rounded,filled" fillcolor="#fee2e2" label="Reserva Cancelada,\\nhorario liberado y aviso con motivo"];
 ini -> a1 -> d1; d1 -> a2 [label="Sí"]; d1 -> a3 [label="No"]; a2 -> a3 -> d2; d2 -> e1 [label="No"]; d2 -> a4 [label="Sí"]; e1 -> fin;
 a4 -> a5 -> d3; d3 -> a6 [label="Sí"]; d3 -> a7 [label="No"]; a6 -> fin; a7 -> fin; }}'''
    dot('actividad_reserva', reserva, dpi=120)
    qr = f'''digraph G {{ graph [rankdir=TB nodesep=0.5 ranksep=0.45 pad=0.3]; node [{est} style=filled]; edge [{est} fontsize=9];
 ini [shape=circle label="" fillcolor="#0f172a" width=0.25]; fin [shape=doublecircle label="" fillcolor="#0f172a" width=0.25];
 a1 [shape=box style="rounded,filled" fillcolor="#dbeafe" label="Residente solicita un QR\\n(visitante, documento, vigencia;\\npuede iniciar desde ahora)"];
 d1 [shape=diamond fillcolor="#fef3c7" label="¿Dentro de la ventana horaria\\ny del límite de QR activos?"];
 e1 [shape=box style="rounded,filled" fillcolor="#fee2e2" label="Rechaza la generación"];
 a2 [shape=box style="rounded,filled" fillcolor="#d1fae5" label="Crea autorización con token\\naleatorio de un solo uso y muestra el QR"];
 a3 [shape=box style="rounded,filled" fillcolor="#dbeafe" label="En portería se escanea el QR\\no se escribe el código"];
 a4 [shape=box style="rounded,filled" fillcolor="#d1fae5" label="Sistema normaliza el texto leído y valida\\nen una transacción: estado, vigencia y copropiedad"];
 d2 [shape=diamond fillcolor="#fef3c7" label="¿Código válido?"];
 e2 [shape=box style="rounded,filled" fillcolor="#fee2e2" label="Rechaza indicando el motivo (no encontrado,\\naún no vigente, vencido, usado, cancelado\\no de otra copropiedad)"];
 a5 [shape=box style="rounded,filled" fillcolor="#d1fae5" label="Crea el Visitante con origen QR,\\nmarca el QR como Usado"];
 a6 [shape=box style="rounded,filled" fillcolor="#e0f2fe" label="Registra el intento\\n(solo huella del token)"];
 ini -> a1 -> d1; d1 -> e1 [label="No"]; d1 -> a2 [label="Sí"]; e1 -> fin; a2 -> a3 -> a4 -> d2; d2 -> e2 [label="No"]; d2 -> a5 [label="Sí"];
 e2 -> a6; a5 -> a6; a6 -> fin; }}'''
    dot('actividad_qr', qr, dpi=120)
    inventario = f'''digraph G {{ graph [rankdir=TB nodesep=0.5 ranksep=0.42 pad=0.3]; node [{est} style=filled]; edge [{est} fontsize=9];
 ini [shape=circle label="" fillcolor="#0f172a" width=0.25]; fin [shape=doublecircle label="" fillcolor="#0f172a" width=0.25];
 a1 [shape=box style="rounded,filled" fillcolor="#dbeafe" label="Administrador o Administrativo registra la salida\\n(cantidad, destino, motivo, quién recibe)"];
 d1 [shape=diamond fillcolor="#fef3c7" label="¿Hay unidades disponibles y el\\ndestino es distinto del origen?"];
 e1 [shape=box style="rounded,filled" fillcolor="#fee2e2" label="Rechaza con mensaje"];
 a2 [shape=box style="rounded,filled" fillcolor="#d1fae5" label="Sistema bloquea el ítem, descuenta lo disponible\\ny crea el movimiento SAL-000001"];
 a3 [shape=box style="rounded,filled" fillcolor="#dbeafe" label="Imprime el documento de salida\\ny lo hace firmar"];
 a4 [shape=box style="rounded,filled" fillcolor="#dbeafe" label="Adjunta el archivo firmado\\n(JPG, PNG o PDF, máx. 5 MB)"];
 a5 [shape=box style="rounded,filled" fillcolor="#e0f2fe" label="Los elementos se usan en el evento"];
 a6 [shape=box style="rounded,filled" fillcolor="#dbeafe" label="Registra el retorno\\n(total o parcial)"];
 d2 [shape=diamond fillcolor="#fef3c7" label="¿La cantidad es menor o igual\\nque lo pendiente de la salida?"];
 e2 [shape=box style="rounded,filled" fillcolor="#fee2e2" label="Rechaza con mensaje"];
 a7 [shape=box style="rounded,filled" fillcolor="#d1fae5" label="Sistema repone la ubicación inicial\\ny crea el movimiento ENT-000001"];
 a8 [shape=box style="rounded,filled" fillcolor="#dbeafe" label="Imprime, hace firmar y adjunta\\nel documento de entrada"];
 d3 [shape=diamond fillcolor="#fef3c7" label="¿Quedan unidades\\npendientes?"];
 ini -> a1 -> d1; d1 -> e1 [label="No"]; e1 -> fin; d1 -> a2 [label="Sí"]; a2 -> a3 -> a4 -> a5 -> a6 -> d2;
 d2 -> e2 [label="No"]; e2 -> a6; d2 -> a7 [label="Sí"]; a7 -> a8 -> d3; d3 -> a6 [label="Sí"]; d3 -> fin [label="No"]; }}'''
    dot('actividad_inventario', inventario, dpi=120)
    masivo = f'''digraph G {{ graph [rankdir=TB nodesep=0.5 ranksep=0.42 pad=0.3]; node [{est} style=filled]; edge [{est} fontsize=9];
 ini [shape=circle label="" fillcolor="#0f172a" width=0.25]; fin [shape=doublecircle label="" fillcolor="#0f172a" width=0.25];
 a1 [shape=box style="rounded,filled" fillcolor="#dbeafe" label="Administrador o Administrativo abre Cobro masivo\\n(copropiedad, concepto, valor, vencimiento)"];
 d1 [shape=diamond fillcolor="#fef3c7" label="¿Datos válidos\\ny confirmados?"];
 e1 [shape=box style="rounded,filled" fillcolor="#fee2e2" label="No crea ninguna cuenta"];
 a2 [shape=box style="rounded,filled" fillcolor="#d1fae5" label="Elige por unidad la residencia a facturar\\n(propietario, arrendatario o familiar)"];
 d2 [shape=diamond fillcolor="#fef3c7" label="¿La unidad ya tiene esa cuenta\\n(mismo concepto y vencimiento)?"];
 a3 [shape=box style="rounded,filled" fillcolor="#e0f2fe" label="Omite la unidad\\n(no cobra dos veces)"];
 a4 [shape=box style="rounded,filled" fillcolor="#d1fae5" label="Crea la cuenta Pendiente\\n(una sola transacción)"];
 a5 [shape=box style="rounded,filled" fillcolor="#e0f2fe" label="Informa cuentas creadas, omitidas\\ny unidades sin residente activo"];
 a6 [shape=box style="rounded,filled" fillcolor="#dbeafe" label="Cuota diferencial: cuenta individual\\no corrección por el Administrador"];
 ini -> a1 -> d1; d1 -> e1 [label="No"]; e1 -> fin; d1 -> a2 [label="Sí"]; a2 -> d2; d2 -> a3 [label="Sí"]; d2 -> a4 [label="No"];
 a3 -> a5; a4 -> a5; a5 -> a6 [style=dashed label="si aplica"]; a6 -> fin; a5 -> fin; }}'''
    dot('actividad_cobro_masivo', masivo, dpi=120)


# ------------------------------------------------------------------ secuencia (matplotlib)
def secuencia(nombre, titulo, participantes, mensajes, alto_paso=0.62):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    n = len(participantes)
    fig, ax = plt.subplots(figsize=(2.3 * n + 1, alto_paso * (len(mensajes) + 3) + 1))
    ax.set_xlim(-0.6, n - 0.4)
    top = 0
    bottom = -(len(mensajes) + 1) * alto_paso
    ax.set_ylim(bottom - 0.5, top + 1.0)
    ax.axis('off')
    ax.set_title(titulo, fontsize=12, fontweight='bold', color='#1e293b', pad=6)
    for i, p in enumerate(participantes):
        ax.add_patch(plt.Rectangle((i - 0.42, top + 0.05), 0.84, 0.6, fc='#dbeafe', ec='#1e3a8a', lw=1.2))
        ax.text(i, top + 0.35, p, ha='center', va='center', fontsize=8.5, fontweight='bold', color='#1e3a8a', wrap=True)
        ax.plot([i, i], [top, bottom], color='#94a3b8', lw=1, ls='--', zorder=0)
    y = top - alto_paso * 0.6
    for k, (a, b, texto, *extra) in enumerate(mensajes, 1):
        punteado = bool(extra and extra[0] == 'ret')
        if a == b:
            ax.plot([a, a + 0.18, a + 0.18], [y, y, y - 0.24], color='#047857', lw=1.2)
            ax.annotate('', xy=(a, y - 0.24), xytext=(a + 0.18, y - 0.24), arrowprops=dict(arrowstyle='->', color='#047857', lw=1.2))
            ax.text(a + 0.24, y - 0.12, f'{k}. {texto}', ha='left', va='center', fontsize=8, color='#0f172a', bbox=dict(fc='white', ec='none', pad=1.2))
        else:
            ax.annotate('', xy=(b, y), xytext=(a, y), arrowprops=dict(arrowstyle='->', color='#475569' if punteado else '#1e3a8a', lw=1.3, ls='--' if punteado else '-'))
            ax.text((a + b) / 2, y + 0.08, f'{k}. {texto}', ha='center', va='bottom', fontsize=8, color='#0f172a', bbox=dict(fc='white', ec='none', pad=1.2))
        y -= alto_paso
    ruta = SALIDA / f'{nombre}.png'
    fig.savefig(ruta, dpi=140, bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print('  ', ruta.name)


def secuencias():
    p = ['Residente', 'Interfaz web', 'Servicio financiero', 'Base de datos', 'Administrador', 'Avisos']
    secuencia('secuencia_pago', 'Secuencia: reportar un pago y verificarlo', p, [
        (0, 1, 'Completa el formulario y adjunta el comprobante'),
        (1, 2, 'POST reportar-pago'),
        (2, 2, 'Valida archivo (extensión, firma, 5 MB) y saldo'),
        (2, 3, 'INSERT ReportePago (Por verificar)'),
        (2, 1, 'Confirmación', 'ret'),
        (4, 1, 'Abre Pagos por verificar y revisa el comprobante'),
        (1, 2, 'Aprobar'),
        (2, 3, 'Bloquea el reporte, crea el Pago y recalcula saldo'),
        (2, 5, 'Crea aviso «pago aprobado»'),
        (5, 0, 'El residente lo ve en Mis avisos', 'ret'),
    ])
    p = ['Residente', 'Interfaz web', 'Servicio de visitas', 'Base de datos', 'Vigilante']
    secuencia('secuencia_qr', 'Secuencia: generar y validar un código QR', p, [
        (0, 1, 'Mis visitas: visitante, documento, vigencia'),
        (1, 2, 'Generar QR'),
        (2, 2, 'Comprueba ventana horaria, límites y duración'),
        (2, 3, 'INSERT AutorizacionVisita (token aleatorio)'),
        (2, 1, 'Imagen PNG del QR', 'ret'),
        (4, 1, 'La cámara se abre sola; escanea el QR o escribe el código'),
        (1, 2, 'Validar'),
        (2, 2, 'Normaliza el texto leído (espacios, URL, comillas)'),
        (2, 3, 'Bloquea la autorización y valida estado y vigencia'),
        (2, 3, 'INSERT Visitante (origen QR) y marca Usado'),
        (2, 3, 'INSERT IntentoValidacionQR (huella)'),
        (2, 1, 'Ingreso autorizado o rechazo con su motivo', 'ret'),
    ])
    p = ['Administrador /\nAdministrativo', 'Interfaz web', 'Servicio de inventario', 'Base de datos', 'Persona que recibe']
    secuencia('secuencia_inventario', 'Secuencia: salida y retorno de inventario con documentos firmados', p, [
        (0, 1, 'Elige Salida: cantidad, destino, motivo y quién recibe'),
        (1, 2, 'POST salida'),
        (2, 3, 'Bloquea el ítem (select_for_update)'),
        (2, 2, 'Valida disponible y destino distinto del origen'),
        (2, 3, 'UPDATE cantidad e INSERT Movimiento (Salida)'),
        (2, 1, 'Documento SAL-000001 para imprimir y firmar', 'ret'),
        (1, 4, 'Se entregan los elementos y se firma el documento'),
        (0, 1, 'Adjunta el archivo firmado'),
        (1, 3, 'Guarda el documento en almacenamiento privado'),
        (4, 0, 'Devuelve los elementos tras el evento', 'ret'),
        (0, 1, 'Registra el retorno'),
        (1, 2, 'POST retorno'),
        (2, 3, 'Valida lo pendiente, UPDATE cantidad e INSERT Movimiento (Retorno)'),
        (2, 1, 'Documento ENT-000001 para imprimir, firmar y adjuntar', 'ret'),
    ])
    p = ['Administrador', 'Interfaz web', 'Servicio financiero', 'Base de datos', 'Avisos', 'Residente']
    secuencia('secuencia_correccion_cuenta', 'Secuencia: corregir o anular una cuenta de cobro', p, [
        (0, 1, 'Elige Corregir o Anular y escribe la observación obligatoria'),
        (1, 2, 'POST corregir / anular'),
        (2, 3, 'Bloquea la cuenta y valida (activa, sin pagos, sin duplicado)'),
        (2, 3, 'UPDATE CuentaCobro (valores o activo = falso)'),
        (2, 3, 'INSERT CorreccionCuentaCobro (antes, después, quién, observación)'),
        (2, 4, 'Crea el aviso «cuenta corregida» o «cuenta anulada»'),
        (4, 5, 'El residente lo ve en Mis avisos', 'ret'),
        (2, 1, 'Confirmación', 'ret'),
    ])


if __name__ == '__main__':
    args = sys.argv[1:]
    solo = set(args[args.index('--solo') + 1].split(',')) if '--solo' in args else None
    pasos = [('componentes', componentes), ('casos_de_uso', casos_de_uso), ('actividades', actividades),
             ('secuencias', secuencias), ('mer', lambda: mer(desde_sql='--sql' in args))]
    print('Generando diagramas en', SALIDA)
    for nombre, funcion in pasos:
        if solo is None or nombre in solo:
            funcion()
