"""Capa de acceso a datos: conexión a SQL Server (solo lectura) vía pyodbc.

Todas las consultas son parametrizadas (placeholder ?), por lo que no hay
riesgo de inyección SQL con el valor que escribe el usuario.
"""

from __future__ import annotations

import pyodbc

from .config import DbConfig

# Tiempo máximo (segundos) esperando el login. El de la consulta es configurable
# por base de datos (DbConfig.query_timeout).
LOGIN_TIMEOUT = 10


def build_connection_string(db: DbConfig) -> str:
    parts = [
        f"DRIVER={{{db.driver}}}",
        f"SERVER={db.server}",
        f"DATABASE={db.database}",
    ]
    if db.auth.lower() == "windows":
        parts.append("Trusted_Connection=yes")
    else:
        parts.append(f"UID={db.username}")
        parts.append(f"PWD={db.password}")

    if db.encrypt:
        parts.append(f"Encrypt={db.encrypt}")
    if db.trust_server_certificate:
        parts.append(f"TrustServerCertificate={db.trust_server_certificate}")
    return ";".join(parts) + ";"


def _check_driver(db: DbConfig) -> None:
    available = pyodbc.drivers()
    if db.driver not in available:
        listed = ", ".join(available) if available else "(ninguno instalado)"
        raise RuntimeError(
            f"No se encontró el driver ODBC '{db.driver}'.\n\n"
            f"Drivers disponibles en esta PC: {listed}.\n\n"
            "Instala 'Microsoft ODBC Driver 18 for SQL Server' (gratuito) "
            "o ajusta el valor 'driver' en config.ini para que coincida con uno disponible."
        )


def run_query(db: DbConfig, sql: str, params=None):
    """Ejecuta una consulta SELECT y devuelve (columnas, filas).

    columnas: list[str]
    filas:    list[list] con los valores de cada registro.
    """
    if not sql:
        raise RuntimeError("La consulta está vacía. Revisa la sección [query] en config.ini.")

    _check_driver(db)

    conn = pyodbc.connect(build_connection_string(db), timeout=LOGIN_TIMEOUT)
    try:
        conn.timeout = db.query_timeout
        cursor = conn.cursor()
        cursor.execute(sql, params or [])
        if cursor.description is None:
            return [], []
        columns = [col[0] for col in cursor.description]
        rows = [list(row) for row in cursor.fetchall()]
        return columns, rows
    finally:
        conn.close()
