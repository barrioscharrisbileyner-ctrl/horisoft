#!/usr/bin/env python3
"""Genera los diagramas UML de casos de uso RQ01 a RQ12 de Horisoft.

Salida: docs/diagramas/cu_rq01.png ... cu_rq12.png y docs/casos_de_uso.json (plantillas y estado
frente al análisis GA2, que usa el generador de documentos). Las plantillas RQ07 a RQ12 y la tabla de
estado se leen de docs/requisitos-y-casos-de-uso.md y docs/trazabilidad.md para no duplicarlas.

Requisitos: Graphviz (`dot`) y Pillow.

    python scripts/generar_casos_uso.py
"""
import json
import re
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / 'docs' / 'diagramas'
SALIDA.mkdir(parents=True, exist_ok=True)
FUENTE = 'DejaVu Sans'

# estado: 'i' = implementado, 'p' = parcial
ESTILO = {'i': ('#dbeafe', '#1d4ed8'), 'p': ('#fef3c7', '#b45309')}

DIAGRAMAS = {
    'RQ01': {
        'titulo': 'Gestión de pagos y cartera',
        'actores': {'res': ('Residente', 'izq'), 'ads': ('Administrativo', 'der'), 'adm': ('Administrador', 'der')},
        'casos': {
            'a': ('Consultar estado de cuenta', 'i'), 'b': ('Reportar pago', 'i'), 'c': ('Adjuntar comprobante', 'i'),
            'd': ('Gestionar cuentas de cobro', 'i'), 'e': ('Marcar cuenta como pagada', 'i'), 'f': ('Registrar multas', 'i'),
            'g': ('Verificar pago reportado', 'i'), 'h': ('Avisar al residente', 'i'),
        },
        'asociaciones': [('res', 'a'), ('res', 'b'), ('ads', 'd'), ('ads', 'f'), ('ads', 'g')],
        'include': [('b', 'c'), ('g', 'h')],
        'extend': [('e', 'd', 'el administrativo cierra una cuenta')],
        'generalizaciones': [('adm', 'ads')],
    },
    'RQ02': {
        'titulo': 'Gestión de quejas y solicitudes',
        'actores': {'res': ('Residente', 'izq'), 'adm': ('Administrador', 'der'), 'ads': ('Administrativo', 'der')},
        'casos': {
            'a': ('Radicar PQR', 'i'), 'b': ('Consultar estado y respuesta', 'i'), 'c': ('Validar tipo, asunto y descripción', 'i'),
            'd': ('Responder PQR', 'i'), 'e': ('Cambiar estado de la PQR', 'i'), 'f': ('Consultar PQR del ámbito', 'i'),
        },
        'asociaciones': [('res', 'a'), ('res', 'b'), ('adm', 'd'), ('adm', 'e'), ('ads', 'f')],
        'include': [('a', 'c')],
        'extend': [('e', 'd', 'la PQR cambia de estado')],
        'generalizaciones': [],
    },
    'RQ03': {
        'titulo': 'Gestión de reservas de zonas comunes',
        'actores': {'res': ('Residente', 'izq'), 'ads': ('Administrativo', 'der')},
        'casos': {
            'a': ('Consultar disponibilidad', 'i'), 'b': ('Reservar zona común', 'i'), 'c': ('Evitar reservas duplicadas', 'i'),
            'd': ('Cancelar reserva', 'i'), 'e': ('Gestionar zonas comunes', 'i'), 'f': ('Verificar reserva pagada', 'i'),
            'g': ('Rechazar y liberar horario', 'i'), 'h': ('Avisar al residente', 'p'),
        },
        'asociaciones': [('res', 'a'), ('res', 'b'), ('res', 'd'), ('ads', 'e'), ('ads', 'f')],
        'include': [('b', 'a'), ('b', 'c'), ('f', 'h')],
        'extend': [('g', 'f', 'el comprobante no es válido')],
        'generalizaciones': [],
    },
    'RQ04': {
        'titulo': 'Gestión de comunicación y notificaciones',
        'actores': {'ads': ('Administrativo', 'izq'), 'res': ('Residente', 'der'), 'vig': ('Vigilante', 'der'), 'pro': ('Proveedor', 'der')},
        'casos': {
            'a': ('Publicar comunicado', 'i'), 'b': ('Elegir tipo y destinatarios', 'p'), 'c': ('Archivar comunicado', 'i'),
            'd': ('Consultar comunicados', 'i'), 'e': ('Mostrar aviso de emergencia', 'i'), 'f': ('Consultar avisos internos', 'i'),
        },
        'asociaciones': [('ads', 'a'), ('ads', 'c'), ('res', 'd'), ('vig', 'd'), ('pro', 'd'), ('res', 'f')],
        'include': [('a', 'b')],
        'extend': [('e', 'd', 'hay una emergencia vigente')],
        'generalizaciones': [],
    },
    'RQ05': {
        'titulo': 'Gestión de residentes e información',
        'actores': {'ads': ('Administrativo', 'izq'), 'adm': ('Administrador', 'izq'), 'vig': ('Vigilante', 'der')},
        'casos': {
            'a': ('Registrar y gestionar residentes', 'i'), 'b': ('Gestionar unidades', 'i'), 'c': ('Asociar residente a unidad', 'i'),
            'd': ('Consultar residentes', 'i'), 'e': ('Gestionar usuarios y roles', 'i'), 'f': ('Asignar rol al usuario', 'i'),
        },
        'asociaciones': [('ads', 'a'), ('ads', 'b'), ('ads', 'd'), ('vig', 'd'), ('adm', 'e')],
        'include': [('a', 'c'), ('e', 'f')],
        'extend': [],
        'generalizaciones': [('adm', 'ads')],
    },
    'RQ06': {
        'titulo': 'Gestión documental',
        'actores': {'ads': ('Administrativo', 'izq'), 'adm': ('Administrador', 'izq'), 'usr': ('Usuario autorizado', 'der')},
        'casos': {
            'a': ('Subir documento', 'i'), 'b': ('Validar archivo PDF', 'i'), 'c': ('Consultar documentos', 'p'),
            'd': ('Descargar documento', 'i'), 'e': ('Verificar sesión', 'i'),
        },
        'asociaciones': [('ads', 'a'), ('ads', 'c'), ('usr', 'c')],
        'include': [('a', 'b'), ('d', 'e')],
        'extend': [('d', 'c', 'el usuario elige un documento')],
        'generalizaciones': [('adm', 'ads')],
    },
    'RQ07': {
        'titulo': 'Reportar y verificar un pago',
        'actores': {'res': ('Residente', 'izq'), 'ads': ('Administrativo', 'der'), 'adm': ('Administrador', 'der')},
        'casos': {
            'a': ('Reportar pago', 'i'), 'b': ('Adjuntar comprobante', 'i'), 'c': ('Validar archivo y valor', 'i'),
            'd': ('Verificar pago', 'i'), 'e': ('Revisar comprobante', 'i'), 'f': ('Avisar al residente', 'i'),
            'g': ('Rechazar con motivo', 'i'), 'h': ('Marcar cuenta como pagada', 'i'),
        },
        'asociaciones': [('res', 'a'), ('ads', 'd')],
        'include': [('a', 'b'), ('a', 'c'), ('d', 'e'), ('d', 'f')],
        'extend': [('g', 'd', 'el comprobante no coincide'), ('h', 'd', 'ajuste administrativo')],
        'generalizaciones': [('adm', 'ads')],
    },
    'RQ08': {
        'titulo': 'Reservar una zona común con costo',
        'actores': {'res': ('Residente', 'izq'), 'ads': ('Administrativo', 'der'), 'adm': ('Administrador', 'der')},
        'casos': {
            'a': ('Reservar zona con costo', 'i'), 'b': ('Consultar disponibilidad', 'i'), 'c': ('Adjuntar comprobante', 'i'),
            'd': ('Cancelar reserva', 'i'), 'e': ('Verificar comprobante de reserva', 'i'), 'f': ('Rechazar y liberar horario', 'i'),
            'g': ('Avisar al residente', 'p'),
        },
        'asociaciones': [('res', 'a'), ('res', 'd'), ('ads', 'e')],
        'include': [('a', 'b'), ('a', 'c'), ('e', 'g')],
        'extend': [('f', 'e', 'el comprobante es rechazado')],
        'generalizaciones': [('adm', 'ads')],
    },
    'RQ09': {
        'titulo': 'Autorizar y validar una visita con código QR',
        'actores': {'res': ('Residente', 'izq'), 'vig': ('Vigilante', 'der'), 'ads': ('Administrativo', 'der'), 'adm': ('Administrador', 'der')},
        'casos': {
            'a': ('Generar QR de visita', 'i'), 'b': ('Validar política horaria', 'i'), 'c': ('Cancelar código QR', 'i'),
            'd': ('Validar QR', 'i'), 'e': ('Registrar intento de validación', 'i'), 'f': ('Registrar ingreso del visitante', 'i'),
            'g': ('Rechazar código inválido', 'i'), 'h': ('Configurar política de visitas', 'i'), 'k': ('Consultar intentos', 'i'),
        },
        'asociaciones': [('res', 'a'), ('res', 'c'), ('vig', 'd'), ('ads', 'd'), ('adm', 'h'), ('adm', 'k')],
        'include': [('a', 'b'), ('d', 'e')],
        'extend': [('f', 'd', 'el código es válido'), ('g', 'd', 'el código no es válido')],
        'generalizaciones': [('adm', 'ads')],
    },
    'RQ10': {
        'titulo': 'Cobro masivo de administración',
        'actores': {'res': ('Residente', 'izq'), 'ads': ('Administrativo', 'der'), 'adm': ('Administrador', 'der')},
        'casos': {
            'a': ('Generar cobro masivo', 'i'), 'b': ('Elegir residencia a facturar', 'i'), 'c': ('Omitir cuentas duplicadas', 'i'),
            'd': ('Informar creadas, omitidas y sin residente', 'i'), 'e': ('Crear cuenta individual', 'i'),
            'f': ('Consultar mis cuentas', 'i'),
        },
        'asociaciones': [('res', 'f'), ('ads', 'a'), ('ads', 'e')],
        'include': [('a', 'b'), ('a', 'c'), ('a', 'd')],
        'extend': [('e', 'a', 'cuota diferencial a una unidad')],
        'generalizaciones': [('adm', 'ads')],
    },
    'RQ11': {
        'titulo': 'Salida y retorno de inventario con documentos firmados',
        'actores': {'ads': ('Administrativo', 'izq'), 'adm': ('Administrador', 'izq')},
        'casos': {
            'a': ('Registrar salida', 'i'), 'b': ('Registrar retorno', 'i'), 'c': ('Generar documento para firma', 'i'),
            'd': ('Adjuntar documento firmado', 'i'), 'e': ('Consultar historial de movimientos', 'i'),
            'f': ('Registrar ingreso', 'i'), 'g': ('Corregir ítem y ajustar cantidad', 'i'),
        },
        'asociaciones': [('ads', 'a'), ('ads', 'b'), ('ads', 'e'), ('adm', 'f'), ('adm', 'g')],
        'include': [('a', 'c'), ('b', 'c')],
        'extend': [('d', 'c', 'el documento ya fue firmado')],
        'generalizaciones': [('adm', 'ads')],
    },
    'RQ12': {
        'titulo': 'Corrección de cuentas de cobro',
        'actores': {'res': ('Residente', 'izq'), 'ads': ('Administrativo', 'der'), 'adm': ('Administrador', 'der')},
        'casos': {
            'a': ('Corregir cuenta de cobro', 'i'), 'b': ('Anular cuenta de cobro', 'i'),
            'c': ('Registrar observación obligatoria', 'i'), 'd': ('Avisar al residente', 'i'),
            'e': ('Consultar historial de correcciones', 'i'), 'f': ('Consultar mis avisos', 'i'),
        },
        'asociaciones': [('res', 'f'), ('ads', 'e'), ('adm', 'a'), ('adm', 'b')],
        'include': [('a', 'c'), ('b', 'c'), ('a', 'd'), ('b', 'd')],
        'extend': [],
        'generalizaciones': [('adm', 'ads')],
    },
}

