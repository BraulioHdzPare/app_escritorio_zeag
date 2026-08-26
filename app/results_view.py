"""Tabla de resultados reutilizable + exportación a Excel/CSV.

La usan tanto la ventana principal (boletos pagados) como la de reportes
(acciones de barreras). La tabla se adapta sola a las columnas que devuelva
la consulta.
"""

from __future__ import annotations

import csv
from datetime import date, datetime
from decimal import Decimal
from html import escape

from PySide6.QtCore import Qt, QSortFilterProxyModel
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QHeaderView,
    QMessageBox,
    QTableView,
    QVBoxLayout,
    QWidget,
)


def normalize_value(value):
    """Normaliza un valor de la BDD para mostrarlo y ordenarlo correctamente."""
    if value is None:
        return ""
    if isinstance(value, Decimal):
        return float(value)
    # datetime debe ir ANTES que date (datetime hereda de date).
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, date):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, (bytes, bytearray)):
        return value.hex()
    return value


class ResultsTable(QWidget):
    """Tabla ordenable que se llena con (columnas, filas) y sabe exportarse."""

    def __init__(self, parent: QWidget | None = None, pdf_config=None):
        super().__init__(parent)
        # Opciones de la sección [pdf] de config.ini (tamaño de hoja, fuente…).
        self.pdf_config = pdf_config

        self.model = QStandardItemModel(self)
        self.proxy = QSortFilterProxyModel(self)
        self.proxy.setSourceModel(self.model)

        self.table = QTableView()
        self.table.setModel(self.proxy)
        self.table.setSortingEnabled(True)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.table)

    # ---------------------------------------------------------------- datos
    def populate(self, columns: list, rows: list) -> None:
        self.table.setSortingEnabled(False)
        self.model.clear()
        self.model.setHorizontalHeaderLabels(columns)
        for row in rows:
            items = []
            for value in row:
                item = QStandardItem()
                item.setData(normalize_value(value), Qt.ItemDataRole.DisplayRole)
                item.setEditable(False)
                items.append(item)
            self.model.appendRow(items)
        self.table.setSortingEnabled(True)
        self.table.resizeColumnsToContents()

    def clear(self) -> None:
        self.model.clear()

    def row_count(self) -> int:
        return self.model.rowCount()

    def columns(self) -> list:
        return [
            self.model.horizontalHeaderItem(c).text()
            for c in range(self.model.columnCount())
        ]

    def visible_rows(self) -> list:
        """Filas tal como se ven (respeta la columna por la que se ordenó)."""
        return [
            [
                self.proxy.data(self.proxy.index(r, c), Qt.ItemDataRole.DisplayRole)
                for c in range(self.proxy.columnCount())
            ]
            for r in range(self.proxy.rowCount())
        ]

    # ------------------------------------------------------------ exportar
    def export_dialog(
        self, default_name: str, sheet_title: str = "Datos", allow_pdf: bool = True
    ) -> str | None:
        """Pide la ruta y exporta según la extensión elegida.

        `allow_pdf=False` deja solo Excel y CSV (la ventana de boletos no
        ofrece PDF).
        """
        filtro = (
            "Excel (*.xlsx);;PDF (*.pdf);;CSV (*.csv)"
            if allow_pdf
            else "Excel (*.xlsx);;CSV (*.csv)"
        )
        return self._export(default_name, sheet_title, filtro, default_ext=".xlsx")

    def export_pdf_dialog(self, default_name: str, title: str = "Reporte") -> str | None:
        """Exporta directamente a PDF (botón dedicado)."""
        return self._export(default_name, title, "PDF (*.pdf)", default_ext=".pdf")

    def _export(
        self, default_name: str, doc_title: str, file_filter: str, default_ext: str
    ) -> str | None:
        if self.row_count() == 0:
            QMessageBox.information(self, "Exportar", "No hay datos para exportar.")
            return None

        path, selected = QFileDialog.getSaveFileName(
            self, "Exportar resultados", default_name, file_filter
        )
        if not path:
            return None

        # Si el usuario no escribió extensión, la tomamos del filtro elegido.
        lower = path.lower()
        if not lower.endswith((".xlsx", ".csv", ".pdf")):
            if "pdf" in selected.lower():
                path += ".pdf"
            elif "csv" in selected.lower():
                path += ".csv"
            elif "excel" in selected.lower() or "xlsx" in selected.lower():
                path += ".xlsx"
            else:
                path += default_ext
            lower = path.lower()

        columns = self.columns()
        data = self.visible_rows()

        try:
            if lower.endswith(".csv"):
                _export_csv(path, columns, data)
            elif lower.endswith(".pdf"):
                _export_pdf(path, columns, data, doc_title, self.pdf_config)
            else:
                _export_xlsx(path, columns, data, doc_title)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Error al exportar", str(exc))
            return None

        QMessageBox.information(self, "Exportar", f"Archivo guardado:\n{path}")
        return path


