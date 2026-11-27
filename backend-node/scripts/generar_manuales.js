const fs = require("node:fs");
const path = require("node:path");
const {
    Document, HeadingLevel, ImageRun, Packer, Paragraph, Table, TableCell, TableRow, TextRun,
    AlignmentType, WidthType, TableLayoutType, ShadingType, PageOrientation, Footer, PageNumber, BorderStyle,
} = require("docx");

const raiz = path.resolve(__dirname, "../..");
const carpetaDocs = path.join(raiz, "docs");
const carpetaDiagramas = path.join(carpetaDocs, "diagramas");
const carpetaCapturas = path.join(raiz, "evidencias", "manual_usuario");
const FECHA = "24 de noviembre de 2026";
const VERSION = "1.1";
const EQUIPO = [
    "Bileyner de Jesús Barrios Charris", "Karen Tatiana Prieto Martínez",
    "Santiago Palma Hospital", "Fredy Samuel Imbachi Fernández", "Camilo Alberto González Quintero",
];

// ---------------------------------------------------------------- utilidades de texto
function parrafo(texto, opciones = {}) {
    return new Paragraph({
        children: [new TextRun({ text: texto, size: opciones.size, bold: opciones.bold, italics: opciones.italics, color: opciones.color })],
        spacing: { after: opciones.after ?? 120 },
        alignment: opciones.alineacion,
        keepNext: opciones.keepNext,
    });
}
function mixto(partes, opciones = {}) {
    return new Paragraph({
        children: partes.map(p => (typeof p === "string" ? new TextRun({ text: p }) : new TextRun({ text: p.t, bold: p.b, italics: p.i, font: p.f }))),
        spacing: { after: opciones.after ?? 120 },
    });
}
function encabezado(texto, nivel = HeadingLevel.HEADING_1) { return new Paragraph({ text: texto, heading: nivel, keepNext: true }); }
function h1(t) { return encabezado(t, HeadingLevel.HEADING_1); }
function h2(t) { return encabezado(t, HeadingLevel.HEADING_2); }
function h3(t) { return encabezado(t, HeadingLevel.HEADING_3); }
function viñeta(texto) { return new Paragraph({ text: texto, bullet: { level: 0 }, spacing: { after: 70 } }); }
function viñetaMixta(partes) {
    return new Paragraph({
        children: partes.map(p => (typeof p === "string" ? new TextRun({ text: p }) : new TextRun({ text: p.t, bold: p.b }))),
        bullet: { level: 0 }, spacing: { after: 70 },
    });
}
function paso(numero, texto) {
    return new Paragraph({ children: [new TextRun({ text: `${numero}. `, bold: true, color: "3B82F6" }), new TextRun({ text: texto })], spacing: { after: 70 }, indent: { left: 360 } });
}
function codigo(texto) {
    return texto.split("\n").map(linea => new Paragraph({
        children: [new TextRun({ text: linea === "" ? " " : linea, font: "Consolas", size: 17, color: "0F172A" })],
        shading: { type: ShadingType.CLEAR, fill: "F1F5F9", color: "auto" },
        spacing: { after: 0, line: 250 }, indent: { left: 200, right: 200 },
    })).concat([new Paragraph({ children: [], spacing: { after: 100 } })]);
}
function nota(texto, color = "FEF3C7") {
    return new Paragraph({
        children: [new TextRun({ text: texto, size: 20 })],
        shading: { type: ShadingType.CLEAR, fill: color, color: "auto" },
        border: { left: { style: BorderStyle.SINGLE, size: 18, color: color === "FEF3C7" ? "D97706" : "2563EB", space: 6 } },
        spacing: { before: 80, after: 160 }, indent: { left: 160, right: 160 },
    });
}

// ---------------------------------------------------------------- tablas
const ANCHO_TABLA = 9900; // twips útiles en A4 con márgenes de 1000
function celda(texto, ancho, { encabezado = false, tam = 19, fondo, negrita = false } = {}) {
    const lineas = String(texto).split("\n");
    return new TableCell({
        width: { size: ancho, type: WidthType.DXA },
        shading: encabezado ? { type: ShadingType.CLEAR, fill: "1E293B", color: "auto" } : (fondo ? { type: ShadingType.CLEAR, fill: fondo, color: "auto" } : undefined),
        margins: { top: 50, bottom: 50, left: 90, right: 90 },
        children: lineas.map(l => new Paragraph({
            children: [new TextRun({ text: l, size: tam, bold: encabezado || negrita, color: encabezado ? "FFFFFF" : undefined })],
            spacing: { after: 20 },
        })),
    });
}
function tabla(encabezados, filas, porcentajes, opciones = {}) {
    const anchos = porcentajes.map(p => Math.round(ANCHO_TABLA * p / 100));
    const tam = opciones.tam ?? 19;
    return new Table({
        width: { size: ANCHO_TABLA, type: WidthType.DXA },
        columnWidths: anchos,
        layout: TableLayoutType.FIXED,
        rows: [
            new TableRow({ tableHeader: true, cantSplit: true, children: encabezados.map((e, i) => celda(e, anchos[i], { encabezado: true, tam })) }),
            ...filas.map((f, n) => new TableRow({
                cantSplit: true,
                children: f.map((v, i) => celda(v, anchos[i], { tam, fondo: n % 2 ? "F8FAFC" : undefined, negrita: opciones.primeraNegrita && i === 0 })),
            })),
        ],
    });
}
function separador() { return new Paragraph({ children: [], spacing: { after: 140 } }); }

// ---------------------------------------------------------------- imágenes
function dimensionesPng(buffer) { return { w: buffer.readUInt32BE(16), h: buffer.readUInt32BE(20) }; }
let contadorFiguras = 0;
function figura(archivo, descripcion, { maxW = 640, maxH = 820 } = {}) {
    if (!fs.existsSync(archivo)) throw new Error(`No se encontró la imagen requerida: ${archivo}`);
    const data = fs.readFileSync(archivo);
    const { w, h } = dimensionesPng(data);
    const escala = Math.min(maxW / w, maxH / h, 1);
    contadorFiguras += 1;
    return [
        new Paragraph({
            alignment: AlignmentType.CENTER, keepNext: true,
            children: [new ImageRun({ type: "png", data, transformation: { width: Math.round(w * escala), height: Math.round(h * escala) } })],
            spacing: { before: 100, after: 60 },
        }),
        new Paragraph({
            alignment: AlignmentType.CENTER,
            children: [new TextRun({ text: `Figura ${contadorFiguras}. ${descripcion}`, italics: true, color: "475569", size: 18 })],
            spacing: { after: 200 },
        }),
    ];
}
const diag = (n, d, o) => figura(path.join(carpetaDiagramas, n + ".png"), d, o);
const cap = (n, d, o) => figura(path.join(carpetaCapturas, n + ".png"), d, o);

