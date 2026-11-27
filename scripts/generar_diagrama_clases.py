#!/usr/bin/env python3
"""Genera el diagrama de clases UML de Horisoft leyendo los modelos reales de Django.

No necesita base de datos: solo inspecciona las clases. Requisitos: Django instalado y
Graphviz (comando `dot`). Salida en docs/diagramas/clases_*.png y docs/diagrama_clases.json
(el JSON lo usa el generador de documentos).

    python scripts/generar_diagrama_clases.py               # lee los modelos de Django
    python scripts/generar_diagrama_clases.py --desde-json  # redibuja desde docs/diagrama_clases.json
                                                            # (sin Django; no reescribe el JSON)
"""
import inspect
import json
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'horisoft.settings')

apps = None


def _iniciar_django():
    global apps
    import django

    django.setup()
    from django.apps import apps as _apps

    apps = _apps


SALIDA = RAIZ / 'docs' / 'diagramas'
SALIDA.mkdir(parents=True, exist_ok=True)
FUENTE = 'DejaVu Sans'

# Módulos funcionales: app de Django -> (grupo, color)
GRUPOS = {
    'Estructura': ('#1e3a8a', ['residentes', 'usuarios']),
    'Reservas': ('#047857', ['reservas']),
    'Atención': ('#b45309', ['pqrs', 'comunicaciones', 'documental']),
    'Finanzas': ('#6d28d9', ['financiera']),
    'Seguridad': ('#be123c', ['seguridad']),
    'Operación': ('#0f766e', ['inventario', 'proveedores', 'configuracion']),
    'Trazabilidad y avisos': ('#475569', ['auditoria', 'notificaciones']),
}
APP_GRUPO = {app: g for g, (_, apps_) in GRUPOS.items() for app in apps_}
IGNORAR_APPS = {'admin', 'auth', 'contenttypes', 'sessions', 'messages', 'staticfiles', 'token_blacklist'}

TIPOS = {
    'CharField': 'String', 'SlugField': 'String', 'EmailField': 'String', 'URLField': 'String', 'TextField': 'Text',
    'IntegerField': 'Integer', 'PositiveIntegerField': 'Integer', 'PositiveSmallIntegerField': 'Integer',
    'SmallIntegerField': 'Integer', 'BigIntegerField': 'Integer', 'DecimalField': 'Decimal', 'FloatField': 'Float',
    'BooleanField': 'Boolean', 'DateField': 'Date', 'DateTimeField': 'DateTime', 'TimeField': 'Time',
    'FileField': 'Archivo', 'ImageField': 'Imagen', 'JSONField': 'JSON', 'UUIDField': 'UUID', 'AutoField': 'PK',
    'BigAutoField': 'PK',
}


def esc(t):
    return str(t).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def modelos_proyecto():
    return [m for m in apps.get_models() if m._meta.app_label not in IGNORAR_APPS]


