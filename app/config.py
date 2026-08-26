"""Carga de configuración desde config.ini (credenciales y consultas).

El archivo config.ini se busca SIEMPRE junto al ejecutable (.exe) o, en
desarrollo, en la raíz del proyecto. Así el usuario final edita un archivo
de texto plano sin tocar el código ni el .exe.
"""

import configparser
import sys
from dataclasses import dataclass, field
from pathlib import Path


def base_dir() -> Path:
    """Carpeta donde vive el .exe (modo compilado) o la raíz del proyecto."""
    if getattr(sys, "frozen", False):  # empaquetado con PyInstaller
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def config_path() -> Path:
    return base_dir() / "config.ini"


def resource_path(relative: str) -> Path:
    """Ruta a un recurso EMBEBIDO en el ejecutable (ej. el icono).

    A diferencia de config.ini/queries (que son externos y editables, junto al
    .exe), los recursos empaquetados con PyInstaller viven en la carpeta
    temporal sys._MEIPASS cuando la app está compilada.
    """
    if getattr(sys, "frozen", False):
        base = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    else:
        base = Path(__file__).resolve().parent.parent
    return base / relative


@dataclass
class DbConfig:
    driver: str
    server: str
    database: str
    auth: str
    username: str
    password: str
    encrypt: str
    trust_server_certificate: str
    query_timeout: int = 60


@dataclass
class QueryConfig:
    all: str
    search: str
    search_mode: str
    barriers: str = ""  # reporte de acciones de barreras (2 params: inicio, fin)


@dataclass
class AppConfig:
    title: str


@dataclass
class PdfConfig:
    """Opciones de la exportación a PDF (sección [pdf] de config.ini)."""

    font_size: int = 0  # 0 = automático (el mayor que quepa)
    page_size: str = "A4"
    orientation: str = "landscape"
    min_font_size: int = 9
    max_font_size: int = 16


@dataclass
class Config:
    db: DbConfig
    query: QueryConfig
    app: AppConfig
    pdf: PdfConfig = field(default_factory=PdfConfig)

    def is_configured(self) -> bool:
        """True si parece que el usuario ya llenó lo mínimo en config.ini."""
        if not self.db.server.strip() or not self.query.all.strip():
            return False
        if self.db.auth.strip().lower() == "sql" and not self.db.username.strip():
            return False
        return True


DEFAULT_CONFIG = """\
; ============================================================
;  Configuracion de "Consulta de Boletos Pagados" (ParcoPSur)
;  Edita SOLO los valores a la derecha del = . Guarda y abre la app.
; ============================================================

[database]
; Driver ODBC instalado en esta PC. Lo mas comun:
;   ODBC Driver 18 for SQL Server   (recomendado)
;   ODBC Driver 17 for SQL Server
driver = ODBC Driver 18 for SQL Server

; Servidor SQL: IP o nombre.
; Ejemplos:  192.168.1.10   |   SERVIDOR\\SQLEXPRESS   |   192.168.1.10,1433
server = 192.168.1.10

; Nombre de la base de datos
database = Estacionamiento

; Tipo de autenticacion:  sql  (usuario y contrasena)  |  windows  (sesion de Windows)
auth = sql

; Solo si auth = sql . Usa un usuario de SOLO LECTURA.
username = consulta_ro
password =

; Cifrado de la conexion (el Driver 18 lo exige por defecto).
; Si el servidor no tiene certificado valido, deja trust_server_certificate = yes
encrypt = yes
trust_server_certificate = yes

; Tiempo maximo de espera por consulta, en segundos. Si tu consulta es lenta,
; sube este valor; lo ideal es optimizar la consulta (ver README).
query_timeout = 60

[query]
; --- OPCION A (recomendada para consultas largas / de varias lineas) ---
; Apunta a archivos .sql externos (ruta relativa a este config.ini).
; Asi escribes el SQL comodamente en un editor, sin las limitaciones del .ini.
; all_file = queries/listado.sql
; search_file = queries/busqueda.sql

; --- OPCION B (consulta en linea: TODO en UNA sola linea) ---
; OJO: el formato .ini NO admite SQL de varias lineas aqui. Si tu consulta
; tiene saltos de linea, usa la Opcion A (all_file / search_file).
all = SELECT TOP 500 NumeroBoleto, FechaEntrada, FechaSalida, Importe, FormaPago, Caja, Cajero, Folio, Placa, Estatus FROM dbo.BoletosPagados WHERE Estatus = 'PAGADO' ORDER BY FechaSalida DESC

; Consulta de BUSQUEDA por numero de boleto.
; DEBE contener exactamente un signo ?  donde ira el numero (es seguro: consulta parametrizada).
search = SELECT NumeroBoleto, FechaEntrada, FechaSalida, Importe, FormaPago, Caja, Cajero, Folio, Placa, Estatus FROM dbo.BoletosPagados WHERE Estatus = 'PAGADO' AND NumeroBoleto = ?

; Modo de busqueda:  exact  (coincidencia exacta)  |  partial (coincidencia parcial)
; Si usas partial, en la consulta 'search' cambia  "= ?"  por  "LIKE ?".
search_mode = exact

; Reporte "Acciones de barreras" (menu Reportes). Debe llevar DOS signos ?
; en este orden: fecha de inicio y fecha de fin.
barriers_file = queries/barreras.sql

[app]
title = Consulta de Boletos Pagados - Estacionamiento
"""


