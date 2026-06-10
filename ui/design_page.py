"""设计页面 —— 管理计算器 + 排版画布"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QFrame, QScrollArea,
    QMessageBox, QMenu, QCheckBox, QSpinBox, QSlider,
    QGraphicsView, QGraphicsScene, QGraphicsProxyWidget,
)
from PyQt6.QtCore import Qt, pyqtSignal, QPoint, QTimer, QRectF
from PyQt6.QtGui import QCursor, QMouseEvent, QPainter, QColor, QPen, QFont, QTransform
from typing import List, Optional, Dict
import traceback, sys
from dao.models import Calculator, Component, ExclusiveGroup, ExclusiveOption, ItemType
from ui.dialogs import CalculatorEditDialog, ComponentEditDialog, ExclusiveGroupEditDialog
from server.calculator_server import CalculatorServer

CARD_W = 250  # 与使用页面一致
MARGIN = 16
GRID = 10
SNAP = 10

_S_CARD = "background:#FFFFFF; border:1px solid #E8E8E5; border-radius:6px;"
_S_MENU = "QMenu{background:#FFFFFF; border:1px solid #E8E8E5; border-radius:4px; padding:4px; color:#1C1C1C;} QMenu::item{padding:8px 24px; color:#1C1C1C;} QMenu::item:selected{background:#F0F0EE;}"


class DesignCard(QFrame):
    """设计页面可拖拽+可调整大小的卡片
    所有坐标均为容器内基础坐标（不受视图缩放影响）。
    """
    moved = pyqtSignal(object)

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setMinimumWidth(CARD_W)
        self.setStyleSheet(_S_CARD)
        self._drag = False
        self._resize = False
        self._start_g = QPoint()
        self._start_p = QPoint()
        self._start_w = CARD_W
        self._zoom = 1.0  # 视图缩放因子，仅用于鼠标 delta 转换

    def set_zoom(self, z: float):
        self._zoom = z

    def _make_header(self) -> QWidget:
        h = QWidget()
        h.setFixedHeight(22)
        h.setStyleSheet("background:transparent; border-radius:6px 6px 0 0;")
        h.paintEvent = lambda e: self._paint_header(h)
        h.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        return h

    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self)
        p.setPen(QColor("#D0D0CE"))
        p.setBrush(QColor("#E8E8E5"))
        sz = 12
        p.drawPolygon(
            QPoint(self.width() - sz, self.height()),
            QPoint(self.width(), self.height() - sz),
            QPoint(self.width(), self.height()),
        )
        p.end()

    @staticmethod
    def _paint_header(w):
        p = QPainter(w)
        p.setPen(QColor("#D0D0CE"))
        p.setFont(QFont("Microsoft YaHei", 9))
        p.drawText(8, 14, "⋮⋮ 拖拽  |  ▸ 右下角调整大小")
        p.end()

    def mousePressEvent(self, e: QMouseEvent):
        if e.button() != Qt.MouseButton.LeftButton:
            return super().mousePressEvent(e)
        pos = e.pos()
        if pos.x() >= self.width() - 20 and pos.y() >= self.height() - 20:
            self._resize = True
            self._start_g = e.globalPosition().toPoint()
            self._start_w = self.width()
            self.setCursor(Qt.CursorShape.SizeFDiagCursor)
        elif pos.y() <= 22:
            self._drag = True
            self._start_g = e.globalPosition().toPoint()
            self._start_p = self.pos()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
        else:
            return super().mousePressEvent(e)
        e.accept()

    def _to_container_delta(self, screen_delta: QPoint) -> QPoint:
        """屏幕像素差值转换为容器坐标差值"""
        z = max(0.1, self._zoom)
        return QPoint(int(screen_delta.x() / z), int(screen_delta.y() / z))

    def mouseMoveEvent(self, e: QMouseEvent):
        if self._resize:
            d = self._to_container_delta(e.globalPosition().toPoint() - self._start_g)
            nw = max(120, round((self._start_w + d.x()) / GRID) * GRID)
            self.setFixedWidth(nw)
            pw = self.parentWidget()
            if self.x() + nw + 40 > pw.width():
                pw.setMinimumWidth(self.x() + nw + 80)
        elif self._drag:
            d = self._to_container_delta(e.globalPosition().toPoint() - self._start_g)
            nx = round((self._start_p.x() + d.x()) / GRID) * GRID
            ny = round((self._start_p.y() + d.y()) / GRID) * GRID
            pw = self.parentWidget()
            cw = pw.width()
            nx = MARGIN if abs(nx - MARGIN) <= SNAP else nx
            nx = (cw - self.width() - MARGIN) if abs(nx + self.width() + MARGIN - cw) <= SNAP else nx
            for other in pw.findChildren(DesignCard):
                if other is self or not other.isVisible():
                    continue
                if abs(nx - other.x()) <= SNAP: nx = other.x()
                if abs(nx + self.width() - other.x() - other.width()) <= SNAP:
                    nx = other.x() + other.width() - self.width()
                if abs(ny - other.y()) <= SNAP: ny = other.y()
            self.move(max(0, nx), max(0, ny))
            pw.setMinimumWidth(max(pw.minimumWidth(), self.x() + self.width() + 60))
            pw.setMinimumHeight(max(pw.minimumHeight(), self.y() + self.height() + 60))
        else:
            return super().mouseMoveEvent(e)
        e.accept()

    def mouseReleaseEvent(self, e: QMouseEvent):
        if self._drag or self._resize:
            self._drag = False; self._resize = False
            self.setCursor(Qt.CursorShape.ArrowCursor)
            self.moved.emit(self)
            e.accept()


class CompDesignCard(DesignCard):
    def __init__(self, comp: Component, calc: 'Calculator', parent: QWidget):
        super().__init__(parent)
        self.comp = comp
        self._calc = calc
        l = QVBoxLayout(self)
        l.setContentsMargins(0, 0, 0, 2); l.setSpacing(0)
        l.addWidget(self._make_header())
        type_tags = {ItemType.STANDARD: "", ItemType.STACKABLE: "×", ItemType.CONDITIONAL: "→"}
        row = QHBoxLayout()
        row.setContentsMargins(8, 3, 8, 1)
        tag = type_tags.get(comp.item_type, "")
        if tag:
            row.addWidget(QLabel(tag, styleSheet="font-size:13px; color:#8C8C8C; background:transparent;"))
        row.addWidget(QLabel(comp.name, styleSheet="font-size:13px; color:#1C1C1C; background:transparent;"))
        row.addStretch()
        wt = f"{comp.weight}/次" if comp.item_type == ItemType.STACKABLE else f"{comp.weight}"
        row.addWidget(QLabel(wt, styleSheet="font-size:13px; color:#8C8C8C; background:transparent;"))
        l.addLayout(row)
        if comp.item_type == ItemType.CONDITIONAL and comp.prerequisite_id:
            pre = calc.find_component(comp.prerequisite_id)
            if pre:
                l.addWidget(QLabel(f"  ↑ 前置：{pre.name}",
                            styleSheet="font-size:11px; color:#C4A882; padding:0 8px 2px; background:transparent;"))


class GroupDesignCard(DesignCard):
    def __init__(self, group: ExclusiveGroup, parent: QWidget):
        super().__init__(parent)
        self.group = group
        l = QVBoxLayout(self)
        l.setContentsMargins(0, 0, 0, 2); l.setSpacing(0)
        l.addWidget(self._make_header())
        l.addWidget(QLabel(group.name, styleSheet="font-size:13px; font-weight:500; color:#C4A882; padding:2px 8px; background:transparent;"))
        for o in group.options:
            l.addWidget(QLabel(f"  ○ {o.name}  {o.weight}", styleSheet="font-size:12px; color:#8C8C8C; padding:1px 8px; background:transparent;"))


class LayoutCanvas(QGraphicsView):
    """基于 QGraphicsView 的排版画布 — 缩放通过视图变换实现，所有内容等比缩放"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setStyleSheet("QGraphicsView{background:transparent; border:none;}")
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.NoDrag)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)

        self._scene = QGraphicsScene()
        self.setScene(self._scene)

        # 容器 widget 承载所有卡片
        self._container = QWidget()
        self._container.setMinimumSize(700, 500)
        self._container.setStyleSheet("background:transparent;")
        self._proxy = self._scene.addWidget(self._container)

        self._zoom = 1.0

    def area(self):
        return self._container

    def zoom(self):
        return self._zoom

    def viewport_width(self):
        """可见区域在容器坐标中的宽度"""
        return int(self.viewport().width() / self._zoom)

    def set_zoom(self, factor: float, rebuild_callback=None):
        self._zoom = factor
        self.resetTransform()
        self.scale(factor, factor)
        # 更新所有卡片的 zoom 引用（用于鼠标 delta 转换）
        for card in self.all_cards():
            card.set_zoom(factor)
        if rebuild_callback:
            rebuild_callback()

    def clear(self):
        for c in list(self._container.children()):
            if isinstance(c, DesignCard):
                c.setParent(None)
                c.deleteLater()

    def all_cards(self):
        return [c for c in self._container.children() if isinstance(c, DesignCard)]


