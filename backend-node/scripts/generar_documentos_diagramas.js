/**
 * Genera dos documentos Word a partir de los diagramas creados desde el código:
 *   docs/Casos_de_Uso_Horisoft.docx    (UML RQ01 a RQ12 + plantillas + estado frente al análisis GA2)
 *   docs/Diagrama_de_Clases_Horisoft.docx (30 clases reales + equivalencias con el diagrama de la guía GA4)
 *
 * Antes hay que ejecutar scripts/generar_casos_uso.py y scripts/generar_diagrama_clases.py.
 * Uso:  node backend-node/scripts/generar_documentos_diagramas.js
 */
const fs = require("fs");
const path = require("path");
const {
    Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, ShadingType, AlignmentType,
    HeadingLevel, PageOrientation, Footer, PageNumber, TableLayoutType, LevelFormat,
} = require("docx");

const raiz = path.resolve(__dirname, "..", "..");
const docs = path.join(raiz, "docs");
const carpetaDiagramas = path.join(docs, "diagramas");
const FECHA = "24 de noviembre de 2026";
const ANCHO = 14838; // A4 horizontal con márgenes de 1000 twips

const fuenteEquipo = fs.readFileSync(path.join(__dirname, "generar_manuales.js"), "utf8");
const EQUIPO = new Function(`return ${fuenteEquipo.match(/const EQUIPO = (\[[\s\S]*?\]);/)[1]}`)();

// ---------------------------------------------------------------- utilidades
function dimensionesPng(buf) { return { w: buf.readUInt32BE(16), h: buf.readUInt32BE(20) }; }
const t = (texto, o = {}) => new TextRun({ text: texto, font: "Arial", ...o });
const p = (texto, o = {}) => new Paragraph({ children: [t(texto, o.run)], spacing: { after: o.after ?? 120 }, alignment: o.alineacion, keepNext: o.keepNext });
const viñeta = (texto) => new Paragraph({ children: [t(texto)], numbering: { reference: "vinetas", level: 0 }, spacing: { after: 60 } });
const h1 = (texto, salto = false) => new Paragraph({ text: texto, heading: HeadingLevel.HEADING_1, pageBreakBefore: salto, keepNext: true });
const h2 = (texto, salto = false) => new Paragraph({ text: texto, heading: HeadingLevel.HEADING_2, keepNext: true, pageBreakBefore: salto });

function celda(texto, ancho, { encabezado = false, fondo, negrita = false, tam = 19 } = {}) {
    return new TableCell({
        width: { size: ancho, type: WidthType.DXA },
        shading: encabezado ? { type: ShadingType.CLEAR, fill: "1E293B", color: "auto" } : fondo ? { type: ShadingType.CLEAR, fill: fondo, color: "auto" } : undefined,
        margins: { top: 50, bottom: 50, left: 100, right: 100 },
        children: String(texto).split("\n").map(l => new Paragraph({
            children: [t(l, { size: tam, bold: encabezado || negrita, color: encabezado ? "FFFFFF" : undefined })], spacing: { after: 20 },
        })),
    });
}
function tabla(encabezados, filas, porcentajes, { tam = 19, primeraNegrita = false, fondoFila } = {}) {
    const anchos = porcentajes.map(x => Math.round(ANCHO * x / 100));
    const filaEnc = encabezados ? [new TableRow({ tableHeader: true, cantSplit: true, children: encabezados.map((e, i) => celda(e, anchos[i], { encabezado: true, tam })) })] : [];
    return new Table({
        width: { size: ANCHO, type: WidthType.DXA }, columnWidths: anchos, layout: TableLayoutType.FIXED,
        rows: [...filaEnc, ...filas.map((f, n) => new TableRow({
            cantSplit: true,
            children: f.map((v, i) => celda(v, anchos[i], { tam, negrita: primeraNegrita && i === 0, fondo: fondoFila ? fondoFila(f, i, n) : (primeraNegrita && i === 0 ? "E2E8F0" : n % 2 ? "F8FAFC" : undefined) })),
        }))],
    });
}
function imagen(nombre, { maxW = 960, maxH = 560 } = {}) {
    const data = fs.readFileSync(path.join(carpetaDiagramas, nombre));
    const { w, h } = dimensionesPng(data);
    const e = Math.min(maxW / w, maxH / h, 1);
    return new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 60, after: 60 },
        children: [new ImageRun({ type: "png", data, transformation: { width: Math.round(w * e), height: Math.round(h * e) } })] });
}
const pie = (texto) => new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [
    t(`${texto} · Página `, { size: 16, color: "64748B" }), new TextRun({ children: [PageNumber.CURRENT], size: 16, font: "Arial", color: "64748B" }),
    t(" de ", { size: 16, color: "64748B" }), new TextRun({ children: [PageNumber.TOTAL_PAGES], size: 16, font: "Arial", color: "64748B" })] })] });