// ---------------------------------------------------------------- documento
function pie(textoPie) {
    return new Footer({
        children: [new Paragraph({
            alignment: AlignmentType.CENTER,
            children: [
                new TextRun({ text: `${textoPie} · Página `, size: 16, color: "64748B" }),
                new TextRun({ children: [PageNumber.CURRENT], size: 16, color: "64748B" }),
                new TextRun({ text: " de ", size: 16, color: "64748B" }),
                new TextRun({ children: [PageNumber.TOTAL_PAGES], size: 16, color: "64748B" }),
            ],
        })],
    });
}
function portada(tituloDoc, subtitulo) {
    return [
        new Paragraph({ children: [], spacing: { before: 1600 } }),
        new Paragraph({ children: [new TextRun({ text: "SERVICIO NACIONAL DE APRENDIZAJE · SENA · REGIONAL QUINDÍO", size: 20, bold: true, color: "64748B" })], alignment: AlignmentType.CENTER, spacing: { after: 500 } }),
        new Paragraph({ children: [new TextRun({ text: tituloDoc, size: 60, bold: true, color: "1E293B" })], alignment: AlignmentType.CENTER, spacing: { after: 160 } }),
        new Paragraph({ children: [new TextRun({ text: subtitulo, size: 30, color: "3B82F6" })], alignment: AlignmentType.CENTER, spacing: { after: 700 } }),
        new Paragraph({ children: [new TextRun({ text: "Evidencia GA10-220501097-AA10-EV01", size: 24, bold: true })], alignment: AlignmentType.CENTER, spacing: { after: 80 } }),
        new Paragraph({ children: [new TextRun({ text: "Documentación técnica y de usuario del software", size: 22 })], alignment: AlignmentType.CENTER, spacing: { after: 80 } }),
        new Paragraph({ children: [new TextRun({ text: "Tecnólogo en Análisis y Desarrollo de Software (3235904)", size: 22 })], alignment: AlignmentType.CENTER, spacing: { after: 500 } }),
        new Paragraph({ children: [new TextRun({ text: `Versión ${VERSION} · ${FECHA}`, size: 22, bold: true })], alignment: AlignmentType.CENTER, spacing: { after: 500 } }),
        new Paragraph({ children: [new TextRun({ text: "Equipo de desarrollo", size: 20, bold: true, color: "64748B" })], alignment: AlignmentType.CENTER, spacing: { after: 80 } }),
        ...EQUIPO.map(n => new Paragraph({ children: [new TextRun({ text: n, size: 22 })], alignment: AlignmentType.CENTER, spacing: { after: 30 } })),
        new Paragraph({ children: [new TextRun({ text: "", break: 1 })], pageBreakBefore: false }),
    ];
}
function contenido(titulos) {
    return [
        new Paragraph({ children: [new TextRun({ text: "Contenido", bold: true, size: 30, color: "1E293B" })], pageBreakBefore: true, spacing: { after: 160 } }),
        ...titulos.map(t => new Paragraph({ children: [new TextRun({ text: t, size: 22 })], spacing: { after: 70 }, indent: { left: t.startsWith("   ") ? 400 : 0 } })),
    ];
}
// Los elementos { horizontal: [...] } se colocan en una sección apaisada.
function documento(tituloDocumento, textoPie, items) {
    const propiedadesV = { page: { margin: { top: 1000, bottom: 1000, left: 1000, right: 1000 } } };
    const propiedadesH = { page: { size: { orientation: PageOrientation.LANDSCAPE }, margin: { top: 900, bottom: 900, left: 900, right: 900 } } };
    const secciones = [];
    let actual = [];
    const cerrar = () => { if (actual.length) { secciones.push({ properties: propiedadesV, footers: { default: pie(textoPie) }, children: actual }); actual = []; } };
    for (const it of items) {
        if (it && it.horizontal) {
            cerrar();
            secciones.push({ properties: propiedadesH, footers: { default: pie(textoPie) }, children: it.horizontal });
        } else if (Array.isArray(it)) actual.push(...it);
        else actual.push(it);
    }
    cerrar();
    return new Document({
        creator: "Horisoft", title: tituloDocumento, subject: "Documentación del sistema Horisoft",
        description: "Manual generado desde la documentación y el código del proyecto.",
        styles: {
            default: { document: { run: { font: "Arial", size: 21, color: "1F2937" }, paragraph: { spacing: { after: 100 } } } },
            heading1: { run: { font: "Arial", size: 32, bold: true, color: "1E293B" }, paragraph: { spacing: { before: 320, after: 140 } } },
            heading2: { run: { font: "Arial", size: 26, bold: true, color: "2563EB" }, paragraph: { spacing: { before: 220, after: 100 } } },
            heading3: { run: { font: "Arial", size: 22, bold: true, color: "334155" }, paragraph: { spacing: { before: 160, after: 80 } } },
        },
        sections: secciones,
    });
}
async function guardar(doc, nombre) {
    const buffer = await Packer.toBuffer(doc);
    fs.writeFileSync(path.join(carpetaDocs, nombre), buffer);
}
// ================================================================ MANUAL TÉCNICO
function manualTecnico() {
    contadorFiguras = 0;
    const dic = JSON.parse(fs.readFileSync(path.join(carpetaDocs, "diccionario_datos.json"), "utf8"));
    const sql01 = fs.readFileSync(path.join(carpetaDocs, "sql", "01_crear_base_y_usuario.sql"), "utf8").replace(/\r/g, "").trimEnd();
    const indice = [
        "1. Identificación", "2. Requisitos y entorno", "   2.1 Prerrequisitos de instalación", "   2.2 Frameworks, librerías y estándares", "   2.3 Variables de entorno",
        "3. Diseño del sistema", "   3.1 Arquitectura", "   3.2 Diagrama de componentes", "   3.3 Aplicaciones y responsabilidades", "   3.4 Casos de uso y roles", "   3.5 Diagramas de secuencia", "   3.6 Diagramas de actividades", "   3.7 Diagrama de clases",
        "4. Datos", "   4.1 Modelo entidad-relación", "   4.2 Diccionario de datos", "   4.3 Scripts de instalación de la base de datos",
        "5. Instalación y puesta en marcha", "   5.1 Procedimiento paso a paso", "   5.2 Docker Compose", "   5.3 Control de versiones con Git",
        "6. Operación y mantenimiento", "   6.1 Pruebas", "   6.2 Seguridad", "   6.3 Respaldo y recuperación", "   6.4 API REST", "   6.5 Solución de problemas", "   6.6 Historial de cambios y reversión",
        "7. Lista de verificación del manual", "8. Limitaciones y pendientes conocidos", "Anexo A. Diccionario de datos completo", "Anexo B. Trazabilidad con el análisis",
    ];
    const items = [];
    items.push(portada("Manual técnico", "Horisoft · Administración de propiedad horizontal"));
    items.push(contenido(indice));

    // ---------------- 1. Identificación
    items.push(h1("1. Identificación"));
    items.push(tabla(["Dato", "Descripción"], [
        ["Nombre del sistema", "Horisoft"],
        ["Propósito", "Sistema web para administrar una propiedad horizontal: residentes y unidades, reservas de zonas comunes, cuentas de cobro y pagos, PQR, comunicados, documentos, inventario, proveedores y control de visitas con código QR."],
        ["Versión del manual", `${VERSION} · ${FECHA}`],
        ["Versión del software", "Entrega formativa 1.0 (Django 5.2.18). Las etiquetas de versión se asignarán al publicar el repositorio."],
        ["Usuarios del sistema", "Administrador, Administrativo, Residente, Vigilante y Proveedor."],
        ["Lenguaje y plataforma", "Python con Django, base de datos MySQL, interfaz web con plantillas y API REST para la app Android."],
        ["Responsables", EQUIPO.join("\n")],
    ], [24, 76], { primeraNegrita: true }));
    items.push(separador());
    items.push(h3("Alcance"));
    items.push(viñeta("Incluido: gestión de residentes, unidades y residencias; zonas comunes y reservas (con comprobante cuando tienen costo); cuentas de cobro, pagos reportados por el residente y su verificación; multas y convenios de pago; PQR; comunicados con avisos de emergencia; avisos internos; documentos privados; inventario; proveedores; cámaras y vehículos; visitas con código QR; panel administrativo; auditoría; API REST v1 con JWT."));
    items.push(viñeta("Ampliado en la versión 1.1: privacidad de visitas por unidad, cobro masivo de la cuota de administración, corrección y anulación de cuentas por el Administrador con historial y aviso, movimientos de inventario con documentos de salida y entrada firmables, acceso a PQR por rol (sin Vigilante), lector QR con cámara automática y mensajes de rechazo con motivo."));
    items.push(viñeta("No incluido: recibo digital de pago, pasarela de pago electrónica, notificaciones por correo o push, adjuntos en PQR, permisos por documento, votaciones, calendario de eventos y despliegue público. Ver Anexo B."));
    items.push(viñeta("Los módulos de pagos con comprobante, reservas pagadas, QR, avisos y administración de comunicados existen solo en la interfaz web; la app Android cubre inicio de sesión, zonas y reservas."));
    items.push(h3("Control de versiones del documento"));
    items.push(tabla(["Versión", "Fecha", "Cambios", "Responsable"], [[VERSION, "10/11/2026", "Versión completa para la evidencia GA10: requisitos, diseño, datos, instalación, operación y anexos.", "Equipo de desarrollo"]], [10, 14, 56, 20]));

    // ---------------- 2. Requisitos
    items.push(h1("2. Requisitos y entorno"));
    items.push(h2("2.1 Prerrequisitos de instalación"));
    items.push(parrafo("Antes de instalar verifique cada elemento con el comando indicado."));
    items.push(tabla(["Elemento", "Requerido", "Verificación / qué registrar"], [
        ["Sistema operativo", "Windows 10 u 11 (entorno de desarrollo del equipo); Linux para despliegue con Docker.", "Versión y arquitectura de 64 bits."],
        ["Python", "3.10 a 3.13 (compatibilidad declarada). Verificado en 3.12 y 3.13.", "python --version"],
        ["Base de datos", "MySQL 8.4 (Docker Compose) o MySQL de Laragon en desarrollo; codificación utf8mb4; puerto 3306.", "mysql --version"],
        ["Usuario de base de datos", "Cuenta propia de la aplicación (horisoft_app) con permisos limitados a horisoft_db; no usar root.", "Script docs/sql/01_crear_base_y_usuario.sql"],
        ["Git", "Cualquier versión reciente.", "git --version"],
        ["Docker y Docker Compose", "Opcional: despliegue con MySQL, Redis y Nginx.", "docker --version · docker compose version"],
        ["Node.js 22", "Opcional: regenerar los manuales Word y ejecutar el prototipo Express.", "node --version"],
        ["Graphviz", "Opcional: regenerar los diagramas (comando dot).", "dot -V"],
        ["Navegador moderno", "Chrome, Edge o Firefox actualizados; la cámara del lector QR requiere HTTPS o localhost.", "Permiso de cámara concedido al sitio."],
        ["Android Studio", "Opcional: solo para la app móvil (compileSdk 34, minSdk 24).", "Emulador o dispositivo con acceso al servidor."],
    ], [20, 45, 35]));
    items.push(separador());
    items.push(h2("2.2 Frameworks, librerías y estándares"));
    items.push(tabla(["Componente", "Versión", "Función", "Motivo de uso"], [
        ["Django", "5.2.18", "Framework web: ORM, formularios, autenticación, plantillas y migraciones.", "Reglas de negocio y productividad; patrón MVT."],
        ["Django REST Framework", "3.15.2", "API REST bajo /api/v1/ y esquema OpenAPI.", "Servir a la app móvil con serializadores y permisos."],
        ["SimpleJWT", "5.3.1", "Tokens de acceso (15 minutos) y de renovación.", "Autenticación sin estado para la API."],
        ["PyMySQL", "1.1.1", "Controlador Python para MySQL.", "Conexión del ORM con MySQL sin compilar extensiones."],
        ["Gunicorn", "23.0.0", "Servidor WSGI.", "Ejecutar Django en producción."],
        ["WhiteNoise", "6.7.0", "Entrega de archivos estáticos.", "Evitar un servidor adicional para CSS y JS."],
        ["python-dotenv", "1.0.1", "Carga de variables desde .env.", "Separar la configuración del código."],
        ["redis (cliente)", "5.2.1", "Estado de limitación de peticiones compartido.", "Opcional; sin REDIS_URL se usa la caché local."],
        ["qrcode[pil]", "8.2", "Genera la imagen PNG del código QR en el servidor.", "El residente descarga o comparte su QR."],
        ["html5-qrcode (local)", "2.3.8", "Lector de QR por cámara en el navegador.", "Servido como archivo estático, sin CDN."],
        ["Bootstrap · Font Awesome", "5.3.3 · 6.5.1", "Estilos e iconos de la interfaz web.", "Interfaz adaptable sin diseño propio desde cero."],
        ["MySQL", "8.4", "Base de datos de producción (Docker Compose).", "Transacciones y bloqueos de filas (InnoDB)."],
        ["Nginx · Redis", "stable · 7", "Proxy inverso con límite de login · caché compartida.", "Despliegue con Docker Compose."],
        ["coverage", "7.6.12", "Cobertura de pruebas (requirements-dev).", "Verificación en CI."],
        ["pyflakes", "—", "Análisis estático del código.", "Detectar errores antes de las pruebas."],
        ["Express (backend-node)", "—", "Prototipo independiente con sus propias pruebas.", "No participa en el despliegue de Django."],
    ], [20, 11, 38, 31], { tam: 18 }));
    items.push(separador());
    items.push(h3("Estándares y convenciones aplicados"));
    items.push(viñeta("UML 2.x para casos de uso, secuencia, actividades y componentes; modelo entidad-relación con notación de pata de gallo."));
    items.push(viñeta("Arquitectura por capas con patrón MVT de Django, servicios de dominio (services.py) y pruebas por aplicación."));
    items.push(viñeta("API REST con JSON y esquema OpenAPI; autenticación con JSON Web Token (RFC 7519); respuestas con códigos HTTP estándar."));
    items.push(viñeta("Control de acceso por roles (RBAC) centralizado en usuarios/permisos.py y aislamiento de datos por copropiedad."));
    items.push(viñeta("Codificación utf8mb4 en la base de datos, fechas con zona horaria America/Bogota e idioma es-co."));
    items.push(h2("2.3 Variables de entorno"));
    items.push(parrafo("Se definen en el archivo .env (copiado desde .env.example). Los valores de la tabla son ficticios: nunca publique contraseñas, claves ni tokens reales."));
    items.push(tabla(["Variable", "Descripción", "Ejemplo ficticio"], [
        ["DJANGO_ENV", "Entorno de ejecución: development o production.", "development"],
        ["DJANGO_DEBUG", "Modo de depuración; debe ser False en producción.", "False"],
        ["DJANGO_SECRET_KEY", "Clave secreta de Django; larga y aleatoria.", "********"],
        ["DJANGO_ALLOWED_HOSTS", "Dominios o IP permitidos separados por comas.", "localhost,127.0.0.1"],
        ["DJANGO_CSRF_TRUSTED_ORIGINS", "Orígenes HTTPS de confianza para formularios.", "https://su-dominio.com"],
        ["DJANGO_SECURE_SSL_REDIRECT", "Redirige HTTP a HTTPS.", "True"],
        ["DJANGO_SESSION_COOKIE_SECURE · DJANGO_CSRF_COOKIE_SECURE", "Cookies solo por HTTPS.", "True"],
        ["DJANGO_SECURE_HSTS_SECONDS", "Duración de HSTS en segundos.", "31536000"],
        ["MYSQL_HOST · MYSQL_PORT", "Servidor y puerto de MySQL.", "127.0.0.1 · 3306"],
        ["MYSQL_NAME", "Nombre de la base de datos.", "horisoft_db"],
        ["MYSQL_USER · MYSQL_PASSWORD", "Cuenta de la aplicación (no root) y su contraseña.", "horisoft_app · ********"],
        ["REDIS_URL", "Opcional: caché compartida para la limitación de peticiones.", "redis://redis:6379/1"],
        ["HORISOFT_TEST_DATABASE", "Con valor mysql, las pruebas usan MySQL en lugar de SQLite.", "mysql"],
        ["DOCKER_DB_USER · DOCKER_DB_PASSWORD · DOCKER_DB_ROOT_PASSWORD", "Credenciales distintas y fuertes para Docker Compose.", "horisoft_app · ******** · ********"],
        ["HTTP_BIND_ADDRESS · HTTP_PORT", "Dirección y puerto en que Nginx publica el servicio.", "127.0.0.1 · 8080"],
    ], [34, 44, 22], { tam: 18 }));

    // ---------------- 3. Diseño
    items.push(h1("3. Diseño del sistema"));
    items.push(h2("3.1 Arquitectura"));
    items.push(parrafo("Horisoft usa una arquitectura por capas. Cada capa tiene una responsabilidad y se comunica solo con la inmediatamente inferior:"));
    items.push(tabla(["Capa", "Responsabilidad", "Dónde está"], [
        ["Presentación", "Pantallas, formularios y validaciones de entrada; la web usa plantillas Django con Bootstrap y la app móvil consume la API.", "Plantillas de cada aplicación; api_v1; app-movil/"],
        ["Lógica de negocio", "Reglas, permisos por rol, transacciones y servicios: pagos, reservas, QR, avisos.", "views.py, forms.py, services.py y usuarios/permisos.py"],
        ["Acceso a datos", "Modelos y consultas con el ORM; restricciones y bloqueos de filas.", "models.py y migraciones; MySQL"],
    ], [18, 52, 30]));
    items.push(separador());
    items.push(parrafo("Flujo de una solicitud:"));
    [
        "Nginx recibe la petición y, en el login, aplica un límite por dirección IP.",
        "Gunicorn entrega la petición a Django; la interfaz web usa sesión y CSRF, y la API usa JWT.",
        "La vista aplica el rol del usuario y las reglas de acceso de la copropiedad.",
        "Los servicios validan datos y, cuando hay efectos contables o reservas concurrentes, ejecutan transacciones con bloqueo de filas (select_for_update).",
        "El ORM lee o escribe en MySQL y, si aplica, en el almacenamiento privado de archivos.",
        "La respuesta vuelve al cliente; las operaciones de escritura quedan registradas en auditoría.",
    ].forEach((t, i) => items.push(paso(i + 1, t)));

    items.push({ horizontal: [
        h2("3.2 Diagrama de componentes"),
        parrafo("El diagrama identifica los módulos, sus interfaces y dependencias. Las flechas indican el sentido de la comunicación.", { after: 60 }),
        ...diag("componentes", "Componentes de Horisoft: clientes, servidor de aplicación y datos", { maxW: 960, maxH: 560 }),
    ] });
    items.push(tabla(["Componente", "Propósito", "Entradas", "Salidas", "Tecnología", "Dependencias"], [
        ["Interfaz web", "Pantallas por rol para operar el sistema.", "Formularios, archivos y clics del usuario.", "Páginas HTML, imágenes de QR, descargas.", "Plantillas Django, Bootstrap, JavaScript", "Aplicaciones Django, sesión y CSRF"],
        ["API REST v1", "Servir a la app móvil.", "Peticiones JSON con token JWT.", "Respuestas JSON y códigos HTTP.", "DRF, SimpleJWT", "Servicios y formularios de dominio"],
        ["Servicios de dominio", "Reglas de pagos, reservas, QR y avisos.", "Datos validados y usuario.", "Registros nuevos o errores de validación.", "Python, ORM, transacciones", "Modelos y MySQL"],
        ["Base de datos", "Persistir la información.", "Consultas del ORM.", "Filas y bloqueos.", "MySQL 8.4 (InnoDB)", "Usuario de aplicación con permisos mínimos"],
        ["Almacenamiento privado", "Guardar comprobantes y documentos.", "Archivos validados (JPG, PNG, PDF; 5 MB).", "Descargas por vista autenticada.", "Sistema de archivos (private_media/)", "file_validation.py y permisos por rol"],
        ["Generador y lector QR", "Emitir y leer códigos de visita.", "Token de la autorización; imagen o cámara.", "PNG del QR; token leído.", "qrcode[pil], html5-qrcode", "Servicio de visitas"],
        ["Avisos internos", "Informar al residente dentro de la app.", "Eventos de pagos, reservas y emergencias.", "Notificaciones por usuario y contador.", "Aplicación notificaciones", "Servicios de finanzas, reservas y comunicados"],
        ["Auditoría", "Registrar escrituras.", "Método, ruta, estado y usuario.", "Eventos consultables.", "Middleware y modelo AuditEvent", "Sesión de usuario"],
        ["Proxy Nginx", "Entrada pública y límite de login.", "Tráfico HTTP(S).", "Peticiones hacia Gunicorn.", "Nginx", "Gunicorn; terminador TLS"],
    ], [13, 16, 17, 17, 18, 19], { tam: 17 }));
    items.push(separador());

    items.push(h2("3.3 Aplicaciones y responsabilidades"));
    items.push(tabla(["Aplicación", "Responsabilidad", "Modelos principales"], [
        ["residentes", "Propiedad horizontal, personas, unidades y residencias.", "PropiedadHorizontal, Persona, UnidadResidencial, Residencia"],
        ["usuarios", "Perfiles, roles, autenticación, permisos y panel administrativo.", "PerfilUsuario, AccesoPropiedad"],
        ["reservas", "Zonas comunes, reservas, comprobantes y disponibilidad JSON.", "ZonaComun, Reserva"],
        ["pqrs", "Peticiones, quejas, reclamos y sugerencias.", "Pqr"],
        ["financiera", "Cuentas de cobro (individuales y cobro masivo), correcciones y anulaciones con historial, pagos, reportes de pago, multas y convenios.", "CuentaCobro, CorreccionCuentaCobro, Pago, ReportePago, Multa, ConvenioPago"],
        ["comunicaciones", "Comunicados por tipo y vigencia con avisos de emergencia.", "Comunicado"],
        ["notificaciones", "Avisos internos por usuario.", "Notificacion"],
        ["documental", "Documentos privados y descargas.", "Documento"],
        ["seguridad", "Visitantes, QR, política de visitas, vigilantes, cámaras y vehículos.", "Visitante, AutorizacionVisita, PoliticaVisitas, IntentoValidacionQR, Vigilante, Camara, Vehiculo"],
        ["inventario · proveedores · configuracion", "Elementos de inventario con movimientos (salidas, retornos, ingresos y ajustes) y documentos firmados, proveedores y parámetros.", "ItemInventario, MovimientoInventario, Proveedor, ParametroConfiguracion"],
        ["auditoria · api_v1", "Eventos de escritura · serializadores y endpoints JWT.", "AuditEvent"],
    ], [20, 45, 35]));

    items.push(h2("3.4 Casos de uso y roles"));
    items.push(parrafo("El diagrama muestra quién usa el sistema y qué objetivos puede alcanzar. Las líneas discontinuas indican relaciones «include»."));
    items.push(...diag("casos_de_uso", "Casos de uso de Horisoft por rol", { maxW: 560, maxH: 760 }));
    items.push(h3("Matriz de permisos por rol"));
    items.push(parrafo("La matriz vive en usuarios/permisos.py y se modifica en un solo lugar."));
    const Y = "✔", N = "—";
    items.push(tabla(["Acción", "Administrador", "Administrativo", "Residente", "Vigilante", "Proveedor"], [
        ["Consultar residentes, unidades y residencias", Y, Y, N, Y, N],
        ["Crear, editar o eliminar residentes, unidades y residencias", Y, Y, N, N, N],
        ["Gestionar zonas comunes", Y, Y, N, N, N],
        ["Crear reserva", Y, Y, "✔ (propias)", N, N],
        ["Confirmar reserva · verificar reservas pagadas", Y, Y, N, N, N],
        ["Cancelar reserva", Y, Y, "✔ (propias)", N, N],
        ["Gestionar cuentas, pagos, multas y convenios", Y, Y, N, N, N],
        ["Reportar pagos de cuentas propias", N, N, Y, N, N],
        ["Verificar pagos reportados", Y, Y, N, N, N],
        ["Generar QR de visitas propias", N, N, Y, N, N],
        ["Validar QR de visitas", Y, Y, N, Y, N],
        ["Configurar política e intentos QR", Y, N, N, N, N],
        ["Publicar comunicados", Y, Y, N, N, N],
        ["Consultar comunicados vigentes", Y, Y, Y, Y, Y],
        ["Gestionar usuarios", Y, N, N, N, N],
        ["Panel administrativo", Y, Y, N, N, N],
    ], [36, 14, 15, 13, 11, 11], { tam: 17 }));
    items.push(separador());
    items.push(h3("Plantillas de los casos de uso ampliados"));
    const plantilla = (titulo, filas) => [h3(titulo), tabla(["Campo", "Descripción"], filas, [22, 78], { primeraNegrita: true, tam: 18 }), separador()];
    items.push(...plantilla("RQ07. Reportar y verificar un pago", [
        ["Actor principal", "Residente. Secundarios: Administrador y Administrativo."],
        ["Precondiciones", "El residente tiene sesión, una residencia activa y una cuenta de cobro con saldo abierto."],
        ["Flujo principal", "1. Abre Mis cuentas y pagos y elige la cuenta.\n2. Indica valor, fecha, método y referencia y adjunta el comprobante.\n3. El sistema valida archivo y saldo y crea el reporte «Por verificar».\n4. El administrador revisa el comprobante y lo aprueba.\n5. El sistema crea el pago, recalcula el saldo y avisa al residente."],
        ["Alternativos", "A1: el administrador rechaza el reporte con un motivo obligatorio; el residente puede reportar de nuevo.\nA2: el administrador usa «Marcar como pagada», elige el método (incluido «Ajuste administrativo») y escribe una nota."],
        ["Excepciones", "E1: archivo no permitido, firma inválida o mayor de 5 MB.\nE2: valor mayor que el saldo.\nE3: segunda aprobación del mismo reporte (no crea otro pago)."],
        ["Postcondiciones", "Saldo y estado de la cuenta actualizados; acción en auditoría; aviso para el residente."],
    ]));
    items.push(...plantilla("RQ08. Reservar una zona común con costo", [
        ["Actor principal", "Residente. Secundarios: Administrador y Administrativo."],
        ["Precondiciones", "La zona está Disponible y tiene costo; el residente tiene una residencia activa."],
        ["Flujo principal", "1. Consulta la disponibilidad (Libre u Ocupado, actualizada cada 12 segundos).\n2. Elige zona, fecha y horario y adjunta el comprobante.\n3. El sistema bloquea la zona, revalida cruces y crea la reserva «Pendiente»: el horario queda apartado.\n4. El administrador verifica el comprobante.\n5. La reserva pasa a «Confirmada» y el residente recibe un aviso."],
        ["Alternativos", "A1: el administrador rechaza el comprobante; la reserva se cancela y el horario se libera.\nA2: el residente cancela su reserva."],
        ["Excepciones", "E1: horario ocupado (de dos solicitudes simultáneas solo se crea una).\nE2: zona en mantenimiento o inactiva.\nE3: comprobante inválido."],
        ["Postcondiciones", "El horario figura ocupado para todos; acción en auditoría."],
    ]));
    items.push(...plantilla("RQ09. Autorizar y validar una visita con código QR", [
        ["Actor principal", "Residente. Secundarios: Vigilante, Administrativo y Administrador."],
        ["Precondiciones", "Residencia activa; la política de visitas permite generar códigos en ese momento."],
        ["Flujo principal", "1. El residente indica visitante, documento, placa (opcional) y vigencia.\n2. El sistema comprueba ventana horaria, máximo de códigos activos, antelación y duración.\n3. Crea la autorización con un token aleatorio de un solo uso y muestra el QR.\n4. En portería se escanea el QR o se escribe el código.\n5. El sistema valida estado, vigencia y copropiedad en una transacción, crea el Visitante con origen QR y marca el código como Usado."],
        ["Alternativos", "A1: el residente cancela el código antes de usarlo.\nA2: el administrador cambia la política y consulta los intentos."],
        ["Excepciones", "E1: fuera de la ventana horaria o límite alcanzado.\nE2: código vencido, cancelado, ya usado, aún no vigente o de otra copropiedad; el intento queda registrado con la huella del token.\nE3: dos validaciones simultáneas: solo una crea la visita."],
        ["Postcondiciones", "La visita queda en el registro de visitantes y el intento en la trazabilidad de QR."],
    ]));
    items.push(parrafo("Los diagramas UML de RQ01 a RQ12, con sus plantillas y su estado frente al análisis, están completos en el documento Casos_de_Uso_Horisoft (PDF y Word), generado con scripts/generar_casos_uso.py. Aquí se muestran los tres casos ampliados:"));
    items.push(...diag("cu_rq07", "Diagrama UML del caso RQ07: reportar y verificar un pago", { maxW: 640, maxH: 430 }));
    items.push(...diag("cu_rq08", "Diagrama UML del caso RQ08: reservar una zona común con costo", { maxW: 640, maxH: 430 }));
    items.push(...diag("cu_rq09", "Diagrama UML del caso RQ09: autorizar y validar una visita con código QR", { maxW: 640, maxH: 470 }));
    items.push(...diag("cu_rq10", "Diagrama UML del caso RQ10: cobro masivo de administración", { maxW: 640, maxH: 430 }));
    items.push(...diag("cu_rq11", "Diagrama UML del caso RQ11: salida y retorno de inventario con documentos firmados", { maxW: 640, maxH: 430 }));
    items.push(...diag("cu_rq12", "Diagrama UML del caso RQ12: corrección de cuentas de cobro", { maxW: 640, maxH: 430 }));

    items.push(h2("3.5 Diagramas de secuencia"));
    items.push(parrafo("Muestran el orden temporal de los mensajes entre usuario, interfaz, servicio y base de datos en los procesos críticos: pagos, códigos QR, movimientos de inventario y corrección de cuentas."));
    items.push(...diag("secuencia_pago", "Secuencia de un pago reportado y su verificación", { maxW: 640, maxH: 500 }));
    items.push(...diag("secuencia_qr", "Secuencia de generación y validación de un código QR", { maxW: 600, maxH: 500 }));
    items.push(...diag("secuencia_inventario", "Secuencia de salida y retorno de inventario con documentos firmados", { maxW: 640, maxH: 560 }));
    items.push(...diag("secuencia_correccion_cuenta", "Secuencia de corrección o anulación de una cuenta de cobro", { maxW: 640, maxH: 420 }));
    items.push(h2("3.6 Diagramas de actividades"));
    items.push(parrafo("Incluyen decisiones, rutas alternativas y condiciones de finalización."));
    items.push(...diag("actividad_reserva", "Actividad: reserva de una zona común con costo", { maxW: 400, maxH: 640 }));
    items.push(...diag("actividad_qr", "Actividad: generación y validación de un QR de visita", { maxW: 460, maxH: 640 }));
    items.push(...diag("actividad_inventario", "Actividad: salida y retorno de inventario con documentos firmados", { maxW: 400, maxH: 640 }));
    items.push(...diag("actividad_cobro_masivo", "Actividad: cobro masivo de la cuota de administración", { maxW: 420, maxH: 640 }));

    items.push(h2("3.7 Diagrama de clases"));
    items.push(parrafo("El diagrama se genera leyendo los 30 modelos reales de Django (scripts/generar_diagrama_clases.py), por lo que coincide con el código. Se muestra el mapa general; los diagramas detallados por módulo, con atributos, métodos y multiplicidades, están en el documento Diagrama_de_Clases_Horisoft (PDF y Word). Las asociaciones a PropiedadHorizontal y a User no se dibujan en el mapa para mantenerlo legible."));
    items.push(...diag("clases_general", "Mapa general de clases de Horisoft: 30 clases en siete módulos", { maxW: 600, maxH: 700 }));
    items.push(parrafo("El diagrama conceptual de la guía GA4 usa otro nivel de abstracción. Esta tabla relaciona sus clases con el código:"));
    items.push(tabla(["Clase en la guía GA4", "En el código", "Observación"], [
        ["Persona", "Persona (residentes)", "Coincide."],
        ["Usuario", "User (Django) + PerfilUsuario", "El perfil agrega el rol y la persona."],
        ["Empleado", "Vigilante; PerfilUsuario con rol Administrador o Administrativo", "No existe una clase Empleado."],
        ["Residente", "Residencia (Persona + UnidadResidencial + rol)", "El rol es propietario o inquilino."],
        ["Pqrs · Seguimiento_Pqrs", "Pqr", "El seguimiento son los atributos respuesta y estado."],
        ["Documento · Permiso_Documento", "Documento", "No hay permiso por documento: el acceso es por rol."],
        ["Cuota_Administracion · Cartera", "CuentaCobro", "El saldo se calcula (saldo_pendiente); no hay clase Cartera."],
        ["Pago_Administracion", "Pago y ReportePago", "ReportePago es el que informa el residente con comprobante."],
    ], [28, 38, 34], { tam: 18 }));

    // ---------------- 4. Datos
    items.push({ horizontal: [
        h1("4. Datos"),
        h2("4.1 Modelo entidad-relación"),
        parrafo("El modelo se lee del esquema real de la base migrada (scripts/generar_diagramas.py). Cada caja es una tabla; las líneas con pata de gallo indican relaciones uno a muchos del lado de la clave foránea. Las líneas punteadas hacia auth_user (usuarios de Django) se atenúan para no saturar el diagrama.", { after: 60 }),
        ...diag("mer_general", "Modelo entidad-relación general: 30 tablas del proyecto agrupadas por módulo", { maxW: 960, maxH: 640 }),
    ] });
    items.push(parrafo("A continuación se muestran los diagramas detallados por módulo, con las claves primarias (PK) y foráneas (FK). Las cajas compactas son tablas de otros módulos con las que se relaciona."));
    items.push(...diag("mer_estructura", "MER del módulo Estructura: copropiedad, personas, unidades, residencias y perfiles", { maxW: 600, maxH: 520 }));
    items.push(...diag("mer_finanzas", "MER del módulo Finanzas: cuentas de cobro, pagos, reportes, multas y convenios", { maxW: 560, maxH: 520 }));
    items.push(...diag("mer_seguridad", "MER del módulo Seguridad: visitantes, QR, política, vigilantes, cámaras y vehículos", { maxW: 640, maxH: 520 }));
    items.push(...diag("mer_servicios", "MER de reservas, PQR, comunicados, documentos y avisos", { maxW: 400, maxH: 760 }));
    items.push(...diag("mer_operacion", "MER de inventario, proveedores, configuración y auditoría", { maxW: 380, maxH: 560 }));
    items.push(h3("Reglas de integridad relevantes"));
    items.push(viñeta("Claves únicas: número de documento de la persona; token de cada autorización de visita; placa del vehículo; una política de visitas por copropiedad; un acceso por usuario y copropiedad; nombre de zona, NIT de proveedor, documento de vigilante, clave de parámetro y número de unidad únicos dentro de su copropiedad."));
    items.push(viñeta("Claves foráneas con InnoDB; los valores de dinero usan DECIMAL(12,2) y las fechas con hora usan DATETIME(6) con zona horaria de Django."));
    items.push(viñeta("Los bloqueos de fila (select_for_update) evitan la doble aprobación de un reporte de pago, la doble reserva de un horario y el doble uso de un QR."));
    items.push(viñeta("Notificacion tiene el índice (usuario, leída, fecha) para el contador de avisos sin leer."));

    items.push(h2("4.2 Diccionario de datos"));
    items.push(parrafo(`El diccionario completo (${dic.length} tablas y ${dic.reduce((s, t) => s + t.campos.length, 0)} columnas) está en el Anexo A y en el archivo docs/diccionario-datos.md. Se genera con scripts/generar_diccionario.py a partir de los modelos y de la base migrada, por lo que no se desactualiza. Ejemplo de una tabla:`));
    const ejemplo = dic.find(t => t.tabla === "financiera_reportepago");
    items.push(h3(`${ejemplo.tabla} (${ejemplo.modelo})`));
    items.push(tabla(["Columna", "Tipo", "Clave", "Descripción", "Regla / restricción"], ejemplo.campos.map(c => [c.columna, c.tipo, c.clave, c.descripcion, c.reglas]), [20, 14, 18, 18, 30], { tam: 16 }));
    items.push(separador());

    items.push(h2("4.3 Scripts de instalación de la base de datos"));
    items.push(tabla(["Script", "Qué hace", "Cómo se usa"], [
        ["docs/sql/01_crear_base_y_usuario.sql", "Crea la base horisoft_db con utf8mb4 y el usuario horisoft_app con permisos mínimos.", "mysql -u root -p < docs/sql/01_crear_base_y_usuario.sql (reemplazar antes la contraseña de ejemplo)."],
        ["python manage.py migrate", "Procedimiento oficial: crea las tablas aplicando todas las migraciones (71 en total, con las de Django).", "Después de configurar .env."],
        ["docs/sql/02_esquema_mysql.sql", "Esquema de las 43 tablas (30 del proyecto y las de Django) generado con mysqldump --no-data; sirve como referencia o para crear el esquema a mano.", "mysql -u horisoft_app -p horisoft_db < docs/sql/02_esquema_mysql.sql"],
        ["python manage.py crear_administrador", "Crea el primer usuario Administrador.", "--correo tu@correo.com --nombre \"Tu Nombre\""],
        ["python manage.py crear_datos_demo --confirmar", "Carga datos ficticios de demostración (solo en bases de prueba).", "Con DEBUG activo o con el indicador --confirmar."],
    ], [30, 40, 30], { tam: 17 }));
    items.push(separador());
    items.push(parrafo("Contenido del script 01 (la contraseña es un marcador que debe reemplazarse):", { keepNext: true }));
    items.push(...codigo(sql01));
    items.push(nota("El esquema 02 se generó en MariaDB 10.11 y se importó sin errores en una base vacía (41 tablas; el esquema vigente tiene 43 con las dos tablas nuevas de la entrega 1.1). Antes de usarlo en MySQL 8.x debe validarse; el procedimiento oficial es siempre python manage.py migrate.", "DBEAFE"));

    // ---------------- 5. Instalación
    items.push(h1("5. Instalación y puesta en marcha"));
    items.push(h2("5.1 Procedimiento paso a paso"));
    items.push(parrafo("En cada paso se indica el comando exacto, la ruta, el resultado esperado y el error más frecuente con su solución. Los comandos usan la sintaxis de Windows; en Linux o macOS reemplace copy por cp y .venv\\Scripts\\activate por source .venv/bin/activate."));
    const pasoInst = (n, titulo, comandos, ruta, esperado, error) => [
        h3(`Paso ${n}. ${titulo}`),
        ...codigo(comandos),
        tabla(["Ruta", "Resultado esperado", "Error frecuente y solución"], [[ruta, esperado, error]], [22, 33, 45], { tam: 17 }),
        separador(),
    ];
    items.push(...pasoInst(1, "Preparar: verificar herramientas", "python --version\ngit --version\nmysql --version", "Cualquier terminal.", "Se imprimen las versiones; Python entre 3.10 y 3.13.", "«python no se reconoce»: reinstale Python marcando «Add to PATH» y abra una terminal nueva."));
    items.push(...pasoInst(2, "Obtener el código", "git clone https://github.com/barrioscharrisbileyner-ctrl/horisoft\ncd horisoft", "Carpeta de trabajo; luego la carpeta donde está manage.py.", "Aparece manage.py y las carpetas de las aplicaciones.", "«repository not found»: verifique la URL y que su cuenta tenga acceso al repositorio. Si recibió un ZIP, descomprímalo y entre en horisoft-proyecto."));
    items.push(...pasoInst(3, "Configurar: base de datos y variables", "mysql -u root -p < docs/sql/01_crear_base_y_usuario.sql\ncopy .env.example .env", "Raíz del proyecto (donde está manage.py).", "Existe la base horisoft_db y el archivo .env. Edite .env con su usuario, contraseña y, en desarrollo, DJANGO_ENV=development y DJANGO_DEBUG=True.", "«Access denied»: revise MYSQL_USER y MYSQL_PASSWORD. No use root y no publique el archivo .env."));
    items.push(...pasoInst(4, "Instalar dependencias", "python -m venv .venv\n.venv\\Scripts\\activate\npip install -r requirements.txt", "Raíz del proyecto.", "El prompt muestra (.venv) y pip termina sin errores.", "«No module named …»: el entorno virtual no está activo; actívelo de nuevo antes de ejecutar comandos."));
    items.push(...pasoInst(5, "Inicializar la base de datos", "python manage.py migrate\npython manage.py crear_administrador --correo tu@correo.com --nombre \"Tu Nombre\"\npython manage.py crear_datos_demo --confirmar   (opcional, solo pruebas)", "Raíz del proyecto.", "migrate termina con «OK» en cada migración; el comando de administrador confirma la creación del usuario.", "«Can't connect to MySQL server»: inicie MySQL (Laragon o servicio) y revise MYSQL_HOST y MYSQL_PORT. «Los datos demo solo se cargan con DEBUG activo…»: agregue --confirmar solo en una base de pruebas."));
    items.push(...pasoInst(6, "Validar y ejecutar", "python manage.py check\npython manage.py test\npython manage.py runserver", "Raíz del proyecto.", "check: «no issues»; test: «Ran 148 tests … OK» (3 se omiten en SQLite); runserver: el sistema responde en http://127.0.0.1:8000/usuarios/login/.", "Puerto ocupado: use python manage.py runserver 8001. Si falla una prueba, revise el entorno y repórtelo con el mensaje completo."));
    items.push(nota("Prueba final recomendada: pida a otra persona que repita estos seis pasos en un equipo limpio; el manual solo se considera verificado cuando esa persona logra iniciar sesión sin ayuda.", "DBEAFE"));

    items.push(h2("5.2 Docker Compose"));
    items.push(parrafo("La pila incluye MySQL 8.4, Redis, la aplicación con Gunicorn y Nginx. Complete en .env las credenciales DOCKER_DB_USER, DOCKER_DB_PASSWORD y DOCKER_DB_ROOT_PASSWORD con valores distintos y fuertes."));
    items.push(...codigo("docker compose up -d db\ndocker compose --profile maintenance run --rm migrate\ndocker compose up --build -d web nginx\ndocker compose logs -f web nginx"));
    items.push(viñeta("Nginx se publica solo en 127.0.0.1:8080; debe quedar detrás de un terminador TLS y enviar X-Forwarded-Proto: https."));
    items.push(viñeta("Las pruebas de concurrencia con MySQL usan el perfil test de Docker Compose o la variable HORISOFT_TEST_DATABASE=mysql."));
    items.push(nota("Estado: la ejecución de docker compose up --build no se verificó en este entorno de trabajo; confírmela antes de presentar el despliegue como probado."));

    items.push(h2("5.3 Control de versiones con Git"));
    items.push(...codigo("git --version              # verificar\ngit clone https://github.com/barrioscharrisbileyner-ctrl/horisoft # obtener el código\ncd horisoft      # entrar al proyecto\ngit status                # revisar cambios\ngit pull                  # actualizar\npython manage.py migrate  # aplicar migraciones nuevas"));
    items.push(viñeta("Documente en el repositorio la URL, la rama principal y los permisos de los evaluadores."));
    items.push(viñeta("Nunca versione .env, .venv, node_modules, db.sqlite3, .coverage ni respaldos; .gitignore y .dockerignore ya los excluyen."));
    items.push(viñeta("Para entregar el proyecto use python scripts/empaquetar_kit.py (o empaquetar_kit.bat): genera un ZIP sin archivos sensibles."));

    // ---------------- 6. Operación
    items.push(h1("6. Operación y mantenimiento"));
    items.push(h2("6.1 Pruebas"));
    items.push(parrafo("El sistema se valida con pruebas automáticas por aplicación y con casos manuales documentados en docs/plan-de-pruebas.md (CP-01 a CP-92)."));
    items.push(tabla(["Aplicación", "Pruebas", "Cobertura funcional"], [
        ["residentes", "20", "Personas, unidades, residencias y aislamiento por copropiedad"],
        ["usuarios", "12", "Roles, permisos, panel y primer administrador"],
        ["reservas", "20", "Zonas, reservas, comprobantes, disponibilidad y concurrencia"],
        ["pqrs", "7", "Radicación y gestión"],
        ["financiera", "21", "Cuentas, pagos, reportes, ajuste administrativo y concurrencia"],
        ["comunicaciones", "11", "Tipos, vigencia, emergencias y roles"],
        ["documental", "7", "Carga, permisos y descarga privada"],
        ["seguridad", "18", "QR, política, validación, intentos y concurrencia"],
        ["inventario · proveedores · configuracion · auditoria", "17", "CRUD por copropiedad y auditoría"],
        ["notificaciones", "4", "Aislamiento, lectura y enlaces externos"],
        ["api_v1", "11", "JWT, permisos y endpoints"],
        ["Total (entrega 1.0)", "148", "OK en SQLite (3 omitidas que requieren MySQL) y 148 OK en MariaDB 10.11"],
        ["Nuevas en la entrega 1.1", "30", "Visitas por unidad, PQR por rol, cobro masivo, correcciones de cuentas, inventario, lector QR y validación de QR. Escritas; pendientes de ejecutar."],
    ], [34, 12, 54], { tam: 18 }));
    items.push(separador());
    items.push(h3("Registro de ejecución"));
    items.push(tabla(["Fecha", "Versión probada", "Responsable", "Resultado", "Defectos encontrados y corregidos"], [[
        "10/11/2026", "Entrega 1.0", "Equipo de desarrollo",
        "Aprobado: 148 pruebas Django en SQLite y en MariaDB 10.11; check y migraciones sin cambios; pyflakes sin avisos.",
        "1) Botones de la interfaz sin estilo (clase btn-horisoft sin definir). 2) Menú del administrador desbordado: ocultaba enlaces y «Cerrar sesión». 3) Bajo contraste del nombre de usuario. 4) Una prueba dependía del idioma del mensaje. 5) Los manuales Word se generaban con viñetas inválidas.",
    ], [
        "24/11/2026", "Entrega 1.1", "Equipo de desarrollo",
        "Pendiente: se escribieron 30 pruebas nuevas y se actualizaron la documentación y los diagramas; la suite completa y la migración aún no se han ejecutado en el entorno del equipo.",
        "Correcciones de esta entrega: el residente veía las visitas de todo el conjunto; el Vigilante podía abrir las PQR; el Administrativo recibía 403 en PQR; la lista de vigilantes mostraba su documento; el formulario rápido de cantidad de inventario recibía texto; los códigos QR podían rechazarse por una vigencia que iniciaba en el futuro.",
    ]], [11, 12, 14, 29, 34], { tam: 16 }));
    items.push(separador());
    items.push(h3("Casos manuales añadidos en esta entrega"));
    items.push(tabla(["Caso", "Acción", "Resultado esperado", "Evidencia", "Estado"], [
        ["CP-72", "Marcar una cuenta como pagada con «Ajuste administrativo», primero sin nota y luego con nota.", "Sin nota se rechaza; con nota se registra un pago por el saldo y la cuenta pasa a Pagada.", "Captura", "Pendiente"],
        ["CP-73", "Reportar un pago y reservar una zona con costo; aprobar y rechazar como administrador.", "El residente ve el aviso con contador; el rechazo muestra el motivo.", "Captura", "Pendiente"],
        ["CP-74", "Publicar un comunicado de emergencia e ingresar como otro residente y como residente de otra copropiedad.", "Los residentes de la copropiedad reciben el aviso; nadie ve avisos ajenos.", "Captura", "Pendiente"],
        ["CP-75", "Abrir Validar QR por HTTPS con cámara real, escanear y repetir sin permiso de cámara.", "Con cámara se valida; sin permiso queda utilizable el código manual.", "Captura", "Pendiente"],
    ], [8, 32, 32, 14, 14], { tam: 17 }));
    items.push(parrafo("Los flujos de pagos, reservas, QR y comunicados se recorrieron con los cuatro roles sobre datos ficticios y sus capturas están en el manual de usuario; el registro formal de los casos CP-55 a CP-75 sigue Pendiente hasta que el aprendiz los ejecute con su propia evidencia."));

    items.push(h2("6.2 Seguridad"));
    items.push(tabla(["Tema", "Medida"], [
        ["Acceso y permisos", "Roles con la matriz de la sección 3.4; el aislamiento por copropiedad impide ver o modificar datos de otra. La interfaz usa sesión y CSRF; la API usa JWT de 15 minutos con renovación."],
        ["Protección de datos", "Contraseñas gestionadas por Django; secretos solo en .env; usuario de base de datos con permisos mínimos; respuestas de error sin datos internos."],
        ["Archivos", "Solo JPG, PNG o PDF de hasta 5 MB, con validación de extensión y firma real; nombre aleatorio; carpeta privada; descarga solo por vista autenticada que comprueba rol y copropiedad."],
        ["Códigos QR", "Token aleatorio de un solo uso; la imagen solo la ve el residente dueño; los intentos guardan la huella del token y nunca el token."],
        ["Transporte", "En producción: HTTPS obligatorio, cookies seguras y HSTS; la cámara del lector requiere HTTPS."],
        ["Límites y trazabilidad", "Nginx limita el login por IP; DRF limita login y renovación; las escrituras quedan en auditoría."],
        ["Concurrencia", "Pagos, reservas y QR usan transacciones con select_for_update."],
    ], [22, 78], { primeraNegrita: true, tam: 18 }));
    items.push(separador());

    items.push(h2("6.3 Respaldo y recuperación"));
    items.push(...codigo("python scripts/backup_db.py backups/horisoft.sql\npython scripts/restore_db.py backups/horisoft.sql --confirm-database horisoft_db"));
    items.push(viñeta("La restauración exige escribir el nombre exacto de la base y RESTORE-<nombre>, y sobrescribe los datos actuales."));
    items.push(viñeta("El respaldo SQL no incluye los comprobantes y documentos: respalde también la carpeta private_media/ (o el volumen de Docker)."));
    items.push(viñeta("Frecuencia recomendada: diaria para la base de datos, conservando al menos los últimos 7 respaldos en una ubicación distinta del servidor; pruebe la restauración periódicamente en un entorno aparte."));
    items.push(viñeta("Recuperación ante falla: restaurar el último respaldo, aplicar python manage.py migrate, comprobar con python manage.py check y recuperar private_media/."));

    items.push(h2("6.4 API REST"));
    items.push(parrafo("Base: /api/v1/. Esquema OpenAPI en GET /api/v1/schema/. Se autentica con POST /api/v1/auth/login/ (devuelve access y refresh) y se envía Authorization: Bearer <access>. No publique tokens ni credenciales."));
    items.push(tabla(["Método", "Ruta", "Acceso", "Descripción"], [
        ["GET", "/health/", "Público", "Estado del servicio"],
        ["POST", "/auth/login/ · /auth/refresh/", "Público con límite de tasa", "Obtener y renovar el JWT"],
        ["GET", "/auth/me/", "Autenticado", "Datos del usuario y residencias"],
        ["GET", "/residentes/me/", "Residente", "Datos básicos del residente"],
        ["GET", "/zonas-comunes/", "Roles del sistema", "Zonas de las copropiedades autorizadas"],
        ["GET · POST", "/reservas/", "Roles del sistema", "Listar y crear reservas"],
        ["POST", "/reservas/{id}/cancelar/", "Administrador, Administrativo, Residente", "Cancelar una reserva"],
        ["GET · POST", "/pqrs/", "Administrador, Administrativo, Residente", "Listar y crear PQR (el Vigilante no tiene acceso)"],
        ["GET", "/comunicados/", "Roles del sistema", "Comunicados publicados"],
    ], [14, 30, 28, 28], { tam: 17 }));
    items.push(...codigo("POST /api/v1/reservas/\n{\n  \"zona\": 1, \"residencia\": 1, \"fecha\": \"2026-12-10\",\n  \"hora_inicio\": \"09:00\", \"hora_fin\": \"10:00\"\n}\n\nRespuestas: 201 creada · 400 datos inválidos · 401 sin token · 403 sin permiso · 404 fuera del ámbito"));

    items.push(h2("6.5 Solución de problemas"));
    items.push(tabla(["Síntoma", "Qué revisar"], [
        ["La aplicación no inicia", "Variables de .env, entorno virtual activo, dependencias instaladas y el mensaje del registro (docker compose logs web)."],
        ["No conecta a la base de datos", "Servicio MySQL activo, host, puerto, usuario, contraseña y permisos sobre horisoft_db."],
        ["Falla una llamada a la API", "Ruta, método, encabezado Authorization, vigencia del token (15 minutos) y el código HTTP devuelto."],
        ["Datos inconsistentes", "Reglas y restricciones del modelo, transacciones y el registro de auditoría de la operación."],
        ["La cámara del lector QR no abre", "Usar HTTPS (o localhost), permitir la cámara en el navegador; mientras tanto escribir el código manualmente."],
        ["Un comprobante es rechazado al subirlo", "Formato (JPG, PNG o PDF), tamaño máximo de 5 MB y que el archivo no esté dañado."],
        ["Una migración falla", "Respaldar primero, revisar el mensaje, no editar migraciones ya aplicadas y repetir en una copia de la base."],
        ["No se ve el menú completo", "Actualizar la página (Ctrl + F5) para cargar la hoja de estilos nueva."],
    ], [30, 70], { primeraNegrita: true, tam: 18 }));
    items.push(separador());

    items.push(h2("6.6 Historial de cambios y reversión"));
    items.push(tabla(["Versión", "Fecha", "Cambios", "Responsable"], [
        ["1.0", "10/11/2026", "Entrega formativa: módulos de residentes, reservas, PQR, finanzas, comunicados, documentos, seguridad, inventario, proveedores y API; pagos con comprobante, reservas pagadas, QR, avisos internos, ajuste administrativo, pruebas de concurrencia con MySQL y empaquetado seguro; correcciones de interfaz.", "Equipo de desarrollo"],
        ["1.1", "24/11/2026", "Privacidad de visitas por unidad; cobro masivo de administración; corrección y anulación de cuentas con historial y aviso; movimientos de inventario con documentos firmables; acceso a PQR por rol; lector QR con cámara automática y validación de QR con motivos de rechazo; 2 tablas nuevas (30 en total) y 3 migraciones (71 en total).", "Equipo de desarrollo"],
    ], [10, 14, 56, 20], { tam: 17 }));
    items.push(parrafo("Procedimiento de reversión: (1) respaldar la base y private_media/; (2) cambiar el código a la versión anterior con git checkout de la etiqueta o commit anterior; (3) restaurar el respaldo correspondiente si las migraciones cambiaron el esquema; (4) ejecutar python manage.py check y las pruebas; (5) registrar la reversión en esta tabla."));

    // ---------------- 7. Lista de verificación
    items.push(h1("7. Lista de verificación del manual"));
    items.push(tabla(["Área", "Contenido exigido", "Dónde se cubre", "Estado"], [
        ["Identificación", "Nombre, versión, alcance y responsables", "Sección 1", "Cubierto"],
        ["Entorno", "Requisitos, dependencias y variables", "Sección 2", "Cubierto"],
        ["Diseño", "Arquitectura, componentes, casos de uso, clases, secuencia y actividades", "Sección 3", "Cubierto"],
        ["Datos", "Modelo ER, diccionario y scripts", "Sección 4 y Anexo A", "Cubierto"],
        ["Instalación", "Pasos reproducibles y validación", "Sección 5", "Cubierto; falta la prueba con otra persona"],
        ["Calidad", "Pruebas, seguridad y mantenimiento", "Sección 6", "Cubierto; pendientes MySQL 8.4 y cámara real"],
    ], [18, 38, 22, 22], { tam: 18 }));
    items.push(separador());

    // ---------------- 8. Limitaciones
    items.push(h1("8. Limitaciones y pendientes conocidos"));
    items.push(tabla(["Tema", "Situación"], [
        ["MySQL 8.4", "Las pruebas de concurrencia pasan en MariaDB 10.11; falta repetirlas en MySQL 8.4 (Docker Compose o CI)."],
        ["Lector QR con cámara", "No se probó con un dispositivo real; requiere HTTPS en producción y no hay mensaje específico cuando el permiso de cámara se niega."],
        ["HTTPS", "La configuración de Nginx del repositorio publica HTTP; el TLS debe terminarse en un componente confiable delante de Nginx."],
        ["Docker y Android", "No se ejecutaron docker compose up --build ni la app en un emulador en esta entrega."],
        ["Funciones fuera de alcance", "Recibo digital, pasarela de pago, correo y push, adjuntos en PQR, permisos por documento, votaciones y calendario."],
        ["Repositorio y Drive", "Publicar el repositorio con commits y compartir el Drive con permisos comprobados."],
    ], [25, 75], { primeraNegrita: true, tam: 18 }));

    // ---------------- Anexos
    items.push(h1("Anexo A. Diccionario de datos completo"));
    items.push(parrafo(`Generado por scripts/generar_diccionario.py desde la base migrada: ${dic.length} tablas. Los tipos son los de MySQL/MariaDB.`));
    for (const t of dic) {
        items.push(h3(`${t.tabla} · ${t.modelo} (módulo ${t.modulo})`));
        items.push(tabla(["Columna", "Tipo", "Clave", "Descripción", "Regla / restricción"], t.campos.map(c => [c.columna, c.tipo, c.clave, c.descripcion, c.reglas]), [20, 14, 20, 16, 30], { tam: 15 }));
        if (t.indices.length) items.push(parrafo("Índices: " + t.indices.map(i => `${i.nombre} (${i.columnas.join(", ")}${i.unico ? ", único" : ""})`).join("; "), { size: 16, color: "475569" }));
        items.push(separador());
    }
    items.push(h1("Anexo B. Trazabilidad con el análisis"));
    items.push(parrafo("Estado real de los requerimientos del análisis (guía GA2). El detalle con las pruebas de cada uno está en docs/trazabilidad.md."));
    items.push(tabla(["Requerimiento", "Estado", "Observación"], [
        ["RQ01 Registrar pagos y estado de cuenta", "Implementado", "Incluye reporte con comprobante y ajuste administrativo."],
        ["RQ01 Alertas automáticas de cuotas", "Parcial", "Solo avisos de aprobación o rechazo de pagos."],
        ["RQ01 Recibo digital · pasarela de pago", "No implementado", "Fuera de alcance; PSE y Tarjeta son solo métodos registrados a mano."],
        ["RQ02 Registrar quejas y estados", "Implementado", "Estados Abierta, En proceso y Cerrada."],
        ["RQ02 Adjuntos y notificaciones", "No implementado", "Fuera de alcance."],
        ["RQ03 Disponibilidad, reserva y sin duplicados", "Implementado", "Concurrencia probada en MariaDB."],
        ["RQ03 Confirmaciones al residente", "Parcial", "Aviso interno; sin correo ni push."],
        ["RQ04 Comunicados", "Parcial", "Por rol (Todos, Administradores, Residentes, Vigilantes); no por torre."],
        ["RQ04 Programar envío · correo y push", "No implementado", "Fuera de alcance."],
        ["RQ05 Gestión de residentes y unidades", "Implementado", "Sin autoedición del residente."],
        ["RQ06 Documentos", "Parcial", "Carga y descarga privadas; sin búsqueda ni permisos por documento."],
        ["Directorio de proveedores", "Implementado", "—"],
        ["Reportes · calendario · votaciones", "Parcial / No implementado", "Panel de indicadores; sin calendario ni votaciones."],
        ["RQ07 a RQ09 (pagos, reservas pagadas, QR)", "Implementado", "Agregados después del análisis."],
    ], [38, 20, 42], { tam: 17 }));
    return documento("Manual técnico de Horisoft", "Horisoft · Manual técnico v" + VERSION, items);
}