def _export_csv(path: str, columns: list, data: list) -> None:
    # utf-8-sig para que Excel muestre bien los acentos.
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh)
        writer.writerow(columns)
        writer.writerows(data)


def _export_xlsx(path: str, columns: list, data: list, sheet_title: str) -> None:
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    # Excel limita el nombre de hoja a 31 caracteres.
    ws.title = sheet_title[:31]
    ws.append(columns)
    for row in data:
        ws.append(row)
    wb.save(path)


# Límites para el reparto de ancho: evitan que una columna de texto largo
# (ej. "detail") se coma la página y que una corta quede ilegible.
_MIN_CHARS = 6
_MAX_CHARS = 26
# Filas que se inspeccionan para medir el ancho (con miles de filas no
# hace falta recorrerlas todas).
_MUESTRA_ANCHO = 300


def _column_widths(columns: list, data: list) -> list[float]:
    """Ancho relativo (%) de cada columna según el largo real de su texto."""
    n = len(columns)
    if n == 0:
        return []

    largos = [len(str(c)) for c in columns]
    for row in data[:_MUESTRA_ANCHO]:
        for i, value in enumerate(row[:n]):
            largo = 0 if value is None else len(str(value))
            if largo > largos[i]:
                largos[i] = largo

    acotados = [max(_MIN_CHARS, min(largo, _MAX_CHARS)) for largo in largos]
    total = sum(acotados)
    porcentajes = [round(w * 100 / total, 2) for w in acotados]
    # El redondeo puede dejar la suma en 100.01: se corrige en la última
    # columna para no pasarse del ancho de página.
    porcentajes[-1] = round(porcentajes[-1] + (100 - sum(porcentajes)), 2)
    return porcentajes


# Tamaño de referencia con el que se mide el ancho natural de la tabla.
# Los límites min/max del ajuste automático vienen de PdfConfig.
_PT_REF = 10

# Tamaños de página soportados en config.ini
_PAGE_SIZES = {
    "A3": "A3",
    "A4": "A4",
    "A5": "A5",
    "LETTER": "Letter",
    "LEGAL": "Legal",
    "TABLOID": "Tabloid",
}


def _rows_html(columns: list, data: list, anchos: list | None) -> str:
    """Filas y encabezados de la tabla. `anchos` en % o None (ancho natural)."""
    if anchos:
        encabezados = "".join(
            f'<th width="{ancho}%" bgcolor="#c6d9f1">{escape(str(col))}</th>'
            for col, ancho in zip(columns, anchos)
        )
    else:
        encabezados = "".join(
            f'<th bgcolor="#c6d9f1">{escape(str(col))}</th>' for col in columns
        )

    filas = []
    for i, row in enumerate(data):
        # Sombreado alterno para que se lea mejor en papel.
        color = ' bgcolor="#eef2f7"' if i % 2 else ""
        celdas = "".join(f"<td{color}>{escape('' if v is None else str(v))}</td>" for v in row)
        filas.append(f"<tr>{celdas}</tr>")

    return f"<thead><tr>{encabezados}</tr></thead><tbody>{''.join(filas)}</tbody>"


