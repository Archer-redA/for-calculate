"""使用页面 —— 固定布局 + 生动连线 + 实时计分"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QCheckBox, QRadioButton, QSpinBox, QFrame, QScrollArea,
    QProgressBar, QButtonGroup, QComboBox, QSlider,
    QGraphicsView, QGraphicsScene, QGraphicsProxyWidget,
    QGraphicsPathItem,
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QPointF, QRectF
from PyQt6.QtGui import (
    QPainter, QColor, QPen, QFont, QPainterPath, QTransform,
    QBrush,
)
from typing import List, Optional, Dict
from dao.models import Calculator, Component, ExclusiveGroup, ItemType
from dao.score_engine import ScoreResult
from server.calculator_server import CalculatorServer
import traceback, sys, math

CARD_W = 250

_C_SUB    = "font-size:13px; color:#8C8C8C; background:transparent;"
_C_BOLD   = "font-size:14px; font-weight:500; color:#1C1C1C; background:transparent;"
_C_TITLE  = "font-size:13px; font-weight:500; color:#C4A882; background:transparent; padding:0 12px 2px;"
_C_W      = "font-size:14px; color:#8C8C8C; background:transparent;"
_C_CARD   = "background:#FFFFFF; border:1px solid #E8E8E5; border-radius:6px;"

# ==================== 计数器控件 ====================

class CounterBox(QWidget):
    """带 −/+ 按钮的计数器（无需手动缩放，QGraphicsView 统一缩放）"""
    value_changed = pyqtSignal(int)

    def __init__(self, value: int = 0, parent=None):
        super().__init__(parent)
        self._val = value

        l = QHBoxLayout(self)
        l.setContentsMargins(0, 0, 0, 0); l.setSpacing(2)

        btn_font = QFont("Microsoft YaHei")
        btn_font.setPixelSize(16)

        self.btn_minus = QPushButton("−")
        self.btn_minus.setFixedSize(28, 28)
        self.btn_minus.setFont(btn_font)
        self.btn_minus.setStyleSheet(
            "QPushButton{background:#FFFFFF; border:1px solid #E8E8E5; border-radius:4px; color:#1C1C1C; padding:0;}"
            "QPushButton:hover{background:#F5F5F4; border-color:#2C2C2C; padding:0;}"
        )
        self.btn_minus.clicked.connect(self._dec)

        self.lbl = QLabel(str(value))
        self.lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl.setFixedWidth(40)
        lbl_font = QFont("Microsoft YaHei")
        lbl_font.setPixelSize(14)
        self.lbl.setFont(lbl_font)
        self.lbl.setStyleSheet("font-size:14px; color:#1C1C1C; background:transparent;")

        self.btn_plus = QPushButton("+")
        self.btn_plus.setFixedSize(28, 28)
        self.btn_plus.setFont(btn_font)
        self.btn_plus.setStyleSheet(
            "QPushButton{background:#FFFFFF; border:1px solid #E8E8E5; border-radius:4px; color:#1C1C1C; padding:0;}"
            "QPushButton:hover{background:#F5F5F4; border-color:#2C2C2C; padding:0;}"
        )
        self.btn_plus.clicked.connect(self._inc)

        l.addWidget(self.btn_minus)
        l.addWidget(self.lbl)
        l.addWidget(self.btn_plus)

    def _inc(self):
        self._val += 1
        self.lbl.setText(str(self._val))
        self.value_changed.emit(self._val)

    def _dec(self):
        if self._val > 0:
            self._val -= 1
            self.lbl.setText(str(self._val))
            self.value_changed.emit(self._val)

    def value(self) -> int:
        return self._val

    def setValue(self, v: int):
        self._val = v
        self.lbl.setText(str(v))


# ==================== 固定部件卡片 ====================

class UseCompCard(QFrame):
    def __init__(self, comp: Component, calc: Calculator, parent: QWidget):
        super().__init__(parent)
        self.comp = comp
        self._calc = calc
        w = int(comp.w) if comp.w > 0 else CARD_W
        self.setFixedWidth(w)
        self.setStyleSheet(_C_CARD)
        self._build()

    def _update_cond(self):
        if self.comp.item_type != ItemType.CONDITIONAL:
            return
        met = self._prereq()
        self.cb.setEnabled(met)
        if not met:
            self.cb.blockSignals(True); self.cb.setChecked(False); self.comp.checked = False; self.cb.blockSignals(False)
            self.cb.setText(f"{self.comp.name}  ⊘")
            self.cb.setStyleSheet("font-size:14px; color:#BFBFBF; background:transparent; spacing:5px;")
        else:
            self.cb.setText(self.comp.name)
            self.cb.setStyleSheet("font-size:14px; color:#1C1C1C; background:transparent; spacing:5px;")

    def _prereq(self):
        """递归检查完整前置依赖链（支持任意深度）"""
        if not self.comp.prerequisite_id:
            return True
        return self._prereq_chain(self.comp.prerequisite_id, set())

    def _prereq_chain(self, cid, visited):
        if cid in visited:
            return True  # 防止循环依赖
        visited.add(cid)
        comp = self._calc.find_component(cid)
        if not comp:
            return True
        if not comp.checked:
            return False
        if comp.prerequisite_id:
            return self._prereq_chain(comp.prerequisite_id, visited)
        return True

    def _build(self):
        l = QVBoxLayout(self)
        l.setContentsMargins(0, 0, 0, 0); l.setSpacing(0)

        bar = QWidget()
        bar.setFixedHeight(26)
        bar.setStyleSheet("background:transparent; border-radius:6px 6px 0 0;")
        bl = QHBoxLayout(bar); bl.setContentsMargins(8, 0, 8, 0)
        type_tags = {ItemType.STANDARD: "", ItemType.STACKABLE: "×", ItemType.CONDITIONAL: "→"}
        tag = type_tags.get(self.comp.item_type, "")
        if tag:
            bl.addWidget(QLabel(tag, styleSheet="font-size:12px; color:#8C8C8C; background:transparent;"))
        bl.addWidget(QLabel(self.comp.name, styleSheet="font-size:12px; color:#8C8C8C; background:transparent;"))
        bl.addStretch()
        l.addWidget(bar)

        content = QWidget(); content.setStyleSheet("background:transparent;")
        cl = QHBoxLayout(content)
        cl.setContentsMargins(4, 2, 4, 2); cl.setSpacing(4)

        if self.comp.item_type == ItemType.STACKABLE:
            cl.addStretch()
            self.counter = CounterBox(value=self.comp.count)
            cl.addWidget(self.counter)
            self.score_lbl = QLabel(f"= {self.comp.weight * self.comp.count}", styleSheet=_C_W)
            cl.addWidget(self.score_lbl)
        else:
            self.cb = QCheckBox(self.comp.name)
            self.cb.setChecked(self.comp.checked)
            self.cb.setStyleSheet("font-size:14px; color:#1C1C1C; background:transparent; spacing:5px;")
            cl.addWidget(self.cb, stretch=1)
            cl.addWidget(QLabel(f"{self.comp.weight} 分", styleSheet=_C_W))
            if self.comp.item_type == ItemType.CONDITIONAL:
                self._update_cond()

        l.addWidget(content)


class UseGroupCard(QFrame):
    selection_changed = pyqtSignal()

    def __init__(self, group: ExclusiveGroup, parent: QWidget):
        super().__init__(parent)
        self.group = group
        w = int(group.w) if group.w > 0 else CARD_W
        self.setFixedWidth(w)
        self.setStyleSheet(_C_CARD)
        self._build()

    def _build(self):
        l = QVBoxLayout(self)
        l.setContentsMargins(0, 0, 0, 0); l.setSpacing(0)

        bar = QWidget()
        bar.setFixedHeight(26)
        bar.setStyleSheet("background:transparent; border-radius:6px 6px 0 0;")
        bl = QHBoxLayout(bar); bl.setContentsMargins(8, 0, 8, 0)
        bl.addWidget(QLabel(self.group.name, styleSheet="font-size:12px; color:#8C8C8C; background:transparent;"))
        bl.addStretch()
        l.addWidget(bar)

        l.addWidget(QLabel(f"{'必选一项' if self.group.required else '可选'}",
                           styleSheet="font-size:12px; color:#C4A882; padding:1px 8px; background:transparent;"))

        self._bg = QButtonGroup(self); self._bg.setExclusive(True)

        if not self.group.required:
            nr = QRadioButton("不选择", checked=(self.group.selected_id is None))
            nr.setStyleSheet("font-size:14px; color:#8C8C8C; background:transparent; padding:1px 8px;")
            nr.toggled.connect(lambda ch: self._sel(None, ch))
            self._bg.addButton(nr, -1); l.addWidget(nr)

        for o in self.group.options:
            ow = QWidget(); ow.setStyleSheet("background:transparent;")
            ol = QHBoxLayout(ow)
            ol.setContentsMargins(0, 1, 8, 1); ol.setSpacing(6)
            rb = QRadioButton(o.name, checked=(o.id == self.group.selected_id))
            rb.setStyleSheet("font-size:14px; color:#1C1C1C; background:transparent; padding:1px 0;")
            rb.toggled.connect(lambda ch, oid=o.id: self._sel(oid, ch))
            self._bg.addButton(rb); ol.addWidget(rb); ol.addStretch()
            ol.addWidget(QLabel(f"{o.weight} 分", styleSheet=_C_W)); l.addWidget(ow)

    def _sel(self, oid, ch):
        if ch:
            self.group.selected_id = oid
            self.selection_changed.emit()


# ==================== 连线场景 ====================

class UseCanvas(QGraphicsView):
    """基于 QGraphicsView 的使用画布 — 统一缩放 + 连线"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setStyleSheet("QGraphicsView{background:transparent; border:none;}")
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)

        self._scene = QGraphicsScene()
        self.setScene(self._scene)

        # 容器 widget
        self._container = QWidget()
        self._container.setMinimumSize(800, 600)
        self._container.setStyleSheet("background:transparent;")
        self._proxy = self._scene.addWidget(self._container)

        self._zoom = 1.0

        # 连线项
        self._line_items: List[QGraphicsPathItem] = []
        self._lock_items: List[QGraphicsPathItem] = []

        # 动画定时器
        self._tick = 0
        self._anim = QTimer(self, interval=40, timeout=self._on_tick)
        self._anim.start()

        # 卡片引用（用于画连线）
        self._comp_cards: List[UseCompCard] = []

    def _on_tick(self):
        self._tick += 1
        self._redraw_lines()

    def area(self):
        return self._container

    def zoom(self):
        return self._zoom

    def set_zoom(self, factor: float):
        self._zoom = factor
        self.resetTransform()
        self.scale(factor, factor)

    def clear(self):
        for c in list(self._container.children()):
            if isinstance(c, (UseCompCard, UseGroupCard)):
                c.setParent(None)
                c.deleteLater()
        self._comp_cards = []
        self._clear_lines()

    def sync_cards(self):
        self._comp_cards = [c for c in self._container.children() if isinstance(c, UseCompCard)]

    def _clear_lines(self):
        for item in self._line_items:
            self._scene.removeItem(item)
        for item in self._lock_items:
            self._scene.removeItem(item)
        self._line_items.clear()
        self._lock_items.clear()

    def _redraw_lines(self):
        self._clear_lines()
        if not self._comp_cards:
            return

        for card in self._comp_cards:
            c = card.comp
            if c.item_type != ItemType.CONDITIONAL or not c.prerequisite_id:
                continue
            pre = None
            for pc in self._comp_cards:
                if pc.comp.id == c.prerequisite_id:
                    pre = pc; break
            if not pre:
                continue

            # 卡片在容器中的坐标
            dx = card.x() + card.width()/2 - (pre.x() + pre.width()/2)
            dy = card.y() - (pre.y() + pre.height())
            overlap_x = abs(dx) < (pre.width() + card.width()) / 2

            if dy > 0 and overlap_x:
                x1 = pre.x() + pre.width() / 2
                y1 = pre.y() + pre.height()
                x2 = card.x() + card.width() / 2
                y2 = card.y()
                ctrl = abs(y2 - y1) * 0.4
                path = QPainterPath()
                path.moveTo(x1, y1)
                path.cubicTo(x1, y1 + ctrl, x2, y2 - ctrl, x2, y2)
            elif dx > 0:
                x1 = pre.x() + pre.width()
                y1 = pre.y() + pre.height() / 2
                x2 = card.x()
                y2 = card.y() + card.height() / 2
                ctrl = abs(x2 - x1) * 0.4
                path = QPainterPath()
                path.moveTo(x1, y1)
                path.cubicTo(x1 + ctrl, y1, x2 - ctrl, y2, x2, y2)
            else:
                x1 = pre.x()
                y1 = pre.y() + pre.height() / 2
                x2 = card.x() + card.width()
                y2 = card.y() + card.height() / 2
                ctrl = abs(x2 - x1) * 0.4
                path = QPainterPath()
                path.moveTo(x1, y1)
                path.cubicTo(x1 - ctrl, y1, x2 + ctrl, y2, x2, y2)

            prereq_met = pre.comp.checked

            if prereq_met:
                color = QColor("#7C8C7A")
                pen = QPen(color, 2)
                pen.setStyle(Qt.PenStyle.CustomDashLine)
                pen.setDashPattern([8, 4])
                pen.setDashOffset(-self._tick * 2)
            else:
                pen = QPen(QColor("#D0D0CE"), 1.5, Qt.PenStyle.DashLine)

            line_item = self._scene.addPath(path, pen)
            line_item.setZValue(0)
            self._line_items.append(line_item)

            # 中点画锁/勾
            mid_x = (x1 + x2) / 2
            mid_y = (y1 + y2) / 2
            r = 14
            circle_path = QPainterPath()
            circle_path.addEllipse(QPointF(mid_x, mid_y), r, r)

            if prereq_met:
                circle_pen = QPen(Qt.PenStyle.NoPen)
                circle_brush = QBrush(QColor(124, 140, 122, 40))
                cir = self._scene.addPath(circle_path, circle_pen, circle_brush)
                cir.setZValue(1)
                self._lock_items.append(cir)

                check_text = self._scene.addText("✓", QFont("Microsoft YaHei", 16))
                check_text.setDefaultTextColor(QColor("#7C8C7A"))
                check_text.setPos(mid_x - 7, mid_y - 8)
                check_text.setZValue(2)
                self._lock_items.append(check_text)
            else:
                circle_pen = QPen(Qt.PenStyle.NoPen)
                circle_brush = QBrush(QColor(200, 200, 200, 50))
                cir = self._scene.addPath(circle_path, circle_pen, circle_brush)
                cir.setZValue(1)
                self._lock_items.append(cir)

                lock_text = self._scene.addText("✕", QFont("Microsoft YaHei", 16))
                lock_text.setDefaultTextColor(QColor("#B0B0B0"))
                lock_text.setPos(mid_x - 7, mid_y - 8)
                lock_text.setZValue(2)
                self._lock_items.append(lock_text)

    def add_card(self, card: QWidget, x, y, w=0):
        card.setParent(self._container)
        card.move(int(x), int(y))
        if w > 0: card.setFixedWidth(int(w))
        card.show()
        r = card.geometry()
        self._container.setMinimumWidth(max(self._container.minimumWidth(), r.right() + 40))
        self._container.setMinimumHeight(max(self._container.minimumHeight(), r.bottom() + 40))

    def finalize_layout(self):
        """扩展场景矩形 + 居中视图，留出平移空间"""
        cr = self._container.geometry()
        pad = 300
        self._scene.setSceneRect(
            cr.x() - pad, cr.y() - pad,
            cr.width() + 2 * pad, cr.height() + 2 * pad
        )
        c = cr.center()
        self.centerOn(float(c.x()), float(c.y()))