function documento(titulo, textoPie, hijos) {
    return new Document({
        title: titulo, creator: "Equipo Horisoft",
        styles: {
            default: { document: { run: { font: "Arial", size: 21 } } },
            paragraphStyles: [
                { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Arial", size: 32, bold: true, color: "1E293B" }, paragraph: { spacing: { before: 240, after: 140 }, keepNext: true, outlineLevel: 0 } },
                { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Arial", size: 26, bold: true, color: "2563EB" }, paragraph: { spacing: { before: 200, after: 100 }, keepNext: true, outlineLevel: 1 } },
            ],
        },
        numbering: { config: [{ reference: "vinetas", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] }] },
        sections: [{
            properties: { page: { size: { width: 11906, height: 16838, orientation: PageOrientation.LANDSCAPE }, margin: { top: 1000, bottom: 1000, left: 1000, right: 1000 } } },
            footers: { default: pie(textoPie) },
            children: hijos,
        }],
    });
}
function portada(titulo, subtitulo, linea) {
    const c = (texto, o = {}) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: o.after ?? 80 }, children: [t(texto, { size: o.size ?? 22, bold: o.bold, color: o.color })] });
    return [
        new Paragraph({ children: [], spacing: { before: 1500 } }),
        c("SERVICIO NACIONAL DE APRENDIZAJE · SENA · REGIONAL QUINDÍO", { size: 20, bold: true, color: "64748B", after: 420 }),
        c(titulo, { size: 56, bold: true, color: "1E293B", after: 140 }),
        c("Horisoft · Administración de propiedad horizontal", { size: 28, color: "3B82F6", after: 420 }),
        c(subtitulo, { size: 22, after: 60 }),
        c(linea, { size: 20, color: "475569", after: 380 }),
        c(`Versión 1.1 · ${FECHA}`, { bold: true, after: 300 }),
        c("Equipo de desarrollo", { size: 20, bold: true, color: "64748B" }),
        ...EQUIPO.map(n => c(n, { size: 21, after: 30 })),
    ];
}
const COLOR_ESTADO = { "Implementado": "D1FAE5", "Parcial": "FEF3C7", "No implementado": "FEE2E2" };