class DesignPage(QWidget):
    calculator_changed = pyqtSignal()

    def __init__(self, server: CalculatorServer, parent=None):
        super().__init__(parent)
        self._server = server
        self._calcs: List[Calculator] = []
        self._current: Optional[Calculator] = None
        self._cards: Dict[str, DesignCard] = {}
        self._setup()

    def _setup(self):
        ml = QHBoxLayout(self)
        ml.setContentsMargins(0, 0, 0, 0); ml.setSpacing(0)

        # === 左栏 ===
        left = QWidget()
        left.setFixedWidth(200)
        ll = QVBoxLayout(left)
        ll.setContentsMargins(16, 16, 12, 16); ll.setSpacing(10)
        ll.addWidget(QLabel("计算器", styleSheet="font-size:15px; font-weight:500; color:#1C1C1C; background:transparent;"))
        self.calc_list = QListWidget()
        self.calc_list.setSpacing(2)
        self.calc_list.currentRowChanged.connect(self._on_calc_select)
        self.calc_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.calc_list.customContextMenuRequested.connect(self._calc_menu)
        ll.addWidget(self.calc_list, stretch=1)
        bl = QHBoxLayout(); bl.setSpacing(6)
        bl.addWidget(QPushButton("+ 新建", clicked=self._add_calc))
        bl.addWidget(QPushButton("删除", objectName="dangerBtn", clicked=self._del_calc))
        ll.addLayout(bl)
        ml.addWidget(left)

        ml.addWidget(QFrame(frameShape=QFrame.Shape.VLine, styleSheet="background:#E8E8E5; max-width:1px;"))

        # === 右栏：排版画布 ===
        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(16, 16, 16, 16); rl.setSpacing(10)

        hh = QHBoxLayout()
        hh.addWidget(QLabel("排版画布", styleSheet="font-size:15px; font-weight:500; color:#1C1C1C; background:transparent;"))
        hh.addStretch()
        hh.addWidget(QLabel("缩放:", styleSheet="font-size:12px; color:#8C8C8C; background:transparent;"))
        btn_zm_out = QPushButton("−")
        btn_zm_out.setFixedSize(24, 24)
        btn_zm_out.setStyleSheet("QPushButton{font-size:14px; font-weight:bold; padding:0;}")
        btn_zm_out.clicked.connect(lambda: self._zoom_step(-10))
        hh.addWidget(btn_zm_out)
        self.zoom_slider = QSlider(Qt.Orientation.Horizontal)
        self.zoom_slider.setRange(50, 200)
        self.zoom_slider.setValue(100)
        self.zoom_slider.setFixedWidth(100)
        self.zoom_slider.valueChanged.connect(self._on_zoom)
        hh.addWidget(self.zoom_slider)
        btn_zm_in = QPushButton("+")
        btn_zm_in.setFixedSize(24, 24)
        btn_zm_in.setStyleSheet("QPushButton{font-size:14px; font-weight:bold; padding:0;}")
        btn_zm_in.clicked.connect(lambda: self._zoom_step(10))
        hh.addWidget(btn_zm_in)
        self.zoom_label = QLabel("100%", styleSheet="font-size:12px; color:#1C1C1C; background:transparent; min-width:35px;")
        hh.addWidget(self.zoom_label)
        hh.addWidget(QPushButton("自动排列", clicked=self._auto))
        hh.addWidget(QPushButton("+ 部件", clicked=lambda: self._safe(self._add_comp)))
        hh.addWidget(QPushButton("+ 互斥组", clicked=lambda: self._safe(self._add_group)))
        rl.addLayout(hh)

        self.canvas = LayoutCanvas()
        rl.addWidget(self.canvas, stretch=1)

        self.empty = QLabel("← 新建或选择一个计算器\n然后添加部件并拖拽排版",
                            alignment=Qt.AlignmentFlag.AlignCenter,
                            styleSheet="font-size:15px; color:#BFBFBF; background:transparent;")
        rl.addWidget(self.empty, stretch=1)
        self.canvas.setVisible(False)

        ml.addWidget(right, stretch=1)

    def _on_zoom(self, val: int):
        z = val / 100.0
        self.zoom_label.setText(f"{val}%")
        self.canvas.set_zoom(z)

    def _zoom_step(self, delta: int):
        cur = self.zoom_slider.value()
        new_val = max(50, min(200, cur + delta))
        self.zoom_slider.setValue(new_val)

    def _safe(self, fn, *a):
        try:
            fn(*a)
        except Exception as e:
            print(f"[DesignPage] {e}", file=sys.stderr)
            traceback.print_exc()

    # ===== 数据 =====
    def set_calculators(self, calcs: List[Calculator]):
        self._calcs = calcs
        self._refresh_list()
        if calcs:
            self.calc_list.setCurrentRow(0)
        else:
            self._current = None; self._show_empty()

    def _refresh_list(self):
        self.calc_list.blockSignals(True); self.calc_list.clear()
        for c in self._calcs:
            it = QListWidgetItem(c.name); it.setData(Qt.ItemDataRole.UserRole, c.id)
            self.calc_list.addItem(it)
        self.calc_list.blockSignals(False)

    def _on_calc_select(self, row: int):
        if row < 0 or row >= len(self._calcs):
            self._current = None; self._show_empty(); return
        self._current = self._calcs[row]
        self._rebuild_canvas()

    def _rebuild_canvas(self):
        self.canvas.clear(); self._cards.clear()
        if not self._current:
            self._show_empty(); return
        self.empty.setVisible(False); self.canvas.setVisible(True)

        z = self.canvas.zoom()
        area = self.canvas.area()
        for comp in self._current.components:
            card = CompDesignCard(comp, self._current, area)
            card.set_zoom(z)
            card.moved.connect(lambda c=card: self._on_moved(c))
            card.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            card.customContextMenuRequested.connect(lambda pos, c=comp: self._comp_menu(pos, c))
            card.move(int(comp.x), int(comp.y))
            if comp.w > 0: card.setFixedWidth(int(comp.w))
            card.show()
            self._cards[comp.id] = card

        for group in self._current.exclusive_groups:
            card = GroupDesignCard(group, area)
            card.set_zoom(z)
            card.moved.connect(lambda c=card: self._on_moved(c))
            card.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            card.customContextMenuRequested.connect(lambda pos, g=group: self._group_menu(pos, g))
            card.move(int(group.x), int(group.y))
            if group.w > 0: card.setFixedWidth(int(group.w))
            card.show()
            self._cards[group.id] = card

        # 扩展画布
        area = self.canvas.area()
        max_x, max_y = 700, 500
        for card in area.findChildren(DesignCard):
            r = card.geometry()
            max_x = max(max_x, r.right() + 40)
            max_y = max(max_y, r.bottom() + 40)
        area.setMinimumSize(max_x, max_y)

        # 首次自动排版
        all_zero = all(c.x == 0 and c.y == 0 for c in self._current.components)
        all_zero = all_zero and all(g.x == 0 and g.y == 0 for g in self._current.exclusive_groups)
        if all_zero and (self._current.components or self._current.exclusive_groups):
            QTimer.singleShot(50, self._auto)

    def _show_empty(self):
        self.canvas.setVisible(False); self.empty.setVisible(True)

    def _on_moved(self, card: DesignCard):
        """拖拽/缩放结束 — 所有坐标已是容器基础坐标，直接保存"""
        if isinstance(card, CompDesignCard):
            card.comp.x, card.comp.y = float(card.x()), float(card.y())
            card.comp.w = float(card.width())
        else:
            card.group.x, card.group.y = float(card.x()), float(card.y())
            card.group.w = float(card.width())
        self._server.save_calculators(self._calcs)
        self.calculator_changed.emit()

    # ===== 计算器管理 =====
    def _add_calc(self):
        d = CalculatorEditDialog(self)
        if d.exec() == CalculatorEditDialog.DialogCode.Accepted:
            n, desc = d.get_result()
            self._calcs.append(Calculator(name=n, description=desc))
            self._refresh_list()
            self.calc_list.setCurrentRow(len(self._calcs) - 1)
            self._server.save_calculators(self._calcs)
            self.calculator_changed.emit()

    def _del_calc(self):
        i = self.calc_list.currentRow()
        if i < 0: return QMessageBox.information(self, "提示", "请先选择计算器")
        if QMessageBox.question(self, "确认", f"删除「{self._calcs[i].name}」？") == QMessageBox.StandardButton.Yes:
            del self._calcs[i]; self._refresh_list()
            if self._calcs:
                self.calc_list.setCurrentRow(min(i, len(self._calcs) - 1))
            else:
                self._current = None; self._show_empty()
            self._server.save_calculators(self._calcs); self.calculator_changed.emit()

    def _calc_menu(self, pos):
        it = self.calc_list.itemAt(pos)
        if not it: return
        cid = it.data(Qt.ItemDataRole.UserRole)
        calc = next((c for c in self._calcs if c.id == cid), None)
        if not calc: return
        m = QMenu(self); m.setStyleSheet(_S_MENU); ra = m.addAction("重命名")
        if m.exec(QCursor.pos()) == ra:
            d = CalculatorEditDialog(self, "重命名", calc.name, calc.description)
            if d.exec() == CalculatorEditDialog.DialogCode.Accepted:
                calc.name, calc.description = d.get_result()
                self._refresh_list(); self._server.save_calculators(self._calcs); self.calculator_changed.emit()

    # ===== 部件/组管理 =====
    def _comp_menu(self, pos, comp: Component):
        m = QMenu(self); m.setStyleSheet(_S_MENU)
        edit_a = m.addAction("编辑")
        del_a = m.addAction("删除")
        a = m.exec(self._cards[comp.id].mapToGlobal(pos))
        if a == edit_a:
            self._edit_comp(comp)
        elif a == del_a:
            self._del_comp(comp)

    def _group_menu(self, pos, group: ExclusiveGroup):
        m = QMenu(self); m.setStyleSheet(_S_MENU)
        edit_a = m.addAction("编辑")
        del_a = m.addAction("删除")
        a = m.exec(self._cards[group.id].mapToGlobal(pos))
        if a == edit_a:
            self._edit_group(group)
        elif a == del_a:
            self._del_group(group)

    def _add_comp(self):
        if not self._current: return QMessageBox.information(self, "提示", "请先选择计算器")
        d = ComponentEditDialog(self, "添加部件", all_components=self._current.components)
        if d.exec() == ComponentEditDialog.DialogCode.Accepted:
            c = d.get_result()
            self._current.components.append(c)
            self._rebuild_canvas(); self._server.save_calculators(self._calcs); self.calculator_changed.emit()

    def _edit_comp(self, comp: Component):
        d = ComponentEditDialog(self, "编辑部件", component=comp, all_components=self._current.components)
        if d.exec() == ComponentEditDialog.DialogCode.Accepted:
            nc = d.get_result()
            comp.name, comp.weight, comp.item_type, comp.prerequisite_id = nc.name, nc.weight, nc.item_type, nc.prerequisite_id
            self._rebuild_canvas(); self._server.save_calculators(self._calcs); self.calculator_changed.emit()

    def _del_comp(self, comp: Component):
        if QMessageBox.question(self, "确认", f"删除「{comp.name}」？") == QMessageBox.StandardButton.Yes:
            for c in self._current.components:
                if c.prerequisite_id == comp.id: c.prerequisite_id = None
            self._current.components.remove(comp)
            self._rebuild_canvas(); self._server.save_calculators(self._calcs); self.calculator_changed.emit()

    def _add_group(self):
        if not self._current: return QMessageBox.information(self, "提示", "请先选择计算器")
        d = ExclusiveGroupEditDialog(self, "添加互斥组")
        if d.exec() == ExclusiveGroupEditDialog.DialogCode.Accepted:
            self._current.exclusive_groups.append(d.get_result())
            self._rebuild_canvas(); self._server.save_calculators(self._calcs); self.calculator_changed.emit()

    def _edit_group(self, group: ExclusiveGroup):
        d = ExclusiveGroupEditDialog(self, "编辑互斥组", group=group)
        if d.exec() == ExclusiveGroupEditDialog.DialogCode.Accepted:
            ng = d.get_result()
            group.name, group.required, group.options, group.selected_id = ng.name, ng.required, ng.options, ng.selected_id
            self._rebuild_canvas(); self._server.save_calculators(self._calcs); self.calculator_changed.emit()

    def _del_group(self, group: ExclusiveGroup):
        if QMessageBox.question(self, "确认", f"删除「{group.name}」？") == QMessageBox.StandardButton.Yes:
            self._current.exclusive_groups.remove(group)
            self._rebuild_canvas(); self._server.save_calculators(self._calcs); self.calculator_changed.emit()

    # ===== 自动排版 =====
    def _auto(self):
        if not self._current: return
        calc = self._current
        children = {}
        for c in calc.components:
            if c.prerequisite_id:
                children.setdefault(c.prerequisite_id, []).append(c.id)
        all_kids = set()
        for v in children.values(): all_kids.update(v)

        cols = []
        placed = set()

        def walk(comp, col):
            col.append(comp); placed.add(comp.id)
            for kid in children.get(comp.id, []):
                child = calc.find_component(kid)
                if child and child.id not in placed: walk(child, col)

        for c in calc.components:
            if c.id not in all_kids and c.id not in placed:
                col = []; walk(c, col); cols.append(col)
        for c in calc.components:
            if c.id not in placed: cols.append([c])
        for g in calc.exclusive_groups:
            cols.append([g])

        cols_per = max(1, (self.canvas.viewport_width() - 2 * MARGIN) // (CARD_W + 20))
        cx, cy = MARGIN, MARGIN
        row_h, ci = 0, 0

        def hh(obj):
            if isinstance(obj, Component): return 62
            n = len(obj.options) + (0 if obj.required else 1); return 44 + n * 22

        for col in cols:
            iy = cy
            for obj in col:
                obj.x = float(cx); obj.y = float(iy)
                card = self._cards.get(obj.id)
                if card: card.move(cx, iy)
                iy += hh(obj) + 8
            row_h = max(row_h, iy - cy)
            ci += 1; cx += CARD_W + 20
            if ci >= cols_per:
                cx = MARGIN; cy += row_h + 14; row_h = 0; ci = 0

        area = self.canvas.area()
        area.setMinimumSize(max(700, MARGIN + min(len(cols), cols_per) * (CARD_W + 20) + 40),
                            max(500, cy + row_h + 40))
        self._server.save_calculators(self._calcs); self.calculator_changed.emit()

    @property
    def calculators(self): return self._calcs
    @property
    def current_calculator(self): return self._current