# ==================== 分数面板 ====================

class ScoreWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background:#FFFFFF; border:1px solid #E8E8E5; border-radius:6px;")
        self._cur = 0; self._disp = 0
        self._t = QTimer(self, interval=16, timeout=self._tick)

        l = QVBoxLayout(self); l.setContentsMargins(32, 28, 32, 28); l.setSpacing(12)
        l.setAlignment(Qt.AlignmentFlag.AlignCenter)
        l.addWidget(QLabel("总 分", alignment=Qt.AlignmentFlag.AlignCenter,
                           styleSheet="font-size:14px; color:#8C8C8C; background:transparent;"))
        self._lbl = QLabel("0", alignment=Qt.AlignmentFlag.AlignCenter,
                           styleSheet="font-size:56px; font-weight:200; color:#1C1C1C; background:transparent;")
        l.addWidget(self._lbl)
        l.addWidget(QLabel("分", alignment=Qt.AlignmentFlag.AlignCenter,
                           styleSheet="font-size:18px; font-weight:300; color:#8C8C8C; background:transparent;"))
        self._bar = QProgressBar(); self._bar.setFixedWidth(220)
        l.addLayout(self._c(self._bar))
        self._stat = QLabel("已勾 0 / 0", alignment=Qt.AlignmentFlag.AlignCenter, styleSheet=_C_SUB)
        l.addWidget(self._stat)

    @staticmethod
    def _c(w):
        b = QHBoxLayout(); b.addStretch(); b.addWidget(w); b.addStretch(); return b

    def set_score(self, r: ScoreResult, animated=True):
        tgt = r.total
        if animated and tgt != self._disp:
            self._cur = tgt; self._t.start()
        else:
            self._disp = tgt; self._show()
        self._bar.setValue(int(r.progress * 100))
        self._stat.setText(f"已勾 {r.checked_items} / {r.total_items}")

    def _tick(self):
        d = self._cur - self._disp
        if abs(d) < 0.3: self._disp = self._cur; self._t.stop()
        else: self._disp += d * 0.25
        self._show()
    def _show(self): self._lbl.setText(str(round(self._disp)))
    def reset(self): self._cur = self._disp = 0; self._show(); self._bar.setValue(0); self._stat.setText("已勾 0 / 0")