# Plantillas de RQ01 a RQ06 (RQ07 a RQ12 se leen de requisitos-y-casos-de-uso.md)
PLANTILLAS = {
    'RQ01': {
        'Actor principal': 'Administrativo',
        'Actores secundarios': 'Residente, Administrador',
        'Precondiciones': 'Hay sesión iniciada con un rol de gestión y la copropiedad tiene residencias activas.',
        'Flujo principal': '1. El administrativo abre Cuentas de cobro y elige Nueva cuenta. 2. Elige la residencia e indica concepto, valor y fecha de vencimiento. 3. El sistema guarda la cuenta como Pendiente. 4. El residente consulta su estado de cuenta en Mis cuentas y pagos (valor, pagado, saldo y vencimiento). 5. Cuando se aprueba un pago reportado, el sistema actualiza el valor pagado y el estado de la cuenta.',
        'Flujos alternativos': 'A1: El administrativo registra una multa a la residencia. A2: El administrativo usa Marcar como pagada: elige el método (incluido Ajuste administrativo) y escribe una nota obligatoria. A3: El residente reporta un pago (ver RQ07). A4: El administrador o el administrativo generan el cobro masivo de la cuota de administración (ver RQ10). A5: El administrador corrige o anula una cuenta duplicada con observación obligatoria y aviso al residente (ver RQ12).',
        'Excepciones': 'E1: Un residente solo ve las cuentas de sus propias residencias. E2: Marcar como pagada sin nota es rechazado por el sistema. E3: Crear una cuenta con el mismo concepto y vencimiento que otra activa de la unidad es rechazado.',
        'Postcondiciones': 'El saldo y el estado de la cuenta reflejan los movimientos; las escrituras quedan en auditoría.',
        'Requisitos': 'RF-06, RF-17, RF-21',
    },
    'RQ02': {
        'Actor principal': 'Residente',
        'Actores secundarios': 'Administrador, Administrativo (consulta dentro de su ámbito)',
        'Precondiciones': 'El residente tiene sesión iniciada y una residencia activa.',
        'Flujo principal': '1. El residente entra a PQR y elige Nueva PQR. 2. Elige su residencia y el tipo, y escribe el asunto y la descripción. 3. El sistema valida los datos y registra la PQR en estado Abierta. 4. El administrador revisa la PQR y escribe la respuesta. 5. El administrador cambia el estado a En proceso o Cerrada. 6. El residente consulta el estado y la respuesta.',
        'Flujos alternativos': 'A1: El administrador o el administrativo consultan las PQR de su ámbito; solo el administrador las responde y cierra. El vigilante no tiene acceso a las PQR.',
        'Excepciones': 'E1: Falta el tipo, el asunto o la descripción: el sistema rechaza el registro. E2: El residente solo puede radicar PQR sobre residencias que le pertenecen.',
        'Postcondiciones': 'La PQR queda con su estado y su respuesta; la escritura queda en auditoría.',
        'Requisitos': 'RF-05',
    },
    'RQ03': {
        'Actor principal': 'Residente',
        'Actores secundarios': 'Administrativo, Administrador',
        'Precondiciones': 'La zona está Disponible; el residente tiene sesión iniciada y una residencia activa.',
        'Flujo principal': '1. El residente consulta la disponibilidad (Libre u Ocupado, actualizada cada 12 segundos). 2. Elige Nueva reserva y selecciona zona, residencia, fecha y horario. 3. El sistema bloquea el horario en una transacción y comprueba que no se cruce con otra reserva. 4. El sistema crea la reserva. 5. Para zonas con costo se continúa con el caso RQ08.',
        'Flujos alternativos': 'A1: El residente cancela su reserva y el horario se libera. A2: El administrativo gestiona las zonas (costo y estado Disponible o En mantenimiento).',
        'Excepciones': 'E1: Horario ocupado (de dos solicitudes simultáneas solo se crea una). E2: Zona en mantenimiento o inactiva.',
        'Postcondiciones': 'El horario figura ocupado para todos los residentes y la acción queda en auditoría.',
        'Requisitos': 'RF-03, RF-04, RF-18, RF-21',
    },
    'RQ04': {
        'Actor principal': 'Administrativo',
        'Actores secundarios': 'Residente, Vigilante, Proveedor, Administrador',
        'Precondiciones': 'Hay sesión iniciada con rol Administrador o Administrativo.',
        'Flujo principal': '1. El administrativo abre Comunicados y elige Nuevo comunicado. 2. Escribe título y contenido y elige el tipo (junta o reunión, limpieza, fumigación, emergencia u otro), la fecha del evento, la vigencia y a quién va dirigido. 3. Al guardar, el comunicado queda Publicado. 4. Los destinatarios lo ven en Comunicados; si es de emergencia, aparece en rojo en la parte superior de todas las pantallas. 5. Cuando deja de ser necesario, el administrativo lo archiva.',
        'Flujos alternativos': 'A1: El administrativo edita un comunicado publicado. A2: Las emergencias vigentes y los pagos o reservas verificados generan avisos internos que el residente lee en Mis avisos.',
        'Excepciones': 'E1: Un comunicado archivado o vencido no se muestra como vigente. E2: Se dirige a Todos, Administradores, Residentes o Vigilantes; no por torre ni a un residente individual.',
        'Postcondiciones': 'El comunicado queda visible para sus destinatarios mientras esté vigente.',
        'Requisitos': 'RF-07, RF-21',
    },
    'RQ05': {
        'Actor principal': 'Administrativo',
        'Actores secundarios': 'Administrador, Vigilante (consulta)',
        'Precondiciones': 'Hay sesión iniciada con rol Administrador o Administrativo.',
        'Flujo principal': '1. El administrativo registra a la persona (documento, nombre, teléfono y correo). 2. Registra o elige la unidad residencial. 3. Crea la residencia que asocia a la persona con la unidad, con su rol (propietario o inquilino) y la fecha de inicio. 4. El administrador crea el usuario y le asigna un rol.',
        'Flujos alternativos': 'A1: El administrativo desactiva una residencia que terminó. A2: El vigilante consulta los residentes sin modificarlos.',
        'Excepciones': 'E1: Un rol sin permiso que intente abrir la opción recibe Acceso denegado.',
        'Postcondiciones': 'La relación persona-unidad queda registrada y el usuario puede ingresar con su rol.',
        'Requisitos': 'RF-01, RF-02',
    },
    'RQ06': {
        'Actor principal': 'Administrativo',
        'Actores secundarios': 'Administrador, usuarios autorizados',
        'Precondiciones': 'Hay sesión iniciada con rol Administrador o Administrativo para subir documentos.',
        'Flujo principal': '1. El administrativo abre Documentos y elige subir un documento. 2. Indica título, tipo y descripción y adjunta un PDF. 3. El sistema valida el archivo y lo guarda en almacenamiento privado. 4. Los usuarios autorizados consultan el listado paginado. 5. Descargan el archivo desde una vista autenticada.',
        'Flujos alternativos': 'A1: El usuario autorizado solo consulta y descarga.',
        'Excepciones': 'E1: Un archivo que no es PDF válido es rechazado. E2: Sin sesión no se puede descargar.',
        'Postcondiciones': 'El documento queda registrado y disponible para los usuarios autorizados.',
        'Requisitos': 'RF-08',
    },
}