// ================================================================ MANUAL DE USUARIO
// ================================================================ MANUAL DE USUARIO (v1.1)
// Estructura alineada con ISO/IEC/IEEE 26514 e IEEE 1063: portada con control de versiones, contenido,
// convenciones, procedimientos (objetivo + prerrequisito + pasos + resultado esperado), capturas con
// referencias numeradas, solución de problemas por síntoma/causa/acción, glosario y soporte.
const {
    Tab, TabStopType, LeaderType,
} = require("docx");

const VERSION_UM = "1.2";
const FECHA_UM = "24 de noviembre de 2026";
const carpetaAnotadas = path.join(raiz, "evidencias", "manual_usuario_anotadas");
const ARCHIVO_PAGINAS = path.join(carpetaDocs, "paginas_manual_usuario.json");
// Datos de contacto opcionales para la sección de soporte (se leen del entorno para no escribirlos en el código).
const SOPORTE = { correo: process.env.HORISOFT_SOPORTE_CORREO || "barrioscharrisbileyner@gmail.com", repositorio: process.env.HORISOFT_REPO_URL || "https://github.com/barrioscharrisbileyner-ctrl/horisoft" };

// Numeración de figuras: «Figura capítulo.secuencia». Si el orden cambia, el generador falla en vez de dejar referencias erróneas.
const F = {
    login: "3.1", inicio: "3.2",
    cuentas: "4.1", reportar: "4.2", porVerificar: "4.3", avisos: "4.4", reserva: "4.5", reservasLista: "4.6", qr: "4.7", pqr: "4.8", comunicados: "4.9", denegado: "4.10",
    panel: "5.1", cuentaNueva: "5.2", cuentasLista: "5.3", pagosVerificar: "5.4", pagoAprobado: "5.5", reservasVerificar: "5.6", comunicadoNuevo: "5.7",
    politica: "5.8", intentos: "5.9", visitantes: "5.10", pqrLista: "5.11", residentes: "5.12", zonas: "5.13",
    validar: "6.1", valido: "6.2", usado: "6.3",
};

