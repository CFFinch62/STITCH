import sys
from pathlib import Path

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

from app.main_window import MainWindow

ICON_PATH = Path(__file__).parent / "stitch_icon.svg"


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Stitch IDE")
    app.setOrganizationName("StitchIDE")
    if ICON_PATH.exists():
        app.setWindowIcon(QIcon(str(ICON_PATH)))

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