def crear_actor(ruta):
    """Muñeco de palitos en PNG (alta resolución) para los actores UML."""
    k = 4
    w, h = 60 * k, 100 * k
    im = Image.new('RGBA', (w, h), (255, 255, 255, 0))
    d = ImageDraw.Draw(im)
    c = (30, 41, 59, 255)
    d.ellipse([20 * k, 4 * k, 40 * k, 24 * k], outline=c, width=2 * k)
    d.line([30 * k, 24 * k, 30 * k, 62 * k], fill=c, width=2 * k)
    d.line([8 * k, 40 * k, 52 * k, 40 * k], fill=c, width=2 * k)
    d.line([30 * k, 62 * k, 10 * k, 94 * k], fill=c, width=2 * k)
    d.line([30 * k, 62 * k, 50 * k, 94 * k], fill=c, width=2 * k)
    im.resize((60 * 2, 100 * 2), Image.LANCZOS).save(ruta)


def dibujar(rq, d, ruta_actor):
    lineas = []
    for a, (nombre, lado) in d['actores'].items():
        lineas.append(f'{a} [shape=none margin=0 label=<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0"><TR><TD><IMG SRC="{ruta_actor}"/></TD></TR>'
                      f'<TR><TD><FONT POINT-SIZE="11"><B>{nombre}</B></FONT></TD></TR></TABLE>>];')
    lineas.append(f'subgraph cluster_sistema {{ label="Horisoft · {rq}. {d["titulo"]}"; style=rounded; color="#334155"; fontname="{FUENTE}"; fontsize=13; labeljust=l;')
    for c, (texto, est) in d['casos'].items():
        fondo, borde = ESTILO[est]
        lineas.append(f'{c} [label="{texto}" shape=ellipse style=filled fillcolor="{fondo}" color="{borde}" fontname="{FUENTE}" fontsize=11 margin="0.12,0.06"];')
    lineas.append('}')
    izq = [a for a, (_, l) in d['actores'].items() if l == 'izq']
    der = [a for a, (_, l) in d['actores'].items() if l == 'der']
    if izq:
        lineas.append('{ rank=source; ' + '; '.join(izq) + '; }')
    if der:
        lineas.append('{ rank=sink; ' + '; '.join(der) + '; }')
    for a, c in d['asociaciones']:
        lado = d['actores'][a][1]
        lineas.append(f'{a} -> {c} [arrowhead=none color="#334155"];' if lado == 'izq' else f'{c} -> {a} [arrowhead=none color="#334155"];')
    for base, inc in d['include']:
        lineas.append(f'{base} -> {inc} [style=dashed arrowhead=vee label="«include»" fontname="{FUENTE}" fontsize=9 color="#475569"];')
    for ext, base, cond in d['extend']:
        lineas.append(f'{ext} -> {base} [style=dashed arrowhead=vee label="«extend»\\n{{{cond}}}" fontname="{FUENTE}" fontsize=9 color="#475569"];')
    for hijo, padre in d['generalizaciones']:
        lineas.append(f'{hijo} -> {padre} [arrowhead=empty color="#334155" label="  hereda" fontname="{FUENTE}" fontsize=9];')
    codigo = ('digraph G { graph [rankdir=LR nodesep=0.45 ranksep=1.0 pad=0.3 splines=true fontname="%s"]; ' % FUENTE
              + '\n'.join(lineas) + '}')
    ruta = SALIDA / f'cu_{rq.lower()}.png'
    subprocess.run(['dot', '-Tpng', '-Gdpi=130', '-o', str(ruta)], input=codigo.encode('utf-8'), check=True)
    print('  ', ruta.name)