let capUM = 0;
let figUM = 0;
let entradasIndice = [];

// ---------------------------------------------------------------- texto con formato: **negrita** y __cursiva__
function ricos(texto, base = {}) {
    return String(texto).split(/(\*\*[^*]+\*\*|__[^_]+__)/g).filter(p => p !== "").map(p => {
        if (p.startsWith("**")) return new TextRun({ ...base, text: p.slice(2, -2), bold: true });
        if (p.startsWith("__")) return new TextRun({ ...base, text: p.slice(2, -2), italics: true });
        return new TextRun({ ...base, text: p });
    });
}
function pR(texto, o = {}) {
    return new Paragraph({ children: ricos(texto, o.run || {}), spacing: { after: o.after ?? 120 }, keepNext: o.keepNext, alignment: o.alineacion });
}
function viñetaR(texto) { return new Paragraph({ children: ricos(texto), bullet: { level: 0 }, spacing: { after: 70 } }); }
function pasoUM(n, texto) {
    return new Paragraph({
        children: [new TextRun({ text: `${n}.`, bold: true, color: "2563EB" }), new TextRun({ children: [new Tab()] }), ...ricos(texto)],
        spacing: { after: 80 }, indent: { left: 540, hanging: 360 }, keepLines: true,
    });
}
function etiquetaPasos() {
    return new Paragraph({ children: [new TextRun({ text: "Pasos", bold: true, color: "1E293B" })], spacing: { before: 140, after: 60 }, keepNext: true });
}