def ensure_config_exists() -> bool:
    """Crea config.ini con una plantilla si no existe. Devuelve True si lo creó."""
    path = config_path()
    if path.exists():
        return False
    path.write_text(DEFAULT_CONFIG, encoding="utf-8")
    return True


def _get_int(parser: configparser.ConfigParser, section: str, key: str, default: int) -> int:
    """Lee un entero de config.ini de forma tolerante (vacío o inválido -> default)."""
    try:
        value = parser.get(section, key, fallback="").strip()
        return int(value) if value else default
    except (ValueError, configparser.Error):
        return default


def _read_query(parser: configparser.ConfigParser, base: Path, inline_key: str, file_key: str) -> str:
    """Devuelve el SQL de una consulta.

    Si en config.ini se indicó '<file_key> = ruta.sql', lee el SQL de ese
    archivo (ideal para consultas largas de varias líneas). Si no, usa el
    valor en línea '<inline_key>' (solo sirve para SQL de una sola línea).
    """
    file_val = parser.get("query", file_key, fallback="").strip()
    if file_val:
        qpath = Path(file_val)
        if not qpath.is_absolute():
            qpath = base / qpath
        if not qpath.exists():
            raise RuntimeError(
                f"No se encontró el archivo de consulta '{file_val}'.\n"
                f"Buscado en: {qpath}\n\n"
                f"Revisa la opción '{file_key}' en config.ini."
            )
        return qpath.read_text(encoding="utf-8").strip()
    return parser.get("query", inline_key, fallback="").strip()


def load_config() -> Config:
    path = config_path()
    parser = configparser.ConfigParser(interpolation=None)  # permite '%' en LIKE
    with open(path, encoding="utf-8") as fh:
        parser.read_file(fh)

    db = DbConfig(
        driver=parser.get("database", "driver", fallback="ODBC Driver 18 for SQL Server").strip(),
        server=parser.get("database", "server", fallback="").strip(),
        database=parser.get("database", "database", fallback="").strip(),
        auth=parser.get("database", "auth", fallback="sql").strip(),
        username=parser.get("database", "username", fallback="").strip(),
        password=parser.get("database", "password", fallback=""),
        encrypt=parser.get("database", "encrypt", fallback="yes").strip(),
        trust_server_certificate=parser.get(
            "database", "trust_server_certificate", fallback="yes"
        ).strip(),
        query_timeout=_get_int(parser, "database", "query_timeout", 60),
    )
    base = base_dir()
    query = QueryConfig(
        all=_read_query(parser, base, "all", "all_file"),
        search=_read_query(parser, base, "search", "search_file"),
        search_mode=parser.get("query", "search_mode", fallback="exact").strip(),
        barriers=_read_query(parser, base, "barriers", "barriers_file"),
    )
    app = AppConfig(
        title=parser.get("app", "title", fallback="Consulta de Boletos Pagados").strip()
    )
    # font_size acepta "auto" (o vacío) además de un número.
    tam = parser.get("pdf", "font_size", fallback="auto").strip().lower()
    pdf = PdfConfig(
        font_size=0 if tam in ("", "auto") else _get_int(parser, "pdf", "font_size", 0),
        page_size=parser.get("pdf", "page_size", fallback="A4").strip().upper(),
        orientation=parser.get("pdf", "orientation", fallback="landscape").strip().lower(),
        min_font_size=_get_int(parser, "pdf", "min_font_size", 9),
        max_font_size=_get_int(parser, "pdf", "max_font_size", 16),
    )
    return Config(db=db, query=query, app=app, pdf=pdf)