def leer_plantillas_md():
    texto = (RAIZ / 'docs' / 'requisitos-y-casos-de-uso.md').read_text(encoding='utf-8').replace('\r\n', '\n')
    res = {}
    for m in re.finditer(r'### (RQ0[789]|RQ1[0-2])\. [^\n]*\n\n\| Campo \| Descripción \|\n\|---\|---\|\n((?:\|[^\n]*\n)+)', texto):
        filas = {}
        for linea in m.group(2).strip().split('\n'):
            celdas = [c.strip() for c in linea.strip().strip('|').split('|', 1)]
            if len(celdas) == 2:
                filas[celdas[0]] = celdas[1]
        res[m.group(1)] = filas
    return res


def leer_estado_md():
    texto = (RAIZ / 'docs' / 'trazabilidad.md').read_text(encoding='utf-8').replace('\r\n', '\n')
    res = {}
    for m in re.finditer(r'## (RQ0[1-6])\. ([^\n]*)\n\n\|[^\n]*\n\|---[^\n]*\n((?:\|[^\n]*\n?)+)', texto):
        filas = []
        for linea in m.group(3).strip().split('\n'):
            c = [x.strip() for x in linea.strip().strip('|').split('|')]
            if len(c) >= 4:
                filas.append({'requerimiento': c[0], 'rf': c[1], 'estado': c[2], 'observaciones': c[3]})
        res[m.group(1)] = filas
    return res


def main():
    tmp = Path(tempfile.mkdtemp()) / 'actor.png'
    crear_actor(tmp)
    md = leer_plantillas_md()
    estados = leer_estado_md()
    salida = []
    for rq, d in DIAGRAMAS.items():
        dibujar(rq, d, tmp)
        plantilla = PLANTILLAS.get(rq) or md[rq]
        salida.append({'rq': rq, 'titulo': d['titulo'], 'imagen': f'cu_{rq.lower()}.png', 'plantilla': plantilla,
                       'estado': estados.get(rq, [])})
    (RAIZ / 'docs' / 'casos_de_uso.json').write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'{len(salida)} casos de uso')


if __name__ == '__main__':
    main()
