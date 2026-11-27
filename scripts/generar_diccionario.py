#!/usr/bin/env python3
"""Genera el diccionario de datos a partir de los modelos y de la base migrada.

Uso (con las variables de entorno de la base ya configuradas y las migraciones aplicadas):
    python scripts/generar_diccionario.py

Escribe docs/diccionario_datos.json (lo consume docs:generate) y docs/diccionario-datos.md.
"""
import json
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'horisoft.settings')

import django  # noqa: E402

django.setup()

from django.apps import apps  # noqa: E402
from django.db import connection  # noqa: E402

APPS_PROYECTO = [
    'residentes', 'usuarios', 'reservas', 'pqrs', 'financiera', 'comunicaciones',
    'documental', 'seguridad', 'inventario', 'proveedores', 'configuracion',
    'auditoria', 'notificaciones',
]
MODULO = {
    'residentes': 'Estructura', 'usuarios': 'Estructura', 'reservas': 'Reservas', 'pqrs': 'Atención',
    'comunicaciones': 'Atención', 'documental': 'Atención', 'financiera': 'Finanzas',
    'seguridad': 'Seguridad', 'inventario': 'Operación', 'proveedores': 'Operación',
    'configuracion': 'Operación', 'auditoria': 'Trazabilidad', 'notificaciones': 'Avisos',
}


def consultar(sql, params=None):
    with connection.cursor() as cursor:
        cursor.execute(sql, params or [])
        columnas = [c[0].lower() for c in cursor.description]
        return [dict(zip(columnas, fila)) for fila in cursor.fetchall()]


def main():
    base = connection.settings_dict['NAME']
    modelos = [m for m in apps.get_models() if m._meta.app_label in APPS_PROYECTO]
    modelos.sort(key=lambda m: (APPS_PROYECTO.index(m._meta.app_label), m._meta.db_table))
    columnas_db = consultar(
        'SELECT table_name AS tabla, column_name AS columna, column_type AS tipo, is_nullable AS nulo, '
        'column_key AS clave, column_default AS defecto, extra FROM information_schema.columns '
        'WHERE table_schema = %s', [base])
    por_tabla = {}
    for c in columnas_db:
        por_tabla.setdefault(c['tabla'], {})[c['columna']] = c
    fks = consultar(
        'SELECT table_name AS tabla, column_name AS columna, referenced_table_name AS ref_tabla, '
        'referenced_column_name AS ref_columna FROM information_schema.key_column_usage '
        'WHERE table_schema = %s AND referenced_table_name IS NOT NULL', [base])
    fk_map = {(f['tabla'], f['columna']): f for f in fks}
    indices = consultar(
        'SELECT table_name AS tabla, index_name AS indice, non_unique AS no_unico, column_name AS columna '
        'FROM information_schema.statistics WHERE table_schema = %s ORDER BY table_name, index_name, seq_in_index',
        [base])

    resultado = []
    for modelo in modelos:
        tabla = modelo._meta.db_table
        campos = []
        for campo in modelo._meta.concrete_fields:
            info = por_tabla.get(tabla, {}).get(campo.column, {})
            clave = []
            if campo.primary_key:
                clave.append('PK')
            fk = fk_map.get((tabla, campo.column))
            if fk:
                clave.append(f"FK → {fk['ref_tabla']}.{fk['ref_columna']}")
            if campo.unique and not campo.primary_key:
                clave.append('UNIQUE')
            reglas = []
            if info.get('nulo') == 'NO' and not campo.primary_key:
                reglas.append('NOT NULL')
            elif info.get('nulo') == 'YES':
                reglas.append('Admite NULL')
            if campo.choices:
                reglas.append('Valores: ' + ', '.join(str(v) for v, _ in campo.choices))
            if campo.has_default() and not callable(campo.default) and campo.default != '':
                reglas.append(f'Por defecto: {campo.default}')
            if info.get('extra') and 'auto_increment' in info['extra']:
                reglas.append('Autoincremental')
            descripcion = str(campo.help_text or campo.verbose_name or campo.name)
            campos.append({
                'columna': campo.column, 'tipo': info.get('tipo', campo.get_internal_type()),
                'clave': ', '.join(clave) or '—', 'descripcion': descripcion[:1].upper() + descripcion[1:],
                'reglas': '; '.join(reglas) or '—',
            })
        idx = {}
        for i in indices:
            if i['tabla'] == tabla and i['indice'] != 'PRIMARY':
                idx.setdefault(i['indice'], {'unico': not i['no_unico'], 'columnas': []})['columnas'].append(i['columna'])
        resultado.append({
            'modelo': modelo.__name__, 'tabla': tabla, 'app': modelo._meta.app_label,
            'modulo': MODULO[modelo._meta.app_label], 'descripcion': str(modelo._meta.verbose_name).capitalize(),
            'campos': campos,
            'indices': [{'nombre': n, 'unico': d['unico'], 'columnas': d['columnas']} for n, d in idx.items()],
        })
    (RAIZ / 'docs').mkdir(exist_ok=True)
    (RAIZ / 'docs' / 'diccionario_datos.json').write_text(json.dumps(resultado, ensure_ascii=False, indent=1), encoding='utf-8')

    lineas = ['# Diccionario de datos', '',
              f'Generado con `scripts/generar_diccionario.py` desde {len(resultado)} modelos del proyecto y la base ya migrada.',
              'Los tipos son los de MySQL/MariaDB. `auth_user` pertenece a Django y se omite.', '']
    for t in resultado:
        lineas += [f"## {t['tabla']} ({t['modelo']}, módulo {t['modulo']})", '',
                   '| Columna | Tipo | Clave | Descripción | Regla / restricción |', '|---|---|---|---|---|']
        for c in t['campos']:
            lineas.append(f"| `{c['columna']}` | {c['tipo']} | {c['clave']} | {c['descripcion']} | {c['reglas']} |")
        if t['indices']:
            lineas += ['', 'Índices: ' + '; '.join(f"`{i['nombre']}` ({', '.join(i['columnas'])}{', único' if i['unico'] else ''})" for i in t['indices'])]
        lineas.append('')
    (RAIZ / 'docs' / 'diccionario-datos.md').write_text('\r\n'.join(lineas), encoding='utf-8', newline='')
    print(f"Diccionario generado: {len(resultado)} tablas, {sum(len(t['campos']) for t in resultado)} columnas.")


if __name__ == '__main__':
    main()
