"""
应用级全局 QSS 样式表
设置在 QApplication 上，确保覆盖所有顶层窗口（QMessageBox、QDialog、QMenu 等）
"""

_COLORS = {
    "bg":        "#FAFAF9",
    "card":      "#FFFFFF",
    "text":      "#1C1C1C",
    "sub":       "#8C8C8C",
    "disabled":  "#BFBFBF",
    "accent":    "#2C2C2C",
    "border":    "#E8E8E5",
    "green":     "#7C8C7A",
    "blue":      "#6B7B8D",
    "warm":      "#C4A882",
    "danger":    "#B85C5C",
    "danger_bg": "#FDF5F5",
}

_APP_STYLESHEET = f"""
/* ========================================================
   基础全局：确保所有顶层窗口都是亮色主题
   ======================================================== */
QWidget {{
    background-color: {_COLORS["bg"]};
    color: {_COLORS["text"]};
    font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
    font-size: 14px;
}}

/* ========================================================
   QMessageBox — 删除确认等系统对话框
   ======================================================== */
QMessageBox {{
    background-color: {_COLORS["bg"]};
}}
QMessageBox QLabel {{
    color: {_COLORS["text"]};
    background: transparent;
    font-size: 14px;
}}
QMessageBox QPushButton {{
    background-color: {_COLORS["card"]};
    border: 1px solid {_COLORS["border"]};
    border-radius: 5px;
    padding: 8px 20px;
    color: {_COLORS["text"]};
    font-size: 13px;
    min-width: 64px;
}}
QMessageBox QPushButton:hover {{
    border-color: {_COLORS["accent"]};
}}
QMessageBox QPushButton:default {{
    background-color: {_COLORS["accent"]};
    color: #FFFFFF;
    border: none;
}}

/* ========================================================
   QDialog
   ======================================================== */
QDialog {{
    background-color: {_COLORS["bg"]};
}}

/* ========================================================
   QMenu
   ======================================================== */
QMenu {{
    background-color: {_COLORS["card"]};
    border: 1px solid {_COLORS["border"]};
    border-radius: 4px;
    padding: 4px;
}}
QMenu::item {{
    padding: 8px 28px;
    color: {_COLORS["text"]};
}}
QMenu::item:selected {{
    background-color: #F0F0EE;
}}
QMenu::separator {{
    height: 1px;
    background: {_COLORS["border"]};
    margin: 4px 8px;
}}

/* ========================================================
   QLineEdit
   ======================================================== */
QLineEdit {{
    background-color: {_COLORS["card"]};
    border: 1px solid {_COLORS["border"]};
    border-radius: 4px;
    padding: 8px 12px;
    color: {_COLORS["text"]};
    font-size: 14px;
}}
QLineEdit:focus {{
    border-color: {_COLORS["accent"]};
}}

/* ========================================================
   QComboBox
   ======================================================== */
QComboBox {{
    background-color: {_COLORS["card"]};
    border: 1px solid {_COLORS["border"]};
    border-radius: 4px;
    padding: 8px 12px;
    color: {_COLORS["text"]};
    font-size: 14px;
    min-width: 120px;
}}
QComboBox:hover {{
    border-color: {_COLORS["accent"]};
}}
QComboBox::drop-down {{
    border: none;
    width: 24px;
}}
QComboBox QAbstractItemView {{
    background-color: {_COLORS["card"]};
    border: 1px solid {_COLORS["border"]};
    color: {_COLORS["text"]};
    selection-background-color: #F0F0EE;
    selection-color: {_COLORS["text"]};
    outline: none;
}}

/* ========================================================
   QPushButton
   ======================================================== */
QPushButton {{
    background-color: {_COLORS["card"]};
    border: 1px solid {_COLORS["border"]};
    border-radius: 6px;
    padding: 8px 18px;
    color: {_COLORS["text"]};
    font-size: 13px;
}}
QPushButton:hover {{
    border-color: {_COLORS["accent"]};
}}
QPushButton:pressed {{
    background-color: {_COLORS["border"]};
}}
QPushButton#primaryBtn {{
    background-color: {_COLORS["accent"]};
    color: #FFFFFF;
    border: none;
}}
QPushButton#primaryBtn:hover {{
    background-color: #3D3D3D;
}}
QPushButton#dangerBtn {{
    background-color: transparent;
    color: {_COLORS["danger"]};
    border: 1px solid #E8D5D5;
}}
QPushButton#dangerBtn:hover {{
    background-color: {_COLORS["danger_bg"]};
    border-color: {_COLORS["danger"]};
}}

/* ========================================================
   QCheckBox
   ======================================================== */
QCheckBox {{
    spacing: 10px;
    color: {_COLORS["text"]};
    font-size: 14px;
    background: transparent;
}}
QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border: 2px solid {_COLORS["border"]};
    border-radius: 4px;
    background-color: {_COLORS["card"]};
}}
QCheckBox::indicator:hover {{
    border-color: {_COLORS["green"]};
}}
QCheckBox::indicator:checked {{
    background-color: {_COLORS["green"]};
    border-color: {_COLORS["green"]};
}}
QCheckBox::indicator:disabled {{
    border-color: #E0E0DE;
    background-color: #F5F5F4;
}}

/* ========================================================
   QRadioButton
   ======================================================== */
QRadioButton {{
    spacing: 10px;
    color: {_COLORS["text"]};
    font-size: 14px;
    background: transparent;
}}
QRadioButton::indicator {{
    width: 18px;
    height: 18px;
    border: 2px solid {_COLORS["border"]};
    border-radius: 9px;
    background-color: {_COLORS["card"]};
}}
QRadioButton::indicator:hover {{
    border-color: {_COLORS["blue"]};
}}
QRadioButton::indicator:checked {{
    background-color: {_COLORS["blue"]};
    border-color: {_COLORS["blue"]};
}}

/* ========================================================
   QSpinBox / QDoubleSpinBox
   ======================================================== */
QSpinBox, QDoubleSpinBox {{
    background-color: {_COLORS["card"]};
    border: 1px solid {_COLORS["border"]};
    border-radius: 4px;
    padding: 6px 32px 6px 10px;
    color: {_COLORS["text"]};
    font-size: 14px;
}}
QSpinBox:hover, QDoubleSpinBox:hover {{
    border-color: {_COLORS["accent"]};
}}
QSpinBox::up-button, QDoubleSpinBox::up-button {{
    subcontrol-origin: border;
    subcontrol-position: top right;
    border: none;
    border-left: 1px solid {_COLORS["border"]};
    border-bottom: 1px solid {_COLORS["border"]};
    border-top-right-radius: 3px;
    background-color: #F5F5F4;
    width: 22px;
    height: 14px;
}}
QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover {{
    background-color: #EBEBE9;
}}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{
    width: 0px;
    height: 0px;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-bottom: 5px solid {_COLORS["sub"]};
    background: transparent;
}}
QSpinBox::down-button, QDoubleSpinBox::down-button {{
    subcontrol-origin: border;
    subcontrol-position: bottom right;
    border: none;
    border-left: 1px solid {_COLORS["border"]};
    border-bottom-right-radius: 3px;
    background-color: #F5F5F4;
    width: 22px;
    height: 14px;
}}
QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover {{
    background-color: #EBEBE9;
}}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{
    width: 0px;
    height: 0px;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid {_COLORS["sub"]};
    background: transparent;
}}

/* ========================================================
   QListWidget
   ======================================================== */
QListWidget {{
    background-color: transparent;
    border: none;
    outline: none;
    color: {_COLORS["text"]};
}}
QListWidget::item {{
    background: transparent;
    border: none;
    padding: 8px 12px;
    border-radius: 4px;
    color: {_COLORS["text"]};
}}
QListWidget::item:hover {{
    background-color: rgba(0,0,0,0.03);
}}
QListWidget::item:selected {{
    background-color: rgba(0,0,0,0.05);
    color: {_COLORS["text"]};
}}

/* ========================================================
   QScrollBar
   ======================================================== */
QScrollBar:vertical {{
    background: transparent;
    width: 6px;
    border: none;
}}
QScrollBar::handle:vertical {{
    background-color: #D0D0CE;
    border-radius: 3px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{
    background-color: #B0B0AE;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 6px;
    border: none;
}}
QScrollBar::handle:horizontal {{
    background-color: #D0D0CE;
    border-radius: 3px;
    min-width: 30px;
}}

/* ========================================================
   QProgressBar
   ======================================================== */
QProgressBar {{
    background-color: {_COLORS["border"]};
    border: none;
    border-radius: 3px;
    height: 6px;
    text-align: center;
}}
QProgressBar::chunk {{
    background-color: {_COLORS["green"]};
    border-radius: 3px;
}}

/* ========================================================
   QLabel (only reset what needs resetting)
   ======================================================== */
QLabel {{
    background: transparent;
    border: none;
}}
"""


def get_app_stylesheet() -> str:
    """返回应用级全局样式表"""
    return _APP_STYLESHEET


# 导航栏按钮专用样式
NAV_BTN_STYLE = f"""
    QPushButton {{
        background: transparent;
        border: none;
        border-bottom: 2px solid transparent;
        color: {_COLORS["sub"]};
        font-size: 14px;
        font-weight: 500;
        padding: 12px 24px;
        border-radius: 0px;
    }}
    QPushButton:hover {{
        color: {_COLORS["text"]};
        background-color: rgba(0,0,0,0.02);
    }}
    QPushButton:checked {{
        color: {_COLORS["text"]};
        border-bottom: 2px solid {_COLORS["accent"]};
    }}
"""

# 卡片样式
CARD_STYLE = f"""
    background-color: {_COLORS["card"]};
    border: 1px solid {_COLORS["border"]};
    border-radius: 6px;
"""