// ---------------------------------------------------------------- casos de uso
async function casosDeUso() {
    const datos = JSON.parse(fs.readFileSync(path.join(docs, "casos_de_uso.json"), "utf8"));
    const h = [...portada("Casos de uso", "Versión corregida de los casos de uso del análisis (guía GA2-220501093-AA1-EV02)", "Diagramas UML RQ01 a RQ12 con plantillas, generados según el código implementado")];
    h.push(h1("Cómo leer este documento", true));
    h.push(p("Cada requerimiento (RQ) tiene dos páginas: el diagrama UML de casos de uso y su plantilla con el estado frente al análisis original. Los diagramas muestran solo lo que el sistema hace hoy; lo que el análisis pedía y no existe aparece en la tabla de estado como «No implementado» para no presentarlo como disponible."));
    h.push(h2("Notación"));
    h.push(viñeta("Los actores se dibujan fuera del recuadro del sistema; los que realizan el caso principal van a la izquierda y los secundarios a la derecha."));
    h.push(viñeta("Línea continua sin flecha: asociación entre un actor y un caso de uso."));
    h.push(viñeta("«include» (línea discontinua): el caso de la base siempre ejecuta el caso incluido; la flecha apunta al caso incluido."));
    h.push(viñeta("«extend» (línea discontinua): el caso extensor se ejecuta solo si se cumple la condición escrita entre llaves; la flecha apunta al caso base."));
    h.push(viñeta("Flecha con triángulo vacío: generalización. El Administrador hereda todo lo que hace el Administrativo y añade funciones exclusivas."));
    h.push(viñeta("Óvalo azul: función implementada. Óvalo amarillo: implementada solo en parte (por ejemplo, los avisos son internos, sin correo ni push)."));
    h.push(h2("Qué se corrigió frente al PDF anterior"));
    [
        "RQ05 y RQ06 se redibujaron como diagramas UML válidos: los pasos del flujo ya no son óvalos y las relaciones usan include y extend.",
        "RQ03: las relaciones «include» van del caso base al caso incluido, y la plantilla incluye las alternativas (cancelar y gestionar zonas).",
        "RQ04: la plantilla recoge las alternativas reales y sus límites (destinatarios por rol, sin envío programado).",
        "RQ06: el actor «Usuario» pasó a «Usuario autorizado», coherente con la plantilla.",
        "RQ02: el Vigilante ya no accede a las PQR; las consultan el Administrador y el Administrativo y solo el Administrador las responde.",
        "Se agregaron RQ07 (pagos con comprobante), RQ08 (reservas pagadas) y RQ09 (visitas con código QR; el lector abre la cámara y cada rechazo indica su motivo).",
        "Se agregaron RQ10 (cobro masivo de administración), RQ11 (salida y retorno de inventario con documentos firmados) y RQ12 (corrección y anulación de cuentas de cobro).",
        "Cada requerimiento enlaza con su estado real en la tabla de trazabilidad y con los requisitos funcionales RF.",
    ].forEach(x => h.push(viñeta(x)));
    h.push(h2("Resumen de requerimientos", true));
    h.push(tabla(["RQ", "Requerimiento", "Requisitos funcionales", "Actor principal"],
        datos.map(d => [d.rq, d.titulo, d.plantilla["Requisitos"] || "", d.plantilla["Actor principal"] || ""]), [10, 45, 25, 20], { primeraNegrita: true }));

    for (const d of datos) {
        h.push(h1(`${d.rq}. ${d.titulo}`, true));
        h.push(imagen(d.imagen, { maxW: 980, maxH: 600 }));
        h.push(new Paragraph({ children: [t(`Figura. Diagrama de casos de uso ${d.rq}`, { size: 17, italics: true, color: "475569" })], alignment: AlignmentType.CENTER, spacing: { after: 60 } }));
        h.push(h2(`Plantilla del caso de uso ${d.rq}`, true));
        h.push(tabla(null, Object.entries(d.plantilla), [20, 80], { primeraNegrita: true, tam: 18 }));
        if (d.estado.length) {
            h.push(h2(`Estado frente al análisis (${d.rq})`));
            h.push(tabla(["Requerimiento del análisis", "RF", "Estado", "Observaciones"],
                d.estado.map(e => [e.requerimiento, e.rf, e.estado, e.observaciones]), [30, 10, 13, 47], { tam: 17,
                    fondoFila: (f, i) => (i === 2 ? COLOR_ESTADO[f[2]] : undefined) }));
        } else {
            h.push(p("Función ampliada respecto al análisis GA2: no figuraba en el análisis original y está implementada y probada en el sistema (ver docs/trazabilidad.md).", { run: { italics: true, color: "475569" } }));
        }
    }
    return documento("Casos de uso de Horisoft", "Horisoft · Casos de uso v1.1", h);
}