// ---------------------------------------------------------------- alertas y resultado esperado
const ESTILOS_ALERTA = {
    nota: { etiqueta: "NOTA", fondo: "DBEAFE", borde: "2563EB", color: "1E40AF" },
    precaucion: { etiqueta: "PRECAUCIÓN", fondo: "FEF3C7", borde: "D97706", color: "92400E" },
    advertencia: { etiqueta: "ADVERTENCIA", fondo: "FEE2E2", borde: "DC2626", color: "991B1B" },
    resultado: { etiqueta: "RESULTADO ESPERADO", fondo: "DCFCE7", borde: "16A34A", color: "166534" },
};
function alerta(tipo, texto) {
    const a = ESTILOS_ALERTA[tipo];
    return new Paragraph({
        children: [new TextRun({ text: `${a.etiqueta}. `, bold: true, color: a.color, size: 20 }), ...ricos(texto, { size: 20 })],
        shading: { type: ShadingType.CLEAR, fill: a.fondo, color: "auto" },
        border: { left: { style: BorderStyle.SINGLE, size: 18, color: a.borde, space: 6 } },
        spacing: { before: 100, after: 160 }, indent: { left: 160, right: 160 }, keepLines: true,
    });
}

// ---------------------------------------------------------------- tablas con texto enriquecido
function celdaR(texto, ancho, { encabezado = false, tam = 19, fondo, negrita = false } = {}) {
    return new TableCell({
        width: { size: ancho, type: WidthType.DXA },
        shading: encabezado ? { type: ShadingType.CLEAR, fill: "1E293B", color: "auto" } : (fondo ? { type: ShadingType.CLEAR, fill: fondo, color: "auto" } : undefined),
        margins: { top: 50, bottom: 50, left: 90, right: 90 },
        children: String(texto).split("\n").map(l => new Paragraph({
            children: encabezado ? [new TextRun({ text: l, size: tam, bold: true, color: "FFFFFF" })] : ricos(l, { size: tam, bold: negrita || undefined }),
            spacing: { after: 20 },
        })),
    });
}
function tablaR(encabezados, filas, porcentajes, opciones = {}) {
    const anchos = porcentajes.map(p => Math.round(ANCHO_TABLA * p / 100));
    const tam = opciones.tam ?? 19;
    return new Table({
        width: { size: ANCHO_TABLA, type: WidthType.DXA },
        columnWidths: anchos,
        layout: TableLayoutType.FIXED,
        rows: [
            new TableRow({ tableHeader: true, cantSplit: true, children: encabezados.map((e, i) => celdaR(e, anchos[i], { encabezado: true, tam })) }),
            ...filas.map((f, n) => new TableRow({
                cantSplit: true,
                children: f.map((v, i) => celdaR(v, anchos[i], { tam, fondo: n % 2 ? "F8FAFC" : undefined, negrita: opciones.primeraNegrita && i === 0 })),
            })),
        ],
    });
}
function fichaProcedimiento(objetivo, prerreq) {
    const a0 = Math.round(ANCHO_TABLA * 0.15);
    const anchos = [a0, ANCHO_TABLA - a0];
    const fila = (et, tx) => new TableRow({ cantSplit: true, children: [celdaR(et, anchos[0], { fondo: "E2E8F0", negrita: true }), celdaR(tx, anchos[1])] });
    return new Table({
        width: { size: ANCHO_TABLA, type: WidthType.DXA }, columnWidths: anchos, layout: TableLayoutType.FIXED,
        rows: [fila("Objetivo", objetivo), fila("Prerrequisito", prerreq)],
    });
}
// Un procedimiento = ficha (objetivo y prerrequisito) + pasos numerados + resultado esperado.
function procedimiento({ objetivo, prerreq, pasos, resultado }) {
    return [
        fichaProcedimiento(objetivo, prerreq),
        etiquetaPasos(),
        ...pasos.map((t, i) => pasoUM(i + 1, t)),
        alerta("resultado", resultado),
    ];
}

// ---------------------------------------------------------------- encabezados y figuras
function H1U(titulo, { salto = false } = {}) {
    capUM = parseInt(titulo, 10);
    figUM = 0;
    entradasIndice.push({ titulo, nivel: 1 });
    return new Paragraph({ text: titulo, heading: HeadingLevel.HEADING_1, keepNext: true, pageBreakBefore: salto });
}
function H2U(titulo) { entradasIndice.push({ titulo, nivel: 2 }); return h2(titulo); }

function figuraUM(archivo, descripcion, { id, maxW = 600, maxH = 560, conLeyenda = false } = {}) {
    if (!fs.existsSync(archivo)) throw new Error(`No se encontró la imagen requerida: ${archivo}`);
    const data = fs.readFileSync(archivo);
    const { w, h } = dimensionesPng(data);
    const escala = Math.min(maxW / w, maxH / h, 1);
    figUM += 1;
    const numero = `${capUM}.${figUM}`;
    if (id && F[id] !== numero) throw new Error(`La figura «${id}» debería ser ${F[id]} pero quedó como ${numero}; actualice la tabla F.`);
    return [
        new Paragraph({
            alignment: AlignmentType.CENTER, keepNext: true,
            children: [new ImageRun({ type: "png", data, transformation: { width: Math.round(w * escala), height: Math.round(h * escala) } })],
            spacing: { before: 100, after: 60 },
        }),
        new Paragraph({
            alignment: AlignmentType.CENTER, keepNext: conLeyenda,
            children: [new TextRun({ text: `Figura ${numero}. ${descripcion}`, italics: true, color: "475569", size: 18 })],
            spacing: { after: conLeyenda ? 80 : 200 },
        }),
    ];
}
const fig = (id, nombre, desc, o = {}) => figuraUM(path.join(carpetaCapturas, nombre + ".png"), desc, { id, ...o });
function leyenda(filas) {
    return [tablaR(["N.º", "Elemento", "Qué hace"], filas.map(([n, e, q]) => [String(n), `**${e}**`, q]), [8, 27, 65], { tam: 17 }), separador()];
}
const figA = (id, nombre, desc, filas, o = {}) => [...figuraUM(path.join(carpetaAnotadas, nombre + ".png"), desc, { id, conLeyenda: true, ...o }), ...leyenda(filas)];

// ---------------------------------------------------------------- portada, información y contenido
function portadaUM() {
    const centro = (texto, o = {}) => new Paragraph({ children: [new TextRun({ text: texto, size: o.size ?? 22, bold: o.bold, color: o.color })], alignment: AlignmentType.CENTER, spacing: { after: o.after ?? 60 } });
    return [
        new Paragraph({ children: [], spacing: { before: 1200 } }),
        centro("SERVICIO NACIONAL DE APRENDIZAJE · SENA · REGIONAL QUINDÍO", { size: 20, bold: true, color: "64748B", after: 500 }),
        centro("Manual de usuario", { size: 60, bold: true, color: "1E293B", after: 160 }),
        centro("Horisoft · Administración de propiedad horizontal", { size: 30, color: "3B82F6", after: 600 }),
        centro("Evidencia GA10-220501097-AA11-EV01", { size: 24, bold: true, after: 80 }),
        centro("Elabora el manual de usuario de acuerdo con las funcionalidades del software", { after: 80 }),
        centro("Tecnólogo en Análisis y Desarrollo de Software (ficha 3235904)", { after: 80 }),
        centro("Instructor: Miguel Andrés Arévalo Vela", { after: 400 }),
        centro(`Versión ${VERSION_UM} · ${FECHA_UM}`, { bold: true, after: 400 }),
        centro("Equipo de desarrollo", { size: 20, bold: true, color: "64748B", after: 80 }),
        ...EQUIPO.map(n => centro(n, { after: 30 })),
    ];
}
function paginaControl() {
    return [
        new Paragraph({ children: [new TextRun({ text: "Información del documento", bold: true, size: 30, color: "1E293B" })], pageBreakBefore: true, spacing: { after: 160 } }),
        tablaR(["Campo", "Detalle"], [
            ["Sistema", "Horisoft · Administración de propiedad horizontal"],
            ["Documento", "Manual de usuario"],
            ["Evidencia", "GA10-220501097-AA11-EV01 · Elabora el manual de usuario de acuerdo con las funcionalidades del software"],
            ["Programa", "Tecnólogo en Análisis y Desarrollo de Software (ficha 3235904) · SENA, Regional Quindío"],
            ["Instructor", "Miguel Andrés Arévalo Vela"],
            ["Versión vigente", `${VERSION_UM} · ${FECHA_UM}`],
            ["Autores", EQUIPO.join("\n")],
            ["Destinatarios", "Residentes, administrador y administrativo, vigilantes y proveedores de la copropiedad"],
        ], [24, 76], { primeraNegrita: true }),
        new Paragraph({ children: [new TextRun({ text: "Control de versiones", bold: true, size: 30, color: "1E293B" })], spacing: { before: 360, after: 160 }, keepNext: true }),
        tablaR(["Versión", "Fecha", "Autor", "Descripción del cambio"], [
            ["1.0", "10 de noviembre de 2026", "Equipo de desarrollo", "Versión inicial, entregada con la evidencia GA10-220501097-AA10-EV01."],
            ["1.1", "13 de noviembre de 2026", "Equipo de desarrollo", "Ajuste a la guía de la evidencia GA10-220501097-AA11-EV01: convenciones y alertas, procedimientos con objetivo y resultado esperado, capturas con referencias numeradas, requisitos, solución de problemas por síntoma y causa, y canales de soporte."],
            ["1.2", FECHA_UM, "Equipo de desarrollo", "Actualización funcional: visitas de la unidad para el residente (4.8), cobro masivo (5.9), corrección y anulación de cuentas (5.10), movimientos de inventario con documentos firmados (5.11), lector QR con cámara automática y motivos de rechazo (6.1 y 6.2), estados, glosario y solución de problemas. Las capturas del capítulo 6 corresponden a la versión anterior de la pantalla."],
        ], [10, 22, 20, 48]),
    ];
}
function contenidoUM(entradas, paginas) {
    return [
        new Paragraph({ children: [new TextRun({ text: "Contenido", bold: true, size: 30, color: "1E293B" })], pageBreakBefore: true, spacing: { after: 160 } }),
        ...entradas.map(e => new Paragraph({
            tabStops: [{ type: TabStopType.RIGHT, position: ANCHO_TABLA, leader: LeaderType.DOT }],
            children: [
                new TextRun({ text: e.titulo, size: e.nivel === 1 ? 21 : 20, bold: e.nivel === 1 }),
                new TextRun({ size: e.nivel === 1 ? 21 : 20, children: [new Tab(), String(paginas[e.titulo] ?? "0")] }),
            ],
            spacing: { before: e.nivel === 1 ? 70 : 0, after: 30 }, indent: { left: e.nivel === 1 ? 0 : 360 },
        })),
    ];
}