def describir(modelo):
    """Atributos, métodos y asociaciones de una clase de modelo."""
    atributos, asociaciones = [], []
    for f in modelo._meta.concrete_fields:
        if f.primary_key:
            atributos.append({'nombre': f.name, 'tipo': 'PK', 'nota': ''})
            continue
        if f.is_relation:
            destino = f.related_model
            asociaciones.append({
                'campo': f.name, 'destino': destino.__name__, 'destino_app': destino._meta.app_label,
                'uno_a_uno': bool(f.one_to_one), 'opcional': bool(f.null),
            })
            continue
        tipo = TIPOS.get(f.get_internal_type(), f.get_internal_type().replace('Field', ''))
        if f.get_internal_type() in ('CharField',) and f.choices:
            tipo = 'Choice'
        elif f.get_internal_type() == 'CharField' and f.max_length:
            tipo = f'String({f.max_length})'
        nota = ''
        if f.unique:
            nota += ' {unique}'
        automatico = getattr(f, 'auto_now', False) or getattr(f, 'auto_now_add', False)
        if not automatico and (f.null or (f.blank and f.get_internal_type() != 'BooleanField')):
            nota += ' ?'
        atributos.append({'nombre': f.name, 'tipo': tipo, 'nota': nota})
    metodos = []
    for nombre, valor in modelo.__dict__.items():
        if nombre.startswith('_') or nombre in ('Meta', 'objects', 'DoesNotExist', 'MultipleObjectsReturned'):
            continue
        if isinstance(valor, property):
            metodos.append({'firma': f'{nombre} «propiedad»', 'derivado': True})
        elif isinstance(valor, (classmethod, staticmethod)):
            func = valor.__func__
            params = [p for p in inspect.signature(func).parameters if p not in ('cls',)]
            metodos.append({'firma': f'{nombre}({", ".join(params)}) «estático»', 'derivado': False})
        elif inspect.isfunction(valor):
            params = [p for p in inspect.signature(valor).parameters if p not in ('self', 'args', 'kwargs')]
            metodos.append({'firma': f'{nombre}({", ".join(params)})', 'derivado': False})
    return {
        'clase': modelo.__name__, 'app': modelo._meta.app_label, 'tabla': modelo._meta.db_table,
        'doc': (inspect.getdoc(modelo) or '').split('\n')[0] if modelo.__doc__ and not modelo.__doc__.startswith(modelo.__name__ + '(') else '',
        'atributos': atributos, 'metodos': metodos, 'asociaciones': asociaciones,
    }


def color_de(app):
    g = APP_GRUPO.get(app)
    return GRUPOS[g][0] if g else '#64748b'


def nodo_completo(c):
    filas = [f'<TR><TD BGCOLOR="{color_de(c["app"])}" ALIGN="CENTER"><FONT COLOR="white"><B>{esc(c["clase"])}</B></FONT></TD></TR>']
    for a in c['atributos']:
        etiqueta = f'+ {esc(a["nombre"])} : {esc(a["tipo"])}{esc(a["nota"])}'
        if a['tipo'] == 'PK':
            etiqueta = f'<B>{etiqueta}</B>'
        filas.append(f'<TR><TD ALIGN="LEFT"><FONT POINT-SIZE="9">{etiqueta}</FONT></TD></TR>')
    filas.append('<HR/>')
    if c['metodos']:
        for m in c['metodos'][:7]:
            filas.append(f'<TR><TD ALIGN="LEFT"><FONT POINT-SIZE="9">+ {esc(m["firma"])}</FONT></TD></TR>')
    else:
        filas.append('<TR><TD ALIGN="LEFT"><FONT POINT-SIZE="9" COLOR="#94a3b8"> </FONT></TD></TR>')
    return (f'{c["clase"]} [label=<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="3" COLOR="#334155" '
            f'BGCOLOR="white">{"".join(filas)}</TABLE>>];')


def nodo_compacto(clase, app):
    rotulo = f'{esc(clase)}<BR/><FONT POINT-SIZE="8">(django.contrib.auth)</FONT>' if app == 'auth' else esc(clase)
    return (f'{clase} [label=<<B>{rotulo}</B>> shape=box style="rounded,filled" fillcolor="#f1f5f9" '
            f'color="{color_de(app)}" fontname="{FUENTE}" fontsize=10 penwidth=1.5];')


def arista(origen, a):
    destino_mult = '0..1' if a['opcional'] else '1'
    origen_mult = '0..1' if a['uno_a_uno'] else '0..*'
    return (f'{origen} -> {a["destino"]} [label="{a["campo"]}" taillabel="{origen_mult}" headlabel="{destino_mult}" '
            f'arrowhead=vee fontname="{FUENTE}" fontsize=8 labelfontsize=9 color="#475569" labeldistance=1.6];')


def dot(nombre, codigo, dpi=140):
    ruta = SALIDA / f'{nombre}.png'
    subprocess.run(['dot', '-Tpng', f'-Gdpi={dpi}', '-o', str(ruta)], input=codigo.encode('utf-8'), check=True)
    print('  ', ruta.name)


CABECERA = (f'graph [rankdir=LR fontname="{FUENTE}" fontsize=12 nodesep=0.5 ranksep=1.3 pad=0.3 splines=true]; '
            f'node [shape=plaintext fontname="{FUENTE}"]; edge [fontname="{FUENTE}"];')


