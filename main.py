"""Punto de entrada de la aplicación de escritorio (ParcoPSur).

Consulta de boletos pagados de un sistema de estacionamiento (SQL Server).
"""

import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from app.config import config_path, ensure_config_exists, load_config, resource_path
from app.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("ParcoPSur")

    icon_path = resource_path("assets/app.ico")
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    try:
        if ensure_config_exists():
            QMessageBox.information(
                None,
                "Configuración creada",
                "Se creó un archivo de configuración en:\n\n"
                f"{config_path()}\n\n"
                "Ábrelo con el Bloc de notas, escribe tus credenciales de SQL Server "
                "y tus consultas, guarda y vuelve a abrir la aplicación.",
            )
            return 0

        config = load_config()
        window = MainWindow(config)
        window.show()
        return app.exec()
    except Exception as exc:  # noqa: BLE001
        QMessageBox.critical(None, "Error al iniciar", str(exc))
        return 1


if __name__ == "__main__":
    sys.exit(main())
