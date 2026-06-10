"""主窗口 —— 页面切换、导入导出、错误恢复"""

import traceback
import sys
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QStackedWidget, QLabel, QFileDialog, QMessageBox, QFrame,
    QButtonGroup,
)
from PyQt6.QtCore import Qt
from server.calculator_server import CalculatorServer
from ui.styles import NAV_BTN_STYLE
from ui.design_page import DesignPage
from ui.use_page import UsePage


class MainWindow(QMainWindow):

    def __init__(self, server: CalculatorServer):
        super().__init__()
        self._server = server
        self.setWindowTitle("for calculate")
        self.setMinimumSize(960, 640)
        self.resize(1100, 720)

        # 加载数据（带错误恢复）
        try:
            self._calculators = self._server.load_calculators()
        except Exception as e:
            print(f"[MainWindow] 加载数据失败: {e}", file=sys.stderr)
            traceback.print_exc()
            self._calculators = self._server.create_sample_calculators()

        self._setup_ui()

        # 初始化页面数据
        try:
            self.design_page.set_calculators(self._calculators)
            self.use_page.set_calculators(self._calculators)
        except Exception as e:
            print(f"[MainWindow] 初始化页面失败: {e}", file=sys.stderr)
            traceback.print_exc()

        self.design_page.calculator_changed.connect(self._on_data_changed)
        self.use_page.calculator_changed.connect(self._on_data_changed)

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ===== 导航栏 =====
        nav_bar = QWidget()
        nav_bar.setObjectName("navBar")
        nav_bar.setFixedHeight(52)
        nav_bar.setStyleSheet("background-color: #FFFFFF; border-bottom: 1px solid #E8E8E5;")
        nav_layout = QHBoxLayout(nav_bar)
        nav_layout.setContentsMargins(20, 0, 20, 0)
        nav_layout.setSpacing(0)

        title = QLabel("for calculate")
        title.setStyleSheet("font-size: 15px; font-weight: 500; color: #1C1C1C; background: transparent;")
        nav_layout.addWidget(title)
        nav_layout.addSpacing(32)

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)

        self.btn_design = QPushButton("设计页面")
        self.btn_design.setCheckable(True)
        self.btn_design.setChecked(True)
        self.btn_design.setStyleSheet(NAV_BTN_STYLE)
        self.btn_design.clicked.connect(lambda: self._switch_page(0))
        nav_layout.addWidget(self.btn_design)

        self.btn_use = QPushButton("使用页面")
        self.btn_use.setCheckable(True)
        self.btn_use.setStyleSheet(NAV_BTN_STYLE)
        self.btn_use.clicked.connect(lambda: self._switch_page(1))
        nav_layout.addWidget(self.btn_use)

        self.nav_group.addButton(self.btn_design, 0)
        self.nav_group.addButton(self.btn_use, 1)

        nav_layout.addStretch()

        self.import_btn = QPushButton("导入")
        self.import_btn.clicked.connect(self._import_calculator)
        nav_layout.addWidget(self.import_btn)

        self.export_btn = QPushButton("导出")
        self.export_btn.clicked.connect(self._export_calculator)
        nav_layout.addWidget(self.export_btn)

        main_layout.addWidget(nav_bar)

        # ===== 页面栈 =====
        self.stack = QStackedWidget()
        self.stack.setStyleSheet("background: transparent;")
        self.design_page = DesignPage(self._server)
        self.use_page = UsePage(self._server)
        self.stack.addWidget(self.design_page)
        self.stack.addWidget(self.use_page)
        main_layout.addWidget(self.stack, stretch=1)

    def _switch_page(self, index: int):
        try:
            self.stack.setCurrentIndex(index)
            if index == 1:
                self.use_page.set_calculators(self._calculators)
                current = self.design_page.current_calculator
                if current:
                    self.use_page.set_current_calculator_by_id(current.id)
        except Exception as e:
            print(f"[MainWindow] 页面切换失败: {e}", file=sys.stderr)
            traceback.print_exc()
            QMessageBox.warning(self, "错误", f"页面切换时出错：{e}")

    def _on_data_changed(self):
        """仅在计算器结构变更时同步（不触发完整重建）"""
        try:
            self._calculators = self.design_page.calculators
            # 只更新引用和选择器，不做全量 rebuild（避免打断用户操作）
            self.use_page._calcs = self._calculators
            # 更新下拉选择器
            self.use_page._sel.blockSignals(True)
            cur_id = self.use_page._sel.currentData()
            self.use_page._sel.clear()
            for c in self._calculators:
                self.use_page._sel.addItem(c.name, c.id)
            # 恢复选中
            if cur_id:
                for i in range(self.use_page._sel.count()):
                    if self.use_page._sel.itemData(i) == cur_id:
                        self.use_page._sel.setCurrentIndex(i)
                        break
            self.use_page._sel.blockSignals(False)
        except Exception as e:
            print(f"[MainWindow] 数据同步失败: {e}", file=sys.stderr)

    def _export_calculator(self):
        try:
            calc = (
                self.design_page.current_calculator
                if self.stack.currentIndex() == 0
                else self.use_page.current_calculator
            )
            if not calc:
                QMessageBox.information(self, "提示", "请先选择一个计算器再导出")
                return
            filepath, _ = QFileDialog.getSaveFileName(
                self, "导出计算器", f"{calc.name}.json", "JSON 文件 (*.json)",
            )
            if not filepath:
                return
            self._server.export_calculator(calc, filepath)
            QMessageBox.information(self, "导出成功", f"计算器已导出到：\n{filepath}")
        except Exception as e:
            QMessageBox.warning(self, "导出失败", str(e))

    def _import_calculator(self):
        try:
            filepath, _ = QFileDialog.getOpenFileName(
                self, "导入计算器", "", "JSON 文件 (*.json)",
            )
            if not filepath:
                return
            calc = self._server.import_calculator(filepath)
            self._calculators.append(calc)
            self.design_page.set_calculators(self._calculators)
            self.use_page.set_calculators(self._calculators)
            self._server.save_calculators(self._calculators)
            QMessageBox.information(
                self, "导入成功",
                f"计算器「{calc.name}」已导入\n"
                f"（含 {len(calc.components)} 个部件，{len(calc.exclusive_groups)} 个互斥组）"
            )
            self._switch_page(0)
        except Exception as e:
            QMessageBox.warning(self, "导入失败", f"无法导入文件：\n{str(e)}")

    def closeEvent(self, event):
        try:
            self._server.save_calculators(self._calculators)
        except Exception as e:
            print(f"[MainWindow] 保存失败: {e}", file=sys.stderr)
        super().closeEvent(event)