# Casi todas las clases se asocian a PropiedadHorizontal y a User; para que el diagrama general
# sea legible esas asociaciones solo se dibujan en los diagramas de su módulo.
OMITIR_GENERAL = {'PropiedadHorizontal', 'User'}


def main():
    desde_json = '--desde-json' in sys.argv
    if desde_json:
        guardado = json.loads((RAIZ / 'docs' / 'diagrama_clases.json').read_text(encoding='utf-8'))
        clases = {c['clase']: c for c in guardado['clases']}
    else:
        _iniciar_django()
        clases = {c['clase']: c for c in (describir(m) for m in modelos_proyecto())}
    externas = {}
    for c in clases.values():
        for a in c['asociaciones']:
            if a['destino'] not in clases:
                externas[a['destino']] = a['destino_app']

    # Diagrama general: solo nombres, agrupados por módulo
    lineas = []
    for g, (color, apps_) in GRUPOS.items():
        miembros = [c for c in clases.values() if c['app'] in apps_]
        lineas.append(f'subgraph "cluster_{g}" {{ label="{g}"; style="rounded"; color="{color}"; fontcolor="{color}"; fontsize=12;')
        lineas += [nodo_compacto(c['clase'], c['app']) for c in miembros]
        lineas.append('}')
    for c in clases.values():
        lineas += [arista(c['clase'], a) for a in c['asociaciones'] if a['destino'] not in OMITIR_GENERAL]
    cab = (f'graph [rankdir=LR fontname="{FUENTE}" fontsize=12 nodesep=0.25 ranksep=0.7 pad=0.3 splines=true newrank=true]; '
           f'node [shape=plaintext fontname="{FUENTE}"]; edge [fontname="{FUENTE}"];')
    dot('clases_general', 'digraph G { ' + cab + '\n' + '\n'.join(lineas) + '}', dpi=130)

    # Diagramas detallados por módulo (con las clases vecinas en formato compacto)
    modulos = []
    for g, (color, apps_) in GRUPOS.items():
        propias = [c for c in clases.values() if c['app'] in apps_]
        nombres = {c['clase'] for c in propias}
        vecinas = {}
        lineas = []
        for c in propias:
            lineas.append(nodo_completo(c))
        def omitida(c, a):
            return a['destino'] == 'PropiedadHorizontal' and c['app'] != 'residentes'

        for c in clases.values():
            for a in c['asociaciones']:
                if omitida(c, a):
                    continue
                if c['clase'] in nombres and a['destino'] not in nombres:
                    vecinas[a['destino']] = a['destino_app']
                elif c['clase'] not in nombres and a['destino'] in nombres:
                    vecinas[c['clase']] = c['app']
        lineas += [nodo_compacto(n, app) for n, app in vecinas.items()]
        for c in clases.values():
            for a in c['asociaciones']:
                if (c['clase'] in nombres or a['destino'] in nombres) and not omitida(c, a):
                    lineas.append(arista(c['clase'], a))
        slug = g.lower().replace(' ', '_').replace('ó', 'o').replace('í', 'i').replace('y_', '')
        slug = {'estructura': 'estructura', 'reservas': 'reservas', 'atencion': 'atencion', 'finanzas': 'finanzas',
                'seguridad': 'seguridad', 'operacion': 'operacion', 'trazabilidad_avisos': 'trazabilidad'}.get(slug, slug)
        dot(f'clases_{slug}', 'digraph G { ' + CABECERA + '\n' + '\n'.join(lineas) + '}')
        modulos.append({'grupo': g, 'archivo': f'clases_{slug}.png', 'clases': sorted(nombres)})

    if not desde_json:
        (RAIZ / 'docs' / 'diagrama_clases.json').write_text(
            json.dumps({'clases': list(clases.values()), 'externas': externas, 'modulos': modulos}, ensure_ascii=False, indent=1),
            encoding='utf-8')
    print(f'{len(clases)} clases y {sum(len(c["asociaciones"]) for c in clases.values())} asociaciones')


if __name__ == '__main__':
    main()