// ---------------------------------------------------------------- diagrama de clases
async function clases() {
    const datos = JSON.parse(fs.readFileSync(path.join(docs, "diagrama_clases.json"), "utf8"));
    const total = datos.clases.length;
    const h = [...portada("Diagrama de clases", "Reemplaza al diagrama de la guía GA4-220501095-AA2-EV04", `${total} clases de modelo generadas desde el código de Django`)];
    h.push(h1("Cómo leer este documento", true));
    h.push(p(`Los diagramas se generan leyendo los modelos reales del sistema, por lo que coinciden con la base de datos y el código. El sistema tiene ${total} clases de dominio agrupadas en siete módulos. Primero se muestra el mapa general y luego un diagrama detallado por módulo, con atributos, métodos y asociaciones.`));
    h.push(h2("Notación"));
    h.push(viñeta("Cada clase tiene tres compartimentos: nombre (con el color de su módulo), atributos y métodos. La clave primaria va en negrita."));
    h.push(viñeta("Un signo «?» después del tipo indica un atributo opcional; {unique} indica valor único; «propiedad» es un valor calculado (por ejemplo, saldo_pendiente)."));
    h.push(viñeta("Las claves foráneas se dibujan como asociaciones con multiplicidad (1, 0..1, 0..*) y el nombre del campo sobre la flecha."));
    h.push(viñeta("Las clases en caja redondeada son vecinas de otro módulo y se muestran solo con su nombre. User es el usuario de Django (django.contrib.auth)."));
    h.push(viñeta("Casi todas las clases se asocian a PropiedadHorizontal y a User; para que el diagrama sea legible esas asociaciones solo se dibujan en el diagrama de Estructura y, para User, en el módulo que lo usa."));
    h.push(h1("Mapa general de clases", true));
    h.push(imagen("clases_general.png", { maxW: 700, maxH: 640 }));
    h.push(new Paragraph({ children: [t(`Figura. Mapa general: ${total} clases en siete módulos`, { size: 17, italics: true, color: "475569" })], alignment: AlignmentType.CENTER }));
    for (const m of datos.modulos) {
        h.push(h1(`Módulo ${m.grupo}`, true));
        h.push(p(`Clases: ${m.clases.join(", ")}.`, { keepNext: true }));
        h.push(imagen(m.archivo, { maxW: 980, maxH: 520 }));
        h.push(new Paragraph({ children: [t(`Figura. Diagrama de clases del módulo ${m.grupo}`, { size: 17, italics: true, color: "475569" })], alignment: AlignmentType.CENTER }));
    }
    h.push(h1("Equivalencias con el diagrama de la guía GA4", true));
    h.push(p("El diagrama conceptual de la guía GA4-220501095-AA2-EV04 tiene un nivel de abstracción distinto del código. Esta tabla relaciona cada clase de la guía con su implementación real:", { keepNext: true }));
    h.push(tabla(["Clase en la guía GA4", "En el código", "Observación"], [
        ["Persona", "Persona (residentes)", "Coincide: documento, nombre, teléfono y correo."],
        ["Usuario", "User (Django) + PerfilUsuario", "El perfil agrega el rol y la persona asociada."],
        ["Empleado", "Vigilante (seguridad); PerfilUsuario con rol Administrador o Administrativo", "No existe una clase Empleado: el rol vive en PerfilUsuario."],
        ["Residente", "Residencia (Persona + UnidadResidencial + rol)", "El rol es propietario o inquilino y hay fecha de inicio y estado activo."],
        ["Pqrs", "Pqr", "Coincide; el tipo, el asunto, la descripción y el estado son atributos."],
        ["Seguimiento_Pqrs", "Atributos respuesta y estado de Pqr", "No hay clase aparte: el seguimiento es un campo."],
        ["Documento", "Documento", "Coincide; archivo PDF en almacenamiento privado."],
        ["Permiso_Documento", "Sin equivalente", "El acceso depende del rol, no de cada documento."],
        ["Cuota_Administracion", "CuentaCobro", "Tiene valor, valor pagado, vencimiento y estado."],
        ["Pago_Administracion", "Pago y ReportePago", "Pago es el registrado; ReportePago es el que informa el residente con comprobante."],
        ["Cartera", "Sin equivalente", "El saldo se calcula desde CuentaCobro (saldo_pendiente)."],
    ], [25, 35, 40], { primeraNegrita: true }));
    h.push(h2("Clases del código que la guía no tenía"));
    h.push(p("ReportePago, PoliticaVisitas, AutorizacionVisita, IntentoValidacionQR, Notificacion, Comunicado, ZonaComun, Reserva, Multa, ConvenioPago, Visitante, Vigilante, Camara, Vehiculo, ItemInventario, MovimientoInventario, CorreccionCuentaCobro, Proveedor, ParametroConfiguracion, AccesoPropiedad, PropiedadHorizontal, UnidadResidencial y AuditEvent."));
    h.push(h1("Atributos por clase", true));
    h.push(p("Detalle de atributos de cada clase para consulta; coincide con el diccionario de datos del Manual Técnico.", { keepNext: true }));
    h.push(tabla(["Clase", "Módulo", "Tabla", "Atributos", "Métodos"],
        datos.clases.map(c => [c.clase, c.app, c.tabla,
            c.atributos.map(a => `${a.nombre}: ${a.tipo}${a.nota}`).join(", "), c.metodos.map(m => m.firma).join(", ") || "—"]),
        [13, 11, 15, 46, 15], { tam: 15, primeraNegrita: true }));
    return documento("Diagrama de clases de Horisoft", "Horisoft · Diagrama de clases v1.1", h);
}

(async () => {
    const salida = [["Casos_de_Uso_Horisoft.docx", await casosDeUso()], ["Diagrama_de_Clases_Horisoft.docx", await clases()]];
    for (const [nombre, doc] of salida) {
        fs.writeFileSync(path.join(docs, nombre), await Packer.toBuffer(doc));
        console.log("Generado docs/" + nombre);
    }
})();