// ---------------------------------------------------------------- cuerpo del manual
function cuerpoUM() {
    const items = [];

    // ================= 1
    items.push(H1U("1. Introducción", { salto: true }));
    items.push(H2U("1.1 ¿Qué es Horisoft?"));
    items.push(pR("Horisoft es un sistema web para administrar una propiedad horizontal. Los residentes lo usan para consultar y reportar sus pagos, reservar zonas comunes, autorizar visitas con un código QR, radicar PQR y leer los comunicados de la administración. La administración lo usa para verificar pagos y reservas, publicar comunicados, controlar las visitas y mantener la información del conjunto."));
    items.push(H2U("1.2 Propósito y alcance de este manual"));
    items.push(pR("Este manual enseña, paso a paso, a usar Horisoft en las tareas más frecuentes de cada rol. Su propósito es que usted trabaje con seguridad, evite errores por mal uso y necesite menos ayuda del soporte técnico."));
    items.push(viñetaR("**Incluye:** el acceso al sistema, el uso del menú y los procedimientos del Residente, del Administrador y Administrativo y del Vigilante."));
    items.push(viñetaR("**No incluye:** la instalación y puesta en marcha del servidor ni el código del sistema; están en el Manual técnico de Horisoft."));
    items.push(pR("Las capturas se tomaron del sistema en funcionamiento con datos ficticios de demostración; los nombres, documentos y valores no corresponden a personas reales.", { run: { italics: true, color: "475569" } }));
    items.push(H2U("1.3 ¿A quién va dirigido?"));
    items.push(pR("El manual está organizado por rol. Busque el capítulo que corresponde al suyo:", { keepNext: true }));
    items.push(tablaR(["Rol", "¿Quién es?", "Qué hace con Horisoft", "Dónde leerlo"], [
        ["Residente", "Propietario o inquilino con una residencia activa.", "Ver cuentas y reportar pagos; reservar zonas; generar QR de visitas; radicar PQR; ver las visitas de su unidad; leer comunicados y avisos.", "Capítulo 4"],
        ["Administrador", "Responsable de la copropiedad.", "Todo lo del Administrativo, y además usuarios, parámetros, política de visitas e intentos de QR; corregir o anular cuentas de cobro; registrar ingresos y corregir ítems de inventario.", "Capítulo 5"],
        ["Administrativo", "Apoyo de la administración.", "Verificar pagos y reservas pagadas; gestionar cuentas y el cobro masivo; registrar salidas y retornos de inventario; gestionar residentes y zonas; publicar comunicados; validar QR.", "Capítulo 5"],
        ["Vigilante", "Personal de portería.", "Validar códigos QR, registrar ingreso y salida de visitantes y consultar comunicados.", "Capítulo 6"],
        ["Proveedor", "Empresa o persona contratada.", "Consultar los comunicados vigentes.", "Sección 4.7"],
    ], [18, 24, 42, 16], { primeraNegrita: true }));
    items.push(separador());
    items.push(pR("No se necesitan conocimientos técnicos: basta saber usar un navegador de internet y adjuntar un archivo (foto, captura o PDF)."));
    items.push(H2U("1.4 Cómo leer este manual: convenciones"));
    items.push(tablaR(["Convención", "Cómo se ve", "Ejemplo"], [
        ["Elementos de la pantalla (botones, menús, campos)", "Negrita", "Pulse **Guardar**."],
        ["Datos que usted escribe", "Cursiva", "En **Nombre del visitante** escriba __Carlos Ramírez__."],
        ["Pasos", "Numerados, cada uno con un verbo en imperativo", "1. Entre a **Reservas**."],
        ["Capturas de pantalla", "Título numerado y círculos rojos explicados en la leyenda inferior", "Figura 4.2, círculo 3: **Fecha del pago**."],
        ["Resultado esperado", "Recuadro verde al final de cada procedimiento", "Lo que debe ver cuando termina bien."],
    ], [30, 34, 36], { primeraNegrita: true }));
    items.push(separador());
    items.push(pR("Los recuadros de color le avisan de situaciones importantes:", { keepNext: true }));
    items.push(alerta("nota", "Información adicional útil que no es indispensable para completar el paso."));
    items.push(alerta("precaucion", "Situación que puede causar demoras o repetir un trámite si no se sigue la instrucción."));
    items.push(alerta("advertencia", "Reservada para acciones que no se pueden deshacer o que afectan a otras personas, como rechazar una reserva o registrar un pago."));
    items.push(H2U("1.5 Normas de referencia"));
    items.push(pR("Este manual se elaboró siguiendo las recomendaciones de estas normas para la documentación de usuario de software:", { keepNext: true }));
    items.push(viñetaR("**ISO/IEC/IEEE 26514** (diseño y desarrollo de documentación para usuarios): el manual se organiza por tareas y no solo por botones."));
    items.push(viñetaR("**IEEE 1063** (documentación de usuario de software): incluye portada con control de versiones, contenido, convenciones, procedimientos, solución de problemas y glosario."));
    items.push(viñetaR("**ISO 9241-11** (usabilidad): busca que cada persona complete su tarea con efectividad, eficiencia y satisfacción."));
    items.push(viñetaR("**ISO/IEC/IEEE 26515** (documentación en entornos ágiles): por eso el manual lleva control de versiones y se actualiza junto con el sistema."));

    // ================= 2
    items.push(H1U("2. Requisitos y acceso al sistema"));
    items.push(H2U("2.1 Requisitos de equipo y navegador"));
    items.push(tablaR(["Componente", "Requisito"], [
        ["Equipo", "Computador, tableta o celular."],
        ["Navegador", "Chrome, Edge o Firefox, en una versión actualizada."],
        ["Conexión", "Internet o la red del conjunto, según le indique la administración."],
        ["Acceso", "Correo electrónico y contraseña entregados por la administración."],
        ["Archivos para adjuntar", "Foto, captura o PDF (formatos JPG, PNG o PDF) de hasta 5 MB."],
        ["Cámara (solo para validar QR en portería)", "Cámara en el equipo y permiso del navegador. Funciona únicamente con conexión segura (HTTPS); si no es posible, el código se escribe a mano."],
        ["Aplicación Android (complementaria)", "Android 7.0 o superior. Incluye inicio de sesión, zonas y reservas; los demás módulos se usan desde el navegador."],
    ], [30, 70], { primeraNegrita: true }));
    items.push(separador());
    items.push(H2U("2.2 Instalación"));
    items.push(pR("Para usar Horisoft desde el navegador **no hay nada que instalar**: abra la dirección que le entregó la administración. La instalación y puesta en marcha del servidor las realiza el equipo técnico; sus prerrequisitos y pasos están en el Manual técnico de Horisoft."));
    items.push(H2U("2.3 Antes de empezar"));
    items.push(viñetaR("Tenga a mano su correo electrónico y su contraseña."));
    items.push(viñetaR("Si va a reportar un pago o a reservar una zona con costo, tenga listo el comprobante (foto, captura o PDF de hasta 5 MB)."));
    items.push(viñetaR("Si es vigilante y va a escanear códigos, abra Horisoft en un equipo con cámara."));

    // ================= 3
    items.push(H1U("3. La interfaz de Horisoft"));
    items.push(H2U("3.1 Iniciar sesión"));
    items.push(...procedimiento({
        objetivo: "Entrar a Horisoft con su usuario para ver las opciones de su rol.",
        prerreq: "Tener un usuario creado por la administración (correo electrónico y contraseña).",
        pasos: [
            "Abra la dirección de Horisoft que le entregó la administración.",
            `En **Correo electrónico**, escriba su correo (círculo 1 de la Figura ${F.login}).`,
            "En **Contraseña**, escriba su contraseña (círculo 2).",
            "Pulse **Ingresar** (círculo 3).",
        ],
        resultado: "El sistema lo lleva a la pantalla que corresponde a su rol, con su nombre y su rol en la parte superior.",
    }));
    items.push(...figA("login", "01_login", "Pantalla de inicio de sesión", [
        [1, "Correo electrónico", "Escriba aquí el correo que le entregó la administración."],
        [2, "Contraseña", "Escriba su contraseña personal."],
        [3, "Ingresar", "Envía los datos y abre su pantalla de inicio."],
    ], { maxW: 560 }));
    items.push(alerta("precaucion", "No comparta su contraseña ni la deje escrita a la vista. Cada persona debe ingresar con su propio usuario."));
    items.push(alerta("nota", "Si olvidó su contraseña o no puede ingresar, comuníquese con la administración: el Administrador puede gestionar los usuarios."));
    items.push(H2U("3.2 El menú principal y la pantalla de inicio"));
    items.push(pR("Al ingresar verá el menú con las opciones de su rol. El menú del Residente incluye Zonas comunes, Reservas, Mis cuentas y pagos, Seguridad, Cámaras, Vehículos, Mis visitas, Comunicados y Mis avisos. El Administrador y el Administrativo ven además las opciones de gestión (Residentes, Unidades, Cuentas de cobro, Pagos por verificar, Validar QR y otras)."));
    items.push(...figA("inicio", "33_residente_inicio", "Pantalla de inicio del Residente", [
        [1, "Menú principal", "Opciones disponibles para su rol; la opción en la que está aparece resaltada."],
        [2, "Su nombre y rol", "Confirma con qué usuario ingresó."],
        [3, "Cerrar sesión", "Termina su sesión."],
        [4, "Avisos de emergencia", "Recuadro rojo que aparece en todas las pantallas mientras haya una emergencia vigente."],
        [5, "Contador de Mis avisos", "Número de avisos que aún no ha leído."],
    ], { maxH: 480 }));
    items.push(alerta("precaucion", "Si hay un aviso de emergencia vigente, léalo con atención antes de continuar."));
    items.push(H2U("3.3 Cerrar sesión"));
    items.push(...procedimiento({
        objetivo: "Salir de Horisoft de forma segura.",
        prerreq: "Haber iniciado sesión.",
        pasos: [`Pulse **Cerrar sesión** en la esquina superior derecha (círculo 3 de la Figura ${F.inicio}).`],
        resultado: "El sistema cierra su sesión; para volver a entrar deberá escribir de nuevo su correo y su contraseña.",
    }));
    items.push(alerta("precaucion", "Cierre siempre la sesión cuando use un equipo compartido."));

    // ================= 4
    items.push(H1U("4. Guía del Residente", { salto: true }));
    items.push(pR("Las tareas de este capítulo las realiza el Residente (propietario o inquilino con una residencia activa)."));
    items.push(H2U("4.1 Consultar cuentas y pagos"));
    items.push(...procedimiento({
        objetivo: "Ver cuánto debe, cuánto ha pagado y cuándo vence cada cuenta.",
        prerreq: "Rol Residente con una residencia activa.",
        pasos: [
            "En el menú, pulse **Mis cuentas y pagos**.",
            `Revise cada cuenta: el concepto (círculo 1 de la Figura ${F.cuentas}), el valor, lo pagado y el saldo (círculo 2), y el vencimiento y el estado (círculo 3).`,
            "Al final de la página, en **Historial de reportes de pago**, consulte los pagos que ya reportó (círculo 5).",
        ],
        resultado: "Usted ve sus cuentas pendientes o vencidas con su saldo y el historial de sus reportes con su estado.",
    }));
    items.push(...figA("cuentas", "04_residente_mis_cuentas", "Mis cuentas y pagos", [
        [1, "Cuenta de cobro", "Concepto y unidad a la que corresponde."],
        [2, "Valor, pagado y saldo", "Cuánto cuesta la cuenta, cuánto se ha pagado y cuánto falta."],
        [3, "Vencimiento y estado", "Fecha límite de pago y si la cuenta está Pendiente, Vencida o Pagada."],
        [4, "Reportar pago", "Abre el formulario para informar un pago (sección 4.2)."],
        [5, "Historial de reportes de pago", "Pagos que usted ya reportó, con su estado."],
        [6, "Ver mi comprobante", "Abre el soporte que adjuntó."],
    ], { maxH: 480 }));
    items.push(H2U("4.2 Reportar un pago"));
    items.push(...procedimiento({
        objetivo: "Informar a la administración un pago ya realizado para que lo verifique y lo descuente de su cuenta.",
        prerreq: "Tener una cuenta de cobro pendiente o vencida y el comprobante del pago (desprendible o pantallazo de la aplicación bancaria; JPG, PNG o PDF de hasta 5 MB).",
        pasos: [
            "Realice el pago por el medio que le indique la administración y conserve el desprendible o tome un pantallazo de la aplicación bancaria.",
            `En **Mis cuentas y pagos**, busque la cuenta que pagó y pulse **Reportar pago** (círculo 1 de la Figura ${F.reportar}).`,
            "En **Valor reportado** escriba el valor pagado (círculo 2). No puede superar el saldo disponible que aparece debajo del campo.",
            "En **Fecha del pago** elija el día en que pagó (círculo 3).",
            "En **Método de pago** elija cómo pagó (círculo 4) y en **Referencia** escriba el número o código del pago (círculo 5).",
            "En **Comprobante** pulse el botón de archivo y elija su soporte (círculo 6).",
            "Pulse **Enviar para verificación** (círculo 7).",
        ],
        resultado: "La cuenta indica que ya existe un reporte por verificar y el reporte aparece en el historial con el estado «Por verificar». Puede abrir su soporte con **Ver mi comprobante**.",
    }));
    items.push(...figA("reportar", "05_residente_reportar_pago", "Formulario Reportar pago con el comprobante adjunto", [
        [1, "Reportar pago", "Despliega el formulario debajo de la cuenta."],
        [2, "Valor reportado", "Valor que pagó; no puede superar el saldo disponible."],
        [3, "Fecha del pago", "Día en que realizó el pago."],
        [4, "Método de pago", "Medio usado, por ejemplo Transferencia."],
        [5, "Referencia", "Número o código del pago o de la transferencia."],
        [6, "Comprobante", "Soporte del pago: JPG, PNG o PDF de hasta 5 MB."],
        [7, "Enviar para verificación", "Envía el reporte a la administración."],
    ], { maxH: 450 }));
    items.push(alerta("precaucion", "El comprobante debe ser legible y coincidir con el valor y la fecha que escribió; de lo contrario la administración lo rechazará y tendrá que reportar de nuevo."));
    items.push(...fig("porVerificar", "06_residente_pago_por_verificar", "Reporte enviado: queda en estado Por verificar", { maxH: 400 }));
    items.push(H2U("4.3 Revisar el resultado en Mis avisos"));
    items.push(...procedimiento({
        objetivo: "Saber si la administración aprobó o rechazó su pago y por qué.",
        prerreq: "Haber enviado un reporte de pago.",
        pasos: [
            "Revise el contador junto a **Mis avisos** en el menú: indica cuántos avisos tiene sin leer.",
            "Pulse **Mis avisos** y abra el aviso de su pago.",
            "Si el pago fue rechazado, lea el motivo, consiga un comprobante legible y repita el procedimiento de la sección 4.2.",
            "Pulse **Marcar como leído** cuando termine.",
        ],
        resultado: "Usted conoce el resultado de la verificación; si el pago fue aprobado, el saldo de la cuenta se descontó.",
    }));
    items.push(...fig("avisos", "10_residente_mis_avisos", "Mis avisos: pago aprobado", { maxH: 360 }));
    items.push(H2U("4.4 Reservar una zona común"));
    items.push(...procedimiento({
        objetivo: "Apartar una zona común (por ejemplo, el salón social) en una fecha y un horario.",
        prerreq: "Tener una residencia activa y, si la zona tiene costo, el comprobante del pago (JPG, PNG o PDF de hasta 5 MB).",
        pasos: [
            "Entre a **Reservas** y pulse **Nueva reserva**.",
            `Elija la **Zona común** (círculo 1 de la Figura ${F.reserva}) y su **Residencia** (círculo 2).`,
            "Elija la **Fecha** y las horas en **Hora de inicio** y **Hora de fin** (círculos 3 a 5).",
            "Si lo desea, escriba una nota en **Observaciones** (círculo 6).",
            "Si la zona tiene costo, en **Comprobante de pago** adjunte el soporte (círculo 7).",
            "Revise el recuadro de disponibilidad (círculo 8): indica si el horario está libre y se actualiza solo cada 12 segundos.",
            "Pulse **Guardar** (círculo 9).",
        ],
        resultado: "La reserva aparece en su lista y el horario queda apartado de inmediato: nadie más puede reservarlo. Está «Pendiente» hasta que la administración verifique el comprobante, si la zona tiene costo.",
    }));
    items.push(...figA("reserva", "11_residente_reserva_con_comprobante", "Nueva reserva de una zona con costo", [
        [1, "Zona común", "Zona que desea reservar."],
        [2, "Residencia", "Unidad a nombre de la cual reserva."],
        [3, "Fecha", "Día de la reserva."],
        [4, "Hora de inicio", "Hora en que empieza el uso."],
        [5, "Hora de fin", "Hora en que termina el uso."],
        [6, "Observaciones", "Nota opcional para la administración, por ejemplo el motivo del evento."],
        [7, "Comprobante de pago", "Soporte del pago; obligatorio si la zona tiene costo."],
        [8, "Disponibilidad", "Indica si el horario elegido está libre; se actualiza cada 12 segundos."],
        [9, "Guardar", "Crea la reserva. **Cancelar** descarta el formulario."],
    ], { maxH: 540 }));
    items.push(alerta("precaucion", "Las zonas con costo requieren el comprobante de pago al reservar."));
    items.push(pR("Cuando la administración verifica su comprobante, la reserva pasa a «Confirmada» y usted recibe un aviso; si lo rechaza, el horario se libera. Puede cancelar una reserva propia con **Cancelar** desde la lista."));
    items.push(...fig("reservasLista", "12_residente_reservas_lista", "Lista de reservas: reserva pendiente de verificación del pago", { maxH: 360 }));
    items.push(H2U("4.5 Generar un código QR para una visita"));
    items.push(...procedimiento({
        objetivo: "Autorizar el ingreso de una visita sin llamar a la portería, con un código de un solo uso.",
        prerreq: "Tener una residencia activa y generar el código dentro del horario que definió la administración.",
        pasos: [
            "Entre a **Mis visitas**.",
            `Elija su **Residencia** (círculo 1 de la Figura ${F.qr}) y escriba el **Nombre del visitante** (círculo 2) y su **Documento** (círculo 3).`,
            "Si la visita llega en vehículo, escriba la **Placa del vehículo** (círculo 4); es opcional.",
            "Indique desde cuándo (**Válido desde**, círculo 5) y hasta cuándo (**Válido hasta**, círculo 6) sirve el código. Puede dejar **Válido desde** en la hora actual para que el código sirva de inmediato; si pone una hora futura, el vigilante lo rechazará hasta que llegue esa hora.",
            "Pulse **Generar código QR** (círculo 7).",
            "En **Historial de autorizaciones** revise el estado del código (círculo 8). Descargue la imagen con **Descargar QR** (círculo 9) o envíela a su visitante con **Compartir QR** (círculo 10).",
        ],
        resultado: "El código aparece en el historial con el estado «Activa». Su visita lo presenta en la portería y el vigilante lo valida (capítulo 6).",
    }));
    items.push(...figA("qr", "17_residente_generar_qr", "Formulario para generar un código QR y su historial", [
        [1, "Residencia", "Unidad que visitará la persona."],
        [2, "Nombre del visitante", "Nombre de quien ingresará."],
        [3, "Documento", "Documento de identidad del visitante."],
        [4, "Placa del vehículo", "Opcional; solo si llega en vehículo."],
        [5, "Válido desde", "Fecha y hora desde la cual sirve el código; déjela en la hora actual para usarlo ya."],
        [6, "Válido hasta", "Fecha y hora en que el código deja de servir."],
        [7, "Generar código QR", "Crea el código y lo agrega al historial."],
        [8, "Estado del código", "Activa, Usada, Vencida o Cancelada."],
        [9, "Descargar QR", "Guarda la imagen del código en su equipo."],
        [10, "Compartir QR", "Permite enviar el código a su visita."],
        [11, "Cancelar", "Anula un código que ya no necesita."],
    ], { maxH: 640 }));
    items.push(alerta("precaucion", "Solo puede generar códigos dentro del horario que definió la administración. Si el sistema no se lo permite, es posible que esté fuera del horario o que su unidad ya tenga el máximo de códigos activos: cancele uno que no use o intente dentro del horario."));
    items.push(alerta("advertencia", "Cada código sirve una sola vez. Un código cancelado, usado o vencido no autoriza el ingreso; genere uno nuevo para otra visita."));
    items.push(H2U("4.6 Radicar una PQR"));
    items.push(pR("Una PQR es una petición, queja, reclamo o sugerencia dirigida a la administración."));
    items.push(...procedimiento({
        objetivo: "Enviar a la administración una petición, queja, reclamo o sugerencia.",
        prerreq: "Tener una residencia activa.",
        pasos: [
            "Entre a **PQR** (o use **Nueva PQR**).",
            "Elija su **Residencia** y el **Tipo**.",
            "Escriba un **Asunto** breve y describa la situación en **Descripción**.",
            "Pulse **Guardar**.",
        ],
        resultado: "La PQR queda registrada; la administración la verá en su lista y la gestionará.",
    }));
    items.push(...fig("pqr", "24_residente_pqr_nueva", "Formulario Nueva PQR", { maxH: 480 }));
    items.push(H2U("4.7 Consultar comunicados"));
    items.push(...procedimiento({
        objetivo: "Leer los avisos de la administración: juntas, jornadas de limpieza, fumigación, emergencias y otros.",
        prerreq: "Haber iniciado sesión con cualquier rol (Residente, Vigilante, Proveedor, Administrativo o Administrador).",
        pasos: [
            "En el menú, pulse **Comunicados**.",
            "Lea cada comunicado: indica su tipo y hasta cuándo está vigente.",
        ],
        resultado: "Usted ve los comunicados vigentes; los de tipo «Emergencia» se muestran en rojo.",
    }));
    items.push(...fig("comunicados", "15_residente_comunicados", "Lista de comunicados con una emergencia vigente", { maxH: 460 }));
    items.push(pR("Si intenta abrir una opción que no corresponde a su rol, el sistema muestra «Acceso denegado»; use el botón del mensaje para volver a su perfil."));
    items.push(...fig("denegado", "32_acceso_denegado", "Mensaje de acceso denegado", { maxW: 520, maxH: 320 }));

    // ================= 5
    items.push(H2U("4.8 Ver las visitas de mi unidad"));
    items.push(...procedimiento({
        objetivo: "Consultar quién ha visitado su unidad, sin ver datos de visitantes de otras unidades.",
        prerreq: "Tener una residencia activa.",
        pasos: [
            "Entre a **Seguridad** en el menú principal.",
            "Revise la lista **Visitas de mi unidad**: nombre, documento, fecha de ingreso y salida de cada visitante registrado en su unidad.",
            "Si no ve visitas, su unidad todavía no tiene ninguna registrada.",
        ],
        resultado: "Solo aparecen las visitas de la unidad (o unidades) donde usted tiene una residencia activa; los datos de otras unidades no se muestran.",
    }));
    items.push(alerta("precaucion", "Por privacidad, ningún residente puede ver los nombres ni los documentos de los visitantes de otras unidades. La lista completa solo la ven la administración y la portería."));

    items.push(H1U("5. Guía del Administrador y del Administrativo", { salto: true }));
    items.push(pR("Las tareas siguientes las realizan el Administrador y el Administrativo, salvo las marcadas como exclusivas del Administrador. Las capturas corresponden a la sesión del Administrador; el Administrativo ve las mismas pantallas sin las opciones exclusivas."));
    items.push(H2U("5.1 Panel administrativo"));
    items.push(...procedimiento({
        objetivo: "Ver de un vistazo lo que necesita atención.",
        prerreq: "Rol Administrador o Administrativo.",
        pasos: [
            "En el menú, pulse **Panel**.",
            "Revise las tarjetas: cuentas pendientes, PQR abiertas, reservas de hoy, inventario bajo el mínimo, reservas por verificar y pagos por verificar, además de los comunicados recientes.",
            "Pulse el enlace de una tarjeta para ir directo a su lista.",
        ],
        resultado: "Usted identifica los pendientes del día y llega a cada lista con un clic.",
    }));
    items.push(...fig("panel", "02_panel_administrativo", "Panel administrativo", { maxW: 620, maxH: 480 }));
    items.push(H2U("5.2 Crear y gestionar cuentas de cobro"));
    items.push(...procedimiento({
        objetivo: "Registrar lo que debe pagar una residencia y mantener su estado al día.",
        prerreq: "Rol Administrador o Administrativo.",
        pasos: [
            "Entre a **Cuentas de cobro** y pulse **Nueva cuenta**.",
            "Elija la residencia y escriba el concepto, el valor y la fecha de vencimiento.",
            "Pulse **Guardar**.",
        ],
        resultado: "El residente ve la cuenta en **Mis cuentas y pagos**.",
    }));
    items.push(...fig("cuentaNueva", "03_admin_cuenta_nueva", "Formulario Nueva cuenta de cobro", { maxW: 600, maxH: 380 }));
    items.push(pR("En la lista de cuentas, cada fila tiene estas acciones:", { keepNext: true }));
    items.push(viñetaR("**Marcar como pagada:** registra un pago por el saldo restante. Debe elegir el método (incluye «Ajuste administrativo») y escribir una nota obligatoria."));
    items.push(viñetaR("**Marcar vencida:** cambia el estado cuando pasó la fecha de vencimiento."));
    items.push(viñetaR("**Reabrir:** devuelve una cuenta a pendiente cuando corresponde."));
    items.push(alerta("advertencia", "**Marcar como pagada** registra un pago por el saldo restante. Cada acción pide confirmación y queda registrada en la auditoría."));
    items.push(...fig("cuentasLista", "08_admin_cuentas_de_cobro", "Lista de cuentas de cobro con sus acciones", { maxW: 620, maxH: 400 }));
    items.push(H2U("5.3 Verificar pagos reportados"));
    items.push(...procedimiento({
        objetivo: "Aprobar o rechazar los pagos que reportan los residentes.",
        prerreq: "Rol Administrador o Administrativo y al menos un reporte en estado «Por verificar».",
        pasos: [
            `Entre a **Pagos por verificar**. Con el filtro **Estado** y **Filtrar** (círculo 1 de la Figura ${F.pagosVerificar}) puede ver también los reportes aprobados o rechazados. Cada reporte muestra la unidad, el residente, la fecha, el método y la referencia (círculo 2).`,
            "Pulse **Ver comprobante** (círculo 3) y compare el valor y la fecha con el soporte.",
            "Si es correcto, pulse **Aprobar** (círculo 4): el sistema registra el pago, descuenta el saldo y avisa al residente.",
            "Si no es correcto, escriba el **Motivo obligatorio del rechazo** (círculo 5) y pulse **Rechazar** (círculo 6); el residente recibe el aviso con el motivo.",
        ],
        resultado: "El reporte pasa a «Aprobado» o «Rechazado» y el residente recibe un aviso en **Mis avisos**.",
    }));
    items.push(...figA("pagosVerificar", "07_admin_pagos_por_verificar", "Bandeja Pagos por verificar", [
        [1, "Filtro de estado", "Elija el estado que quiere ver y pulse **Filtrar**."],
        [2, "Datos del reporte", "Unidad, residente, fecha del pago, método y referencia."],
        [3, "Ver comprobante", "Abre el soporte que adjuntó el residente."],
        [4, "Aprobar", "Registra el pago y descuenta el saldo."],
        [5, "Motivo obligatorio del rechazo", "Escriba aquí por qué rechaza el pago."],
        [6, "Rechazar", "Rechaza el reporte y avisa al residente con el motivo."],
    ], { maxH: 440 }));
    items.push(alerta("advertencia", "Apruebe solo después de comparar el valor y la fecha con el comprobante: al aprobar, el sistema descuenta el saldo de la cuenta."));
    items.push(...fig("pagoAprobado", "09_admin_pago_aprobado", "Reporte aprobado", { maxW: 620, maxH: 360 }));
    items.push(H2U("5.4 Verificar reservas pagadas"));
    items.push(...procedimiento({
        objetivo: "Confirmar o rechazar las reservas de zonas con costo según su comprobante.",
        prerreq: "Rol Administrador o Administrativo y reservas con comprobante pendientes de verificar.",
        pasos: [
            "Entre a **Reservas por verificar**: aparecen las reservas de zonas con costo que tienen comprobante.",
            "Abra el soporte con **Ver comprobante**.",
            "Para confirmar la reserva, elija **Verificar**.",
            "Para rechazarla, escriba el motivo y pulse **Rechazar y liberar horario**.",
        ],
        resultado: "La reserva pasa a «Confirmada» y el residente recibe un aviso, o queda rechazada y el horario vuelve a estar libre.",
    }));
    items.push(alerta("advertencia", "Al rechazar, el horario vuelve a quedar disponible de inmediato para los demás residentes."));
    items.push(...fig("reservasVerificar", "13_admin_reservas_por_verificar", "Bandeja Reservas por verificar", { maxW: 620, maxH: 400 }));
    items.push(H2U("5.5 Publicar un comunicado"));
    items.push(...procedimiento({
        objetivo: "Informar a los residentes de juntas, jornadas de limpieza, fumigación, emergencias u otros avisos.",
        prerreq: "Rol Administrador o Administrativo.",
        pasos: [
            "Entre a **Comunicados** y pulse **Nuevo comunicado**.",
            `Escriba el **Título** (círculo 1 de la Figura ${F.comunicadoNuevo}) y el **Contenido** (círculo 2).`,
            "Elija el **Tipo** (círculo 3): junta o reunión, jornada de limpieza, fumigación, emergencia u otro. Si es un evento, indique la **Fecha y hora del evento** (círculo 4).",
            "Indique hasta cuándo es vigente en **Vigente hasta** (círculo 5), a quién va dirigido en **Dirigido a** (círculo 6) y la **Propiedad horizontal** (círculo 7).",
            "Pulse **Guardar** (círculo 8).",
        ],
        resultado: "El comunicado se publica de inmediato; los de tipo «Emergencia» se muestran en rojo en todas las pantallas. Desde la lista puede editarlos o archivarlos cuando dejen de ser necesarios.",
    }));
    items.push(...figA("comunicadoNuevo", "14_admin_comunicado_nuevo", "Formulario Nuevo comunicado", [
        [1, "Título", "Encabezado del comunicado."],
        [2, "Contenido", "Mensaje completo para los destinatarios."],
        [3, "Tipo", "Junta o reunión, jornada de limpieza, fumigación, emergencia u otro."],
        [4, "Fecha y hora del evento", "Para juntas y otros eventos con fecha."],
        [5, "Vigente hasta", "Fecha hasta la cual se muestra el comunicado."],
        [6, "Dirigido a", "A quién va dirigido, por ejemplo Todos."],
        [7, "Propiedad horizontal", "Conjunto o edificio al que se publica."],
        [8, "Guardar", "Publica el comunicado."],
    ], { maxH: 520 }));
    items.push(H2U("5.6 Definir la política de visitas"));
    items.push(...procedimiento({
        objetivo: "Definir cuándo y cuántos códigos QR pueden generar los residentes.",
        prerreq: "Rol Administrador (función exclusiva).",
        pasos: [
            "Entre a **Política de visitas**.",
            "Defina desde y hasta qué hora del día se pueden generar códigos.",
            "Defina el máximo de códigos activos por unidad.",
            "Defina la antelación máxima (en horas) con la que se puede generar un código y la duración máxima de cada uno.",
            "Guarde los cambios.",
        ],
        resultado: "Los residentes solo pueden generar códigos QR dentro de estas reglas.",
    }));
    items.push(...fig("politica", "16_admin_politica_visitas", "Política de visitas", { maxW: 600, maxH: 520 }));
    items.push(H2U("5.7 Trazabilidad de códigos QR y visitantes"));
    items.push(...procedimiento({
        objetivo: "Consultar quién validó cada código y quiénes ingresaron al conjunto.",
        prerreq: "Rol Administrador (para **Intentos QR**) o Administrativo.",
        pasos: [
            "Entre a **Intentos QR** para ver cada validación, válida o rechazada, con la fecha, el usuario que la hizo y el resultado (válido, ya usado, fuera de vigencia, cancelado u otra copropiedad).",
            "Entre a **Visitantes** para ver el registro de quienes ingresaron, su origen (QR o manual), quién los validó y la hora.",
        ],
        resultado: "Usted puede revisar cada ingreso y cada intento rechazado.",
    }));
    items.push(...fig("intentos", "22_admin_intentos_qr", "Trazabilidad de códigos QR", { maxW: 620, maxH: 360 }));
    items.push(...fig("visitantes", "23_visitantes_registro", "Registro de visitantes con origen QR", { maxW: 620, maxH: 360 }));
    items.push(H2U("5.8 PQR y otras opciones de gestión"));
    items.push(pR("En **PQR** se ven las solicitudes de los residentes con su tipo y estado; ábralas para consultarlas, responderlas y gestionarlas."));
    items.push(...fig("pqrLista", "25_admin_pqr_lista", "Lista de PQR", { maxW: 600, maxH: 320 }));
    items.push(tablaR(["Opción", "Para qué sirve", "Quién la usa"], [
        ["Residentes · Unidades · Residencias", "Registrar personas, unidades y la relación entre ambas.", "Administrador y Administrativo"],
        ["Zonas comunes", "Crear zonas, definir costo y estado (Disponible o En mantenimiento).", "Administrador y Administrativo"],
        ["Documentos", "Subir y descargar documentos privados (PDF).", "Administrador y Administrativo"],
        ["Inventario · Proveedores", "Controlar elementos y mantener el directorio de proveedores.", "Administrador y Administrativo"],
        ["Cámaras · Vehículos · Vigilantes", "Consultar o gestionar la información de seguridad.", "Según permisos de cada rol"],
        ["Parámetros", "Configurar parámetros de la copropiedad.", "Administrador"],
        ["Usuarios", "Crear usuarios y asignar roles.", "Administrador"],
    ], [28, 46, 26], { primeraNegrita: true }));
    items.push(separador());
    items.push(...fig("residentes", "26_residentes_personas", "Lista de residentes", { maxW: 600, maxH: 320 }));
    items.push(...fig("zonas", "27_zonas_comunes", "Zonas comunes con costo y estado", { maxW: 600, maxH: 320 }));

    // ================= 6
    items.push(H2U("5.9 Cobro masivo de la cuota de administración"));
    items.push(...procedimiento({
        objetivo: "Generar de una sola vez la cuota de administración de todas las unidades, en lugar de crear las cuentas una por una.",
        prerreq: "Rol Administrador o Administrativo y unidades con una residencia activa.",
        pasos: [
            "Entre a **Cuentas de cobro** y pulse **Cobro masivo**.",
            "Elija la **Copropiedad**, escriba el **Concepto** (por ejemplo, «Cuota de administración noviembre»), el **Valor por unidad** y la **Fecha de vencimiento**.",
            "Marque la casilla de confirmación y pulse **Generar cuentas de cobro**.",
            "Lea el resultado: cuántas cuentas se crearon, cuántas unidades se omitieron por tener ya esa misma cuenta y cuántas no tienen residente activo.",
        ],
        resultado: "Cada unidad con residente activo recibe una cuenta Pendiente, a nombre del propietario (o, si no hay, del arrendatario o del familiar). Repetir la operación no duplica cuentas.",
    }));
    items.push(alerta("advertencia", "Para una cuota diferencial a una unidad concreta use **Nueva cuenta individual** con otro concepto, o pida al Administrador que corrija la cuenta ya generada. El sistema no permite dos cuentas activas de la misma unidad con el mismo concepto y vencimiento."));

    items.push(H2U("5.10 Corregir o anular una cuenta de cobro (solo Administrador)"));
    items.push(...procedimiento({
        objetivo: "Corregir una cuenta con datos errados o anular una cuenta duplicada, por ejemplo cuando se generó por cobro masivo y también de forma manual.",
        prerreq: "Rol Administrador. La cuenta debe estar activa y, para anularla, no tener pagos registrados ni un reporte de pago por verificar.",
        pasos: [
            "Entre a **Cuentas de cobro** y busque la cuenta en la lista.",
            "Pulse **Corregir** para cambiar el concepto, el valor o el vencimiento, o **Anular** para dar de baja una cuenta duplicada.",
            "Escriba la **Observación obligatoria** (de 10 a 500 caracteres) explicando qué se corrige y por qué.",
            "Pulse **Guardar corrección** o **Anular cuenta**. Para consultar los cambios pulse **Historial** en la fila de la cuenta.",
        ],
        resultado: "La cuenta queda corregida o anulada (la cuenta anulada no se borra y aparece como «Anulada»), el historial guarda el estado anterior, el nuevo, quién lo hizo y la observación, y el residente recibe un aviso en Mis avisos.",
    }));
    items.push(alerta("advertencia", "Solo el Administrador puede corregir o anular cuentas; el Administrativo solo consulta el historial. Una cuenta anulada ya no se puede pagar, editar ni reabrir, y el residente deja de verla en su lista."));

    items.push(H2U("5.11 Inventario: salidas, retornos y documentos firmados"));
    items.push(...procedimiento({
        objetivo: "Registrar la salida de elementos del inventario hacia otra ubicación (por ejemplo, sillas para un evento en un salón), imprimir el documento para firma y registrar su retorno.",
        prerreq: "Rol Administrador o Administrativo y un ítem con unidades disponibles.",
        pasos: [
            "Entre a **Inventario** en el menú y pulse **Salida** en el ítem.",
            "Indique la **Cantidad**, la **Ubicación de destino**, el **Motivo o evento** y la **Persona que recibe**, y pulse **Registrar salida**.",
            "En la pantalla del movimiento pulse **Ver / imprimir documento para firma**, imprima o guarde el PDF y hágalo firmar por quien entrega y quien recibe.",
            "Suba el archivo firmado (JPG, PNG o PDF, máx. 5 MB) en **Documento firmado**.",
            "Cuando los elementos regresen, abra la salida desde **Movimientos y documentos** y pulse **Registrar retorno**; indique la cantidad (total o parcial) y quién entrega.",
            "Imprima el documento de entrada, hágalo firmar y adjunte el archivo firmado.",
        ],
        resultado: "La cantidad disponible baja con la salida y sube con el retorno; la lista muestra cuántas unidades están fuera y el historial conserva cada movimiento con su documento.",
    }));
    items.push(alerta("precaucion", "El Administrador, además, registra **ingresos** (compras o reposiciones) y **corrige** ítems: si cambia la cantidad debe escribir el motivo y queda un ajuste en el historial. El Administrativo no puede corregir ítems ni registrar ingresos."));
    items.push(alerta("advertencia", "El sistema no permite sacar más unidades de las disponibles, enviar los elementos a la misma ubicación de origen ni devolver más unidades de las pendientes de una salida."));

    items.push(H1U("6. Guía del Vigilante", { salto: true }));
    items.push(pR("El Vigilante (y también el Administrativo y el Administrador) valida los códigos QR de las visitas en la portería."));
    items.push(H2U("6.1 Validar un código QR de visita"));
    items.push(...procedimiento({
        objetivo: "Autorizar el ingreso de una visita en la portería verificando su código.",
        prerreq: "Rol Vigilante, Administrativo o Administrador, y el código del visitante (imagen QR o texto).",
        pasos: [
            "Entre a **Validar QR**.",
            `Elija la **Copropiedad** (círculo 2 de la Figura ${F.validar}).`,
            "La cámara del dispositivo se abre sola al entrar (círculo 1). Acepte el permiso del navegador si lo pide y apunte al código QR; al leerlo, la cámara se detiene y el código queda escrito en **Código del QR** (círculo 3). Si no se abre, pulse **Abrir cámara**; si el equipo tiene más de una, use **Cambiar cámara**. Si no puede usar la cámara, escriba el código a mano.",
            "Pulse **Validar y registrar ingreso** (círculo 4).",
            `Si el código es válido, el sistema muestra «Ingreso autorizado» con el nombre, el documento y la unidad que visita, y registra al visitante (Figura ${F.valido}).`,
            `Si el código no es válido, muestra el motivo exacto (por ejemplo, «ya usado» o «aún no está vigente», con la ventana de vigencia) y el intento queda registrado (Figura ${F.usado}). No autorice el ingreso.`,
        ],
        resultado: "El ingreso queda registrado con origen QR, o el intento rechazado queda anotado en la trazabilidad.",
    }));
    items.push(...figA("validar", "19_vigilante_validar_qr", "Pantalla Validar QR con el código escrito", [
        [1, "Cámara", "Se abre sola al entrar y lee el código; si no abre, aparece el botón Abrir cámara (esta captura muestra el botón de permisos de la versión anterior)."],
        [2, "Copropiedad", "Conjunto en el que se valida la visita."],
        [3, "Código del QR", "Escriba o pegue aquí el código si no puede usar la cámara."],
        [4, "Validar y registrar ingreso", "Comprueba el código y registra al visitante si es válido."],
    ], { maxH: 440 }));
    items.push(...fig("valido", "20_vigilante_qr_valido", "Código válido: ingreso autorizado", { maxH: 440 }));
    items.push(...fig("usado", "21_vigilante_qr_ya_usado", "Segundo intento con el mismo código: rechazado", { maxH: 440 }));
    items.push(alerta("advertencia", "Cada código sirve una sola vez. Un código usado, vencido, cancelado o de otra copropiedad nunca autoriza el ingreso."));
    items.push(alerta("precaucion", "La cámara solo funciona con una conexión segura (HTTPS); si no abre, escriba el código manualmente."));

    // ================= 7
    items.push(H2U("6.2 Qué hacer cuando un código es rechazado"));
    items.push(pR("Cuando el sistema rechaza un código, el mensaje indica el motivo exacto. Estos son los más frecuentes y qué hacer:", { keepNext: true }));
    items.push(tablaR(["Motivo que muestra", "Qué significa", "Qué hacer"], [
        ["No encontrado", "El texto leído no corresponde a ninguna autorización.", "Pida al residente que muestre el QR con estado Activa desde **Mis visitas** y vuelva a escanear; si falla, escriba el código a mano."],
        ["Aún no está vigente", "El residente puso una hora de inicio futura; el mensaje indica desde cuándo es válido.", "Espere a esa hora o pida al residente que genere otro código con la hora actual."],
        ["Vencido", "Ya pasó la hora final de la vigencia.", "No autorice el ingreso; el residente debe generar un código nuevo."],
        ["Ya usado", "El código ya permitió un ingreso.", "No autorice el ingreso con ese código."],
        ["Cancelado", "El residente lo canceló.", "No autorice el ingreso."],
        ["Otra copropiedad", "El código pertenece a otro conjunto.", "Verifique que eligió la copropiedad correcta."],
    ], [22, 38, 40], { primeraNegrita: true }));
    items.push(separador());

    items.push(H1U("7. Estados y mensajes"));
    items.push(pR("Estos son los estados que verá en pantalla y lo que significa cada uno:", { keepNext: true }));
    items.push(tablaR(["Elemento", "Estado", "Qué significa"], [
        ["Reporte de pago", "Por verificar", "Enviado; espera la revisión de la administración."],
        ["Reporte de pago", "Aprobado", "Se registró el pago y se descontó del saldo."],
        ["Reporte de pago", "Rechazado", "No fue aceptado; lea el motivo y reporte de nuevo."],
        ["Cuenta de cobro", "Pendiente · Vencida · Pagada", "Con saldo por pagar · pasó la fecha de vencimiento · saldo en cero."],
        ["Reserva", "Pendiente", "Horario apartado; falta verificar el comprobante si la zona tiene costo."],
        ["Reserva", "Confirmada · Cancelada", "Aprobada por la administración · anulada y con el horario liberado."],
        ["Código QR", "Activa · Usada · Vencida · Cancelada", "Disponible · ya permitió un ingreso · pasó su vigencia · anulada por el residente."],
        ["Comunicado", "Publicado · Archivado", "Visible para los destinatarios · retirado de la lista vigente."],
        ["PQR", "Abierta · En proceso · Cerrada", "Recibida · en gestión · finalizada."],
        ["Cuenta de cobro", "Anulada", "Dada de baja por el Administrador con una observación; no se paga ni se muestra al residente."],
        ["Movimiento de inventario", "Salida · Retorno · Ingreso · Ajuste", "Sale de la ubicación inicial · regresa a ella · suma unidades nuevas · corrección de cantidad con motivo."],
        ["Documento de movimiento", "Firmado · Sin firma", "Tiene el archivo firmado adjunto · falta adjuntarlo."],
    ], [22, 30, 48], { primeraNegrita: true }));
    items.push(separador());

    // ================= 8
    items.push(H1U("8. Solución de problemas"));
    items.push(pR("Si algo no funciona como espera, busque su síntoma en esta tabla: cada fila indica la causa más probable y qué hacer.", { keepNext: true }));
    items.push(tablaR(["Código", "Síntoma", "Causa probable", "Acción correctiva"], [
        ["P-01", "No puedo iniciar sesión.", "El correo o la contraseña tienen un error de escritura (por ejemplo, Bloq Mayús activado) o el usuario no está creado.", "Revise que el correo y la contraseña estén bien escritos. Si persiste, pida a la administración que revise su usuario."],
        ["P-02", "Veo «Acceso denegado».", "La opción no corresponde a su rol.", "Vuelva a su perfil con el botón del mensaje. Si necesita esa opción, pida a la administración que revise su rol."],
        ["P-03", "No puedo reportar un pago.", "El valor supera el saldo, falta el comprobante, el archivo no es JPG, PNG o PDF o pesa más de 5 MB, o ya existe un reporte por verificar.", "Corrija el dato indicado, adjunte un comprobante válido o espere la revisión del reporte anterior."],
        ["P-04", "Mi comprobante fue rechazado.", "El soporte era ilegible o no coincide con el valor o la fecha reportados.", "Lea el motivo en **Mis avisos** o en **Mis cuentas y pagos**, adjunte un comprobante legible y reporte de nuevo."],
        ["P-05", "No puedo generar un QR de visita.", "Está fuera del horario permitido, la fecha de inicio es de hace más de 5 minutos o su unidad llegó al máximo de códigos activos.", "Cancele un código que no use o intente dentro del horario, con la fecha de inicio vigente."],
        ["P-06", "La reserva dice que el horario está ocupado.", "Otro residente ya apartó ese horario.", "Elija otra fecha u hora."],
        ["P-07", "No me deja guardar la reserva de una zona con costo.", "Falta el comprobante de pago.", "Adjunte el comprobante en **Comprobante de pago** y pulse **Guardar**."],
        ["P-08", "La cámara no abre al validar un QR.", "El navegador no tiene permiso para usar la cámara o la conexión no es segura (HTTPS).", "Permita el uso de la cámara en el navegador y use una dirección segura. Si no es posible, escriba el código manualmente."],
        ["P-09", "El sistema rechaza un QR («ya usado» o «fuera de vigencia»).", "El código ya permitió un ingreso, venció, fue cancelado, aún no empieza su vigencia o no existe; el mensaje indica el motivo y, si aplica, desde cuándo es válido.", "No autorice el ingreso con ese código. El residente debe generar uno nuevo."],
        ["P-10", "No veo el menú completo o la pantalla no está actualizada.", "El navegador conserva una versión anterior de la página.", "Actualice la página con Ctrl + F5."],
        ["P-11", "El cobro masivo o una cuenta nueva dice que ya existe una cuenta.", "La unidad ya tiene una cuenta activa con el mismo concepto y vencimiento.", "No la cree otra vez. Si necesita otro valor, use otro concepto o pida al Administrador que corrija o anule la cuenta existente."],
        ["P-12", "No veo los botones Corregir ni Anular en una cuenta.", "Solo el Administrador puede corregir o anular cuentas; el Administrativo solo ve el historial.", "Pida al Administrador que haga la corrección."],
        ["P-13", "El inventario no me deja registrar la salida o el retorno.", "Pide más unidades de las disponibles, el destino es igual al origen o el retorno supera lo pendiente de la salida.", "Corrija la cantidad o el destino según el mensaje; consulte el saldo pendiente en Movimientos y documentos."],
    ], [10, 21, 31, 38], { tam: 18 }));
    items.push(separador());

    // ================= 9
    items.push(H1U("9. Preguntas frecuentes"));
    [
        ["¿Qué hago si olvidé mi contraseña?", "Comuníquese con la administración: el Administrador puede gestionar los usuarios."],
        ["¿Cuánto tarda en verificarse mi pago?", "Depende de la administración; el sistema le avisa en **Mis avisos** cuando lo aprueba o rechaza."],
        ["¿Puedo reservar sin comprobante una zona con costo?", "No. Las zonas con costo requieren el comprobante de pago al reservar."],
        ["¿Mi visita puede usar el mismo QR dos veces?", "No. Cada código sirve una sola vez; genere uno nuevo para otra visita."],
        ["¿Quién ve mis comprobantes?", "Solo usted y la administración de su copropiedad; los archivos no tienen una dirección pública."],
        ["¿Puedo usar Horisoft desde el celular?", "Sí, desde el navegador. La aplicación Android incluye inicio de sesión, zonas y reservas; los demás módulos se usan desde el navegador."],
    ].forEach(([q, r]) => { items.push(pR(q, { run: { bold: true }, after: 30, keepNext: true })); items.push(pR(r)); });

    // ================= 10
    items.push(H1U("10. Glosario"));
    items.push(tablaR(["Término", "Definición"], [
        ["Anulación", "Baja de una cuenta de cobro duplicada o errada; no se borra, queda marcada como Anulada con su observación."],
        ["Auditoría", "Registro automático de quién hizo cada acción importante y cuándo."],
        ["Aviso", "Mensaje interno que el sistema le muestra en Mis avisos."],
        ["Cobro masivo", "Generación de la misma cuenta (por ejemplo, la cuota de administración) para todas las unidades en un solo paso."],
        ["Código QR", "Imagen que contiene un código de un solo uso para autorizar una visita."],
        ["Comprobante", "Desprendible, consignación o pantallazo que demuestra un pago."],
        ["Comunicado", "Mensaje de la administración para los residentes."],
        ["Copropiedad", "El conjunto o edificio administrado por Horisoft."],
        ["Cuenta de cobro", "Valor que debe pagar una residencia por un concepto y un periodo."],
        ["HTTPS", "Conexión segura a una página web; es necesaria para usar la cámara del navegador."],
        ["Navegador", "Programa para ver páginas web, como Chrome, Edge o Firefox."],
        ["Política de visitas", "Reglas que fija el administrador para generar códigos QR."],
        ["PQR", "Petición, queja, reclamo o sugerencia dirigida a la administración."],
        ["Documento de salida o de entrada", "Hoja imprimible, con espacio para firmas, que respalda la salida de elementos del inventario o su retorno."],
        ["Residencia", "La relación entre una persona (propietario o inquilino) y una unidad."],
        ["Retorno", "Devolución, total o parcial, de elementos que salieron del inventario hacia otra ubicación."],
        ["Rol", "Perfil que define lo que cada usuario puede hacer: Residente, Administrador, Administrativo, Vigilante o Proveedor."],
        ["Unidad", "Apartamento, casa u otro inmueble del conjunto."],
    ], [24, 76], { primeraNegrita: true }));
    items.push(separador());

    // ================= 11
    items.push(H1U("11. Soporte técnico y contacto"));
    items.push(pR("Si no encuentra la solución en el capítulo 8, pida ayuda en este orden:", { keepNext: true }));
    items.push(tablaR(["Nivel", "Canal", "Para qué", "Cómo contactarlo"], [
        ["1", "Administración de su copropiedad (Administrador o Administrativo)", "Contraseñas, usuarios y roles; cuentas de cobro; verificación de pagos y reservas; dudas de uso.", "Por los medios que la administración tenga publicados en el conjunto."],
        ["2", "Equipo de desarrollo de Horisoft", "Errores del sistema que la administración no pueda resolver.", SOPORTE.correo ? `Correo: ${SOPORTE.correo}${SOPORTE.repositorio ? `\nRepositorio: ${SOPORTE.repositorio}` : ""}` : "A través de la administración de su copropiedad, que le trasladará el caso."],
    ], [8, 30, 34, 28], { tam: 18 }));
    items.push(separador());
    items.push(pR("Para que le ayuden más rápido, al reportar un problema indique:", { keepNext: true }));
    items.push(viñetaR("Su rol (por ejemplo, Residente) y la pantalla en la que estaba."));
    items.push(viñetaR("Qué hizo justo antes y qué esperaba que pasara."));
    items.push(viñetaR("El mensaje que apareció, si lo hubo, y el código de la tabla de problemas (por ejemplo, P-03)."));
    items.push(viñetaR("Una captura de pantalla, sin mostrar contraseñas ni datos de otras personas."));
    return items;
}

function manualUsuario() {
    capUM = 0; figUM = 0; entradasIndice = [];
    const cuerpo = cuerpoUM();
    const paginas = fs.existsSync(ARCHIVO_PAGINAS) ? JSON.parse(fs.readFileSync(ARCHIVO_PAGINAS, "utf8")) : {};
    const items = [portadaUM(), paginaControl(), contenidoUM(entradasIndice, paginas), ...cuerpo];
    return documento("Manual de usuario de Horisoft", `Horisoft · Manual de usuario v${VERSION_UM}`, items);
}

(async () => {
    // Con --solo-usuario se regenera únicamente el Manual de usuario.
    if (!process.argv.includes("--solo-usuario")) await guardar(manualTecnico(), "Manual_Tecnico_Horisoft.docx");
    await guardar(manualUsuario(), "Manual_Usuario_Horisoft.docx");
    console.log("Manuales Word generados en docs/.");
})().catch(error => { console.error(error); process.exit(1); });