# ==================== 使用页面 ====================

class UsePage(QWidget):
    calculator_changed = pyqtSignal()

    def __init__(self, server: CalculatorServer, parent=None):
        super().__init__(parent)
        self._server = server
        self._calcs: List[Calculator] = []
        self._current: Optional[Calculator] = None
        self._comp_cards: Dict[str, UseCompCard] = {}
        self._group_cards: Dict[str, UseGroupCard] = {}
        self._setup()

    def _setup(self):
        l = QVBoxLayout(self); l.setContentsMargins(0, 0, 0, 0); l.setSpacing(0)

        tb = QHBoxLayout(); tb.setContentsMargins(24, 16, 24, 12); tb.setSpacing(12)
        tb.addWidget(QLabel("当前计算器", styleSheet=_C_SUB))
        self._sel = QComboBox(); self._sel.setMinimumWidth(220)
        self._sel.currentIndexChanged.connect(self._on_sel); tb.addWidget(self._sel)
        tb.addStretch()
        tb.addWidget(QLabel("缩放:", styleSheet="font-size:12px; color:#8C8C8C; background:transparent;"))
        btn_zm_out = QPushButton("−")
        btn_zm_out.setFixedSize(24, 24)
        btn_zm_out.setStyleSheet("QPushButton{font-size:14px; font-weight:bold; padding:0;}")
        btn_zm_out.clicked.connect(lambda: self._zoom_step(-10))
        tb.addWidget(btn_zm_out)
        self.zoom_slider = QSlider(Qt.Orientation.Horizontal)
        self.zoom_slider.setRange(50, 200)
        self.zoom_slider.setValue(100)
        self.zoom_slider.setFixedWidth(100)
        self.zoom_slider.valueChanged.connect(self._on_zoom)
        tb.addWidget(self.zoom_slider)
        btn_zm_in = QPushButton("+")
        btn_zm_in.setFixedSize(24, 24)
        btn_zm_in.setStyleSheet("QPushButton{font-size:14px; font-weight:bold; padding:0;}")
        btn_zm_in.clicked.connect(lambda: self._zoom_step(10))
        tb.addWidget(btn_zm_in)
        self.zoom_label = QLabel("100%", styleSheet="font-size:12px; color:#1C1C1C; background:transparent; min-width:35px;")
        tb.addWidget(self.zoom_label)
        tb.addWidget(QPushButton("重置全部", clicked=self._reset))
        l.addLayout(tb)
        l.addWidget(QFrame(frameShape=QFrame.Shape.HLine, styleSheet="background:#E8E8E5; max-height:1px;"))

        body = QHBoxLayout(); body.setContentsMargins(0, 0, 0, 0); body.setSpacing(0)
        self.canvas = UseCanvas(); body.addWidget(self.canvas, stretch=1)
        body.addWidget(QFrame(frameShape=QFrame.Shape.VLine, styleSheet="background:#E8E8E5; max-width:1px;"))
        rp = QWidget(); rp.setFixedWidth(280); rl = QVBoxLayout(rp); rl.setContentsMargins(0, 0, 0, 0)
        self.score = ScoreWidget(); rl.addWidget(self.score)
        rl.addWidget(QLabel("布局由设计页面决定\n此处不可拖动", alignment=Qt.AlignmentFlag.AlignCenter, wordWrap=True,
                            styleSheet="font-size:12px; color:#BFBFBF; padding:12px; background:transparent;"))
        rl.addStretch(); body.addWidget(rp)
        l.addLayout(body, stretch=1)

    def set_calculators(self, calcs: List[Calculator]):
        self._calcs = calcs
        self._sel.blockSignals(True); self._sel.clear()
        for c in calcs: self._sel.addItem(c.name, c.id)
        self._sel.blockSignals(False)
        if calcs: self._current = calcs[0]; self._rebuild()
        else: self._current = None; self.canvas.clear(); self.score.reset()

    def set_current_calculator_by_id(self, cid: str):
        for i, c in enumerate(self._calcs):
            if c.id == cid: self._sel.setCurrentIndex(i); return

    def _on_sel(self, idx):
        if 0 <= idx < len(self._calcs): self._current = self._calcs[idx]; self._rebuild()

    def _on_zoom(self, val: int):
        z = val / 100.0
        self.zoom_label.setText(f"{val}%")
        self.canvas.set_zoom(z)

    def _zoom_step(self, delta: int):
        cur = self.zoom_slider.value()
        new_val = max(50, min(200, cur + delta))
        self.zoom_slider.setValue(new_val)

    def _rebuild(self):
        self.canvas.clear(); self._comp_cards.clear(); self._group_cards.clear()
        if not self._current: self.score.reset(); return

        area = self.canvas.area()
        for comp in self._current.components:
            card = UseCompCard(comp, self._current, area)
            if comp.item_type == ItemType.STACKABLE:
                card.counter.value_changed.connect(lambda v, c=comp: self._on_cnt(c, v))
            else:
                card.cb.toggled.connect(lambda ch, c=comp: self._on_chk(c, ch))
            cw = int(comp.w) if comp.w > 0 else CARD_W
            self.canvas.add_card(card, int(comp.x), int(comp.y), cw)
            self._comp_cards[comp.id] = card

        for group in self._current.exclusive_groups:
            card = UseGroupCard(group, area)
            card.selection_changed.connect(lambda: (self._upd_score(), self._save()))
            gw = int(group.w) if group.w > 0 else CARD_W
            self.canvas.add_card(card, int(group.x), int(group.y), gw)
            self._group_cards[group.id] = card

        self.canvas.sync_cards()
        self.canvas.finalize_layout()
        self._upd_score()

    def _on_chk(self, comp, checked):
        comp.checked = checked; self._refresh_deps(comp.id); self._upd_score(); self._save()

    def _on_cnt(self, comp, count):
        comp.count = count
        card = self._comp_cards.get(comp.id)
        if card: card.score_lbl.setText(f"= {comp.weight * count}")
        self._upd_score(); self._save()

    def _refresh_deps(self, cid, visited=None):
        """递归刷新依赖链：A 被取消 → B 禁用 + 取消勾选 → C 也禁用 + 取消勾选"""
        if not self._current: return
        if visited is None:
            visited = set()
        if cid in visited:
            return
        visited.add(cid)

        # 获取前提部件当前状态
        prereq_comp = self._current.find_component(cid)
        prereq_ok = prereq_comp.checked if prereq_comp else True

        for comp in self._current.components:
            if comp.item_type == ItemType.CONDITIONAL and comp.prerequisite_id == cid:
                if not prereq_ok:
                    # 前提已不满足 → 强制取消勾选
                    comp.checked = False
                card = self._comp_cards.get(comp.id)
                if card:
                    card._update_cond()
                # 递归处理：如果这个部件本身也被其他部件依赖
                self._refresh_deps(comp.id, visited)
        self.canvas.sync_cards()

    def _upd_score(self):
        if not self._current: self.score.reset(); return
        self.score.set_score(self._server.calculate_score(self._current))

    def _reset(self):
        if not self._current: return
        for c in self._current.components: c.checked = False; c.count = 0
        for g in self._current.exclusive_groups: g.selected_id = g.options[0].id if (g.required and g.options) else None
        self._rebuild(); self._save()

    def _save(self):
        self._server.save_calculators(self._calcs)

    @property
    def current_calculator(self): return self._current
