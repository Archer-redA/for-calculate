"""for calculate —— 应用入口"""

import sys
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPalette, QColor
from ui.styles import get_app_stylesheet
from ui.main_window import MainWindow
from server.calculator_server import CalculatorServer


def _force_light_palette(app: QApplication):
    """强制全局亮色调色板 —— 比 QSS 更底层，确保所有原生控件都是亮色"""
    p = QPalette()
    # 基础三色组
    for role, color in [
        (QPalette.ColorRole.Window,          QColor("#FAFAF9")),
        (QPalette.ColorRole.WindowText,      QColor("#1C1C1C")),
        (QPalette.ColorRole.Base,            QColor("#FFFFFF")),
        (QPalette.ColorRole.AlternateBase,   QColor("#F5F5F4")),
        (QPalette.ColorRole.ToolTipBase,     QColor("#FFFFFF")),
        (QPalette.ColorRole.ToolTipText,     QColor("#1C1C1C")),
        (QPalette.ColorRole.Text,            QColor("#1C1C1C")),
        (QPalette.ColorRole.Button,          QColor("#FFFFFF")),
        (QPalette.ColorRole.ButtonText,      QColor("#1C1C1C")),
        (QPalette.ColorRole.BrightText,      QColor("#FFFFFF")),
        (QPalette.ColorRole.Link,            QColor("#6B7B8D")),
        (QPalette.ColorRole.Highlight,       QColor("#F0F0EE")),
        (QPalette.ColorRole.HighlightedText, QColor("#1C1C1C")),
    ]:
        p.setColor(QPalette.ColorGroup.Active, role, color)
        p.setColor(QPalette.ColorGroup.Inactive, role, color)
        p.setColor(QPalette.ColorGroup.Disabled, role, QColor("#BFBFBF") if role in (
            QPalette.ColorRole.WindowText, QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText
        ) else color)

    # 禁用状态
    p.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Window, QColor("#FAFAF9"))
    p.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Base, QColor("#F5F5F4"))
    p.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Button, QColor("#F0F0EE"))

    app.setPalette(p)


def main():
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    # 1. 强制定亮色调色板（最底层保障）
    _force_light_palette(app)

    # 2. 应用级 QSS（细节样式）
    app.setStyleSheet(get_app_stylesheet())

    server = CalculatorServer()
    window = MainWindow(server)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
