"""对话框组件 —— 添加/编辑部件、互斥组、计算器等"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QDoubleSpinBox, QComboBox, QPushButton, QCheckBox,
    QListWidget, QListWidgetItem, QMessageBox, QFrame, QWidget,
)
from PyQt6.QtCore import Qt
from typing import Optional, List
from dao.models import (
    Calculator, Component, ExclusiveGroup, ExclusiveOption, ItemType
)


# 对话框通用标签样式（极简）
_LABEL = "font-size:13px; color:#8C8C8C; background:transparent;"
_HLINE = "background-color:#E8E8E5; max-height:1px;"

# 对话框强制亮色主题 — 解决某些系统上 Qt Fusion 默认暗色的问题
_DIALOG_QSS = """
QDialog,QWidget{background:#FAFAF9; color:#1C1C1C; font-family:"Microsoft YaHei"; font-size:14px;}
QLabel{background:transparent; color:#1C1C1C;}
QLineEdit{background:#FFFFFF; border:1px solid #E8E8E5; border-radius:4px; padding:8px 12px; color:#1C1C1C; font-size:13px;}
QLineEdit:focus{border-color:#2C2C2C;}
QComboBox{background:#FFFFFF; border:1px solid #E8E8E5; border-radius:4px; padding:8px 12px; color:#1C1C1C;}
QComboBox:hover{border-color:#2C2C2C;}
QComboBox::drop-down{border:none; width:24px;}
QComboBox QAbstractItemView{background:#FFFFFF; border:1px solid #E8E8E5; color:#1C1C1C; selection-background-color:#F0F0EE; selection-color:#1C1C1C;}
QDoubleSpinBox,QSpinBox{background:#FFFFFF; border:1px solid #E8E8E5; border-radius:4px; padding:6px 10px; color:#1C1C1C; font-size:13px;}
QDoubleSpinBox:hover,QSpinBox:hover{border-color:#2C2C2C;}
QPushButton{background:#FFFFFF; border:1px solid #E8E8E5; border-radius:6px; padding:8px 18px; color:#1C1C1C; font-size:13px;}
QPushButton:hover{border-color:#2C2C2C;}
QPushButton#primaryBtn{background:#2C2C2C; color:#FFFFFF; border:none;}
QPushButton#primaryBtn:hover{background:#3D3D3D;}
QPushButton#dangerBtn{color:#B85C5C; border:1px solid #E8D5D5; background:transparent;}
QPushButton#dangerBtn:hover{background:#FDF5F5; border-color:#B85C5C;}
QCheckBox,QRadioButton{background:transparent; color:#1C1C1C; spacing:10px;}
QListWidget{background:#FFFFFF; border:1px solid #E8E8E5; border-radius:4px; color:#1C1C1C; outline:none;}
QListWidget::item{padding:6px 8px; color:#1C1C1C;}
QListWidget::item:selected{background:#F0F0EE; color:#1C1C1C;}
QMessageBox{background:#FAFAF9;}
QMessageBox QLabel{color:#1C1C1C; background:transparent;}
"""


class CalculatorEditDialog(QDialog):

    def __init__(self, parent=None, title="新建计算器", name="", description=""):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setFixedSize(400, 260)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)
        self.setStyleSheet(_DIALOG_QSS)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(24, 24, 24, 24)

        layout.addWidget(QLabel("计算器名称", styleSheet=_LABEL))
        self.name_input = QLineEdit(text=name, placeholderText="例如：肉鸽游戏比赛计分")
        self.name_input.setMinimumHeight(32)
        layout.addWidget(self.name_input)

        layout.addWidget(QLabel("描述（可选）", styleSheet=_LABEL))
        self.desc_input = QLineEdit(text=description, placeholderText="简短描述这个计算器的用途")
        self.desc_input.setMinimumHeight(32)
        layout.addWidget(self.desc_input)

        layout.addStretch()

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_layout.addWidget(QPushButton("取消", clicked=self.reject))
        ok = QPushButton("确定", objectName="primaryBtn", clicked=self._validate_and_accept)
        btn_layout.addWidget(ok)
        layout.addLayout(btn_layout)

    def _validate_and_accept(self):
        if not self.name_input.text().strip():
            QMessageBox.warning(self, "提示", "请输入计算器名称")
            return
        self.accept()

    def get_result(self) -> tuple:
        return self.name_input.text().strip(), self.desc_input.text().strip()


class ComponentEditDialog(QDialog):

    def __init__(self, parent=None, title="添加部件",
                 component: Optional[Component] = None,
                 all_components: Optional[List[Component]] = None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setFixedSize(420, 380)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)
        self.setStyleSheet(_DIALOG_QSS)
        self.all_components = all_components or []
        self._editing = component

        layout = QVBoxLayout(self)
        layout.setSpacing(14)
        layout.setContentsMargins(24, 24, 24, 24)

        layout.addWidget(QLabel("部件类型", styleSheet=_LABEL))
        self.type_combo = QComboBox()
        self.type_combo.addItem("普通部件 — 勾选即加分", ItemType.STANDARD.value)
        self.type_combo.addItem("可累计部件 — 按次数计分", ItemType.STACKABLE.value)
        self.type_combo.addItem("条件依赖部件 — 需先满足前提", ItemType.CONDITIONAL.value)
        self.type_combo.currentIndexChanged.connect(self._on_type_changed)
        layout.addWidget(self.type_combo)

        layout.addWidget(QLabel("部件名称", styleSheet=_LABEL))
        self.name_input = QLineEdit(placeholderText="例如：通过第一关")
        layout.addWidget(self.name_input)

        layout.addWidget(QLabel("权重分数", styleSheet=_LABEL))
        self.weight_input = QDoubleSpinBox()
        self.weight_input.setRange(-999, 9999)
        self.weight_input.setValue(10)
        self.weight_input.setDecimals(0)
        self.weight_input.setSuffix(" 分")
        layout.addWidget(self.weight_input)

        self.prereq_label = QLabel("前提条件（前置部件）", styleSheet=_LABEL)
        layout.addWidget(self.prereq_label)

        self.prereq_combo = QComboBox()
        self.prereq_combo.addItem("无", "")
        for c in self.all_components:
            if component and c.id == component.id:
                continue
            self.prereq_combo.addItem(f"{c.name} ({c.weight}分)", c.id)
        layout.addWidget(self.prereq_combo)

        self.prereq_label.setVisible(False)
        self.prereq_combo.setVisible(False)

        layout.addStretch()

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_layout.addWidget(QPushButton("取消", clicked=self.reject))
        btn_layout.addWidget(QPushButton("确定", objectName="primaryBtn", clicked=self._validate_and_accept))
        layout.addLayout(btn_layout)

        if component:
            self._fill(component)

    def _fill(self, comp: Component):
        self.name_input.setText(comp.name)
        self.weight_input.setValue(comp.weight)
        m = {ItemType.STANDARD: 0, ItemType.STACKABLE: 1, ItemType.CONDITIONAL: 2}
        self.type_combo.setCurrentIndex(m.get(comp.item_type, 0))
        if comp.prerequisite_id:
            for i in range(self.prereq_combo.count()):
                if self.prereq_combo.itemData(i) == comp.prerequisite_id:
                    self.prereq_combo.setCurrentIndex(i)
                    break

    def _on_type_changed(self, idx: int):
        visible = (idx == 2)
        self.prereq_label.setVisible(visible)
        self.prereq_combo.setVisible(visible)

    def _validate_and_accept(self):
        if not self.name_input.text().strip():
            QMessageBox.warning(self, "提示", "请输入部件名称")
            return
        self.accept()

    def get_result(self) -> Component:
        m = {0: ItemType.STANDARD, 1: ItemType.STACKABLE, 2: ItemType.CONDITIONAL}
        it = m[self.type_combo.currentIndex()]
        pid = self.prereq_combo.currentData() if self.type_combo.currentIndex() == 2 else None

        if self._editing:
            return Component(id=self._editing.id, name=self.name_input.text().strip(),
                           weight=self.weight_input.value(), item_type=it,
                           prerequisite_id=pid, x=self._editing.x, y=self._editing.y)
        else:
            return Component(name=self.name_input.text().strip(),
                           weight=self.weight_input.value(), item_type=it,
                           prerequisite_id=pid)


class ExclusiveGroupEditDialog(QDialog):

    def __init__(self, parent=None, title="添加互斥组", group: Optional[ExclusiveGroup] = None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setFixedSize(460, 460)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)
        self.setStyleSheet(_DIALOG_QSS)
        self._editing = group
        self._options: List[ExclusiveOption] = []

        layout = QVBoxLayout(self)
        layout.setSpacing(14)
        layout.setContentsMargins(24, 24, 24, 24)

        layout.addWidget(QLabel("互斥组名称", styleSheet=_LABEL))
        self.name_input = QLineEdit(placeholderText="例如：选择挑战路线")
        layout.addWidget(self.name_input)

        self.required_check = QCheckBox("必须选择一个选项", checked=True)
        layout.addWidget(self.required_check)

        layout.addWidget(QFrame(frameShape=QFrame.Shape.HLine, styleSheet=_HLINE))

        layout.addWidget(QLabel("互斥选项", styleSheet=_LABEL))

        row = QHBoxLayout()
        row.setSpacing(8)
        self.options_list = QListWidget(minimumHeight=150)

        btn_col = QVBoxLayout()
        btn_col.addWidget(QPushButton("+ 添加选项", clicked=self._add_option))
        btn_col.addWidget(QPushButton("编辑", clicked=self._edit_option))
        btn_col.addWidget(QPushButton("删除", objectName="dangerBtn", clicked=self._delete_option))
        btn_col.addStretch()

        row.addWidget(self.options_list)
        row.addLayout(btn_col)
        layout.addLayout(row)
        layout.addStretch()

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_layout.addWidget(QPushButton("取消", clicked=self.reject))
        btn_layout.addWidget(QPushButton("确定", objectName="primaryBtn", clicked=self._validate_and_accept))
        layout.addLayout(btn_layout)

        if group:
            self.name_input.setText(group.name)
            self.required_check.setChecked(group.required)
            self._options = [ExclusiveOption(id=o.id, name=o.name, weight=o.weight) for o in group.options]
        self._refresh_list()

    def _add_option(self):
        d = ExclusiveOptionEditDialog(self)
        if d.exec() == QDialog.DialogCode.Accepted:
            self._options.append(d.get_result())
            self._refresh_list()

    def _edit_option(self):
        i = self.options_list.currentRow()
        if i < 0:
            QMessageBox.information(self, "提示", "请先选择一个选项")
            return
        d = ExclusiveOptionEditDialog(self, title="编辑选项", option=self._options[i])
        if d.exec() == QDialog.DialogCode.Accepted:
            self._options[i] = d.get_result()
            self._refresh_list()

    def _delete_option(self):
        i = self.options_list.currentRow()
        if i < 0:
            QMessageBox.information(self, "提示", "请先选择一个选项")
            return
        del self._options[i]
        self._refresh_list()

    def _refresh_list(self):
        self.options_list.clear()
        for o in self._options:
            it = QListWidgetItem(f"{o.name} — {o.weight} 分")
            it.setData(Qt.ItemDataRole.UserRole, o.id)
            self.options_list.addItem(it)

    def _validate_and_accept(self):
        if not self.name_input.text().strip():
            QMessageBox.warning(self, "提示", "请输入互斥组名称")
            return
        if len(self._options) < 2:
            QMessageBox.warning(self, "提示", "互斥组至少需要 2 个选项")
            return
        self.accept()

    def get_result(self) -> ExclusiveGroup:
        if self._editing:
            g = ExclusiveGroup(id=self._editing.id, name=self.name_input.text().strip(),
                              required=self.required_check.isChecked(),
                              options=self._options, x=self._editing.x, y=self._editing.y)
        else:
            g = ExclusiveGroup(name=self.name_input.text().strip(),
                              required=self.required_check.isChecked(), options=self._options)
        if g.required and g.options:
            g.selected_id = g.options[0].id
        return g


class ExclusiveOptionEditDialog(QDialog):

    def __init__(self, parent=None, title="添加选项", option: Optional[ExclusiveOption] = None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setFixedSize(360, 240)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)
        self.setStyleSheet(_DIALOG_QSS)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(24, 24, 24, 24)

        layout.addWidget(QLabel("选项名称", styleSheet=_LABEL))
        self.name_input = QLineEdit(placeholderText="例如：上路（高难度）")
        self.name_input.setMinimumHeight(32)
        layout.addWidget(self.name_input)

        layout.addWidget(QLabel("权重分数", styleSheet=_LABEL))
        self.weight_input = QDoubleSpinBox()
        self.weight_input.setMinimumHeight(30)
        self.weight_input.setRange(-999, 9999)
        self.weight_input.setValue(10)
        self.weight_input.setDecimals(0)
        self.weight_input.setSuffix(" 分")
        layout.addWidget(self.weight_input)

        layout.addStretch()

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_layout.addWidget(QPushButton("取消", clicked=self.reject))
        btn_layout.addWidget(QPushButton("确定", objectName="primaryBtn", clicked=self._validate_and_accept))
        layout.addLayout(btn_layout)

        if option:
            self.name_input.setText(option.name)
            self.weight_input.setValue(option.weight)

    def _validate_and_accept(self):
        if not self.name_input.text().strip():
            QMessageBox.warning(self, "提示", "请输入选项名称")
            return
        self.accept()

    def get_result(self) -> ExclusiveOption:
        return ExclusiveOption(name=self.name_input.text().strip(), weight=self.weight_input.value())