def _fit_font_size(
    columns: list,
    data: list,
    page_width_px: float,
    paint_device=None,
    pt_min: int = 9,
    pt_max: int = 16,
) -> int:
    """Elige el tamaño de fuente que hace que la tabla llene el ancho de página.

    Se mide el ancho NATURAL de la tabla (sin estirarla) a un tamaño de
    referencia; el ancho de una tabla escala casi linealmente con la fuente,
    así que la proporción página/natural da directamente el factor.

    IMPORTANTE: hay que medir contra el MISMO dispositivo de destino. Un
    QTextDocument suelto convierte puntos a píxeles a 96 dpi, mientras que el
    PDF se genera a 300 dpi; sin esto el factor sale inflado ~3x.
    """
    from PySide6.QtGui import QTextDocument

    muestra = data[:_MUESTRA_ANCHO]
    medidor = QTextDocument()
    if paint_device is not None:
        medidor.documentLayout().setPaintDevice(paint_device)
    medidor.setHtml(
        f'<table border="1" cellspacing="0" cellpadding="3" '
        f'style="font-family:Arial; font-size:{_PT_REF}pt;">'
        f"{_rows_html(columns, muestra, None)}</table>"
    )
    medidor.setTextWidth(-1)  # sin restricción: queremos el ancho natural
    natural = medidor.idealWidth()

    if natural <= 0:
        return _PT_REF
    pt = _PT_REF * (page_width_px / natural)
    return int(max(pt_min, min(pt_max, pt)))


def _build_pdf_html(
    columns: list,
    data: list,
    title: str,
    page_width_px: float = 0,
    paint_device=None,
    pdf_cfg=None,
) -> str:
    """Arma la tabla HTML que QTextDocument convierte en PDF."""
    generado = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    anchos = _column_widths(columns, data)

    forzado = getattr(pdf_cfg, "font_size", 0) or 0
    if forzado > 0:
        pt = forzado
    elif page_width_px > 0:
        pt = _fit_font_size(
            columns,
            data,
            page_width_px,
            paint_device,
            pt_min=getattr(pdf_cfg, "min_font_size", 9),
            pt_max=getattr(pdf_cfg, "max_font_size", 16),
        )
    else:
        pt = _PT_REF

    return f"""
    <html><body>
      <h2 style="font-family:Arial; font-size:{pt + 4}pt; margin-bottom:2px;">
        {escape(title)}
      </h2>
      <p style="font-family:Arial; font-size:{pt}pt; color:#444; margin-top:0;">
        Generado: {generado} &nbsp;|&nbsp; {len(data)} registro(s)
      </p>
      <table border="1" cellspacing="0" cellpadding="3" width="100%"
             style="font-family:Arial; font-size:{pt}pt;">
        {_rows_html(columns, data, anchos)}
      </table>
    </body></html>
    """


def _export_pdf(path: str, columns: list, data: list, title: str, pdf_cfg=None) -> None:
    """Genera el PDF con QPdfWriter (incluido en PySide6, sin dependencias extra).

    Tamaño de página, orientación y tamaño de fuente salen de la sección [pdf]
    de config.ini. La paginación y los saltos de página los resuelve
    QTextDocument solo, y el encabezado se repite en cada página.
    """
    from PySide6.QtCore import QMarginsF, QSizeF
    from PySide6.QtGui import QPageLayout, QPageSize, QPdfWriter, QTextDocument

    nombre_pagina = _PAGE_SIZES.get(getattr(pdf_cfg, "page_size", "A4").upper(), "A4")
    page_id = getattr(QPageSize.PageSizeId, nombre_pagina)
    horizontal = getattr(pdf_cfg, "orientation", "landscape").lower() != "portrait"

    writer = QPdfWriter(path)
    writer.setPageSize(QPageSize(page_id))
    writer.setPageOrientation(
        QPageLayout.Orientation.Landscape if horizontal else QPageLayout.Orientation.Portrait
    )
    writer.setPageMargins(QMarginsF(8, 8, 8, 8), QPageLayout.Unit.Millimeter)
    writer.setResolution(300)
    writer.setTitle(title)

    doc = QTextDocument()
    doc.documentLayout().setPaintDevice(writer)
    # Se pasa el ancho y el dispositivo para ajustar la fuente al espacio real.
    doc.setHtml(
        _build_pdf_html(
            columns,
            data,
            title,
            page_width_px=writer.width(),
            paint_device=writer,
            pdf_cfg=pdf_cfg,
        )
    )
    doc.setPageSize(QSizeF(writer.width(), writer.height()))

    # PySide6 expone QTextDocument.print_ (print es palabra reservada en Python).
    printer = getattr(doc, "print_", None) or doc.print
    printer(writer)
