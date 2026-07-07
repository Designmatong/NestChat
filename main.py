import sys
import os

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from core.config import Config
from core.history import ChatHistory
from core.api_client import OllamaClient
from ui.main_window import MainWindow
from ui.theme import get_stylesheet


def main():
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(get_stylesheet())

    font = QFont("Microsoft YaHei", 10)
    font.setStyleStrategy(QFont.PreferAntialias)
    app.setFont(font)

    config = Config()
    history = ChatHistory()
    client = OllamaClient(config.server_url)

    window = MainWindow(config, history, client)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    if getattr(sys, "frozen", False):
        os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = os.path.join(
            sys._MEIPASS, "PySide6", "plugins"
        )
    main()
