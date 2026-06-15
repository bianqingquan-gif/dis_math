"""QT 自定义图形项：可拖拽顶点和边"""
from __future__ import annotations
import math
from typing import Optional, Tuple, List

from PyQt6.QtWidgets import (
    QGraphicsObject, QGraphicsEllipseItem, QGraphicsTextItem,
    QGraphicsItem, QGraphicsSceneMouseEvent, QStyleOptionGraphicsItem,
    QWidget, QGraphicsDropShadowEffect
)
from PyQt6.QtCore import (
    Qt, QRectF, QPointF, QPropertyAnimation, QEasingCurve,
    pyqtProperty, pyqtSignal
)
from PyQt6.QtGui import (
    QPainter, QPainterPath, QPen, QBrush, QColor, QFont,
    QLinearGradient, QRadialGradient, QPolygonF, QFontMetrics
)

from src.utils.constants import (
    VERTEX_DEFAULT_RADIUS, VERTEX_DEFAULT_FILL,
    VERTEX_DEFAULT_BORDER, EDGE_DEFAULT_COLOR,
    EDGE_DEFAULT_WIDTH, EDGE_ARROW_SIZE, SELF_LOOP_RADIUS,
    VertexState, EdgeState
)


class VertexItem(QGraphicsObject):
    """可拖拽的顶点图形项 — 带端口指示器和吸附预览"""

    position_changed = pyqtSignal(str, float, float)
    clicked = pyqtSignal(str)
    double_clicked = pyqtSignal(str)
    right_clicked = pyqtSignal(str)
    drag_started = pyqtSignal(str)
    drag_finished = pyqtSignal(str, float, float)

    def __init__(self, vertex_id: str, label: str,
                 x: float, y: float, radius: float = VERTEX_DEFAULT_RADIUS):
        super().__init__()
        self._id = vertex_id
        self._label = label
        self._radius = radius
        self._fill_color = QColor(VERTEX_DEFAULT_FILL)
        self._border_color = QColor(VERTEX_DEFAULT_BORDER)
        self._label_color = QColor(Qt.GlobalColor.white)
        self._border_width = 2.0
        self._state = VertexState.NORMAL
        self._extra_label = ""
        self._extra_label_pos = "bottom"
        self._show_ports = False
        self._port_glow = 0.0
        self._source_marked = False
        self._sink_marked = False
        self._halo_visible = False
        self._halo_opacity = 0.0
        self._is_dragging = False

        self.setPos(x, y)
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable |
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable |
            QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges |
            QGraphicsItem.GraphicsItemFlag.ItemIsFocusable
        )
        self.setAcceptHoverEvents(True)
        self.setCacheMode(QGraphicsItem.CacheMode.DeviceCoordinateCache)
        self.setZValue(10)

    @property
    def vertex_id(self) -> str:
        return self._id

    @property
    def label(self) -> str:
        return self._label

    @property
    def radius(self) -> float:
        return self._radius

    def center(self) -> QPointF:
        return self.pos()

    def port_point(self, angle_deg: float) -> QPointF:
        """获取圆周边指定角度的端口点"""
        rad = math.radians(angle_deg)
        return QPointF(
            self.pos().x() + self._radius * math.cos(rad),
            self.pos().y() + self._radius * math.sin(rad)
        )

    # ========== 属性设置 ==========

    def set_radius(self, r: float):
        self._radius = r
        self.prepareGeometryChange()
        self.update()

    def set_fill_color(self, color: QColor):
        self._fill_color = QColor(color)
        self.update()

    def set_border_color(self, color: QColor):
        self._border_color = QColor(color)
        self.update()

    def set_border_width(self, w: float):
        self._border_width = w
        self.update()

    def set_label(self, text: str):
        self._label = text
        self.update()

    def set_extra_label(self, text: str, position: str = "bottom"):
        self._extra_label = text
        self._extra_label_pos = position
        self.update()

    def set_show_ports(self, visible: bool):
        self._show_ports = visible
        self.update()

    def set_source_marked(self, marked: bool):
        self._source_marked = marked
        self.update()

    def set_sink_marked(self, marked: bool):
        self._sink_marked = marked
        self.update()

    def set_state(self, state: VertexState):
        self._state = state
        self.update()

    def set_halo_visible(self, visible: bool):
        self._halo_visible = visible
        self.update()

    def get_halo_opacity(self):
        return self._halo_opacity

    def set_halo_opacity(self, opacity: float):
        self._halo_opacity = opacity
        self.update()

    halo_opacity = pyqtProperty(float, get_halo_opacity, set_halo_opacity)

    def start_pulse_animation(self, duration_ms: int = 500):
        """光晕脉冲动画"""
        self._halo_visible = True
        self._anim = QPropertyAnimation(self, b"halo_opacity")
        self._anim.setDuration(duration_ms)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.Type.InOutSine)
        self._anim.setLoopCount(3)
        self._anim.finished.connect(lambda: setattr(self, '_halo_visible', False))
        self._anim.start()

    def animate_color_to(self, target_color: QColor, duration_ms: int = 400):
        """平滑过渡到目标颜色"""
        self._anim = QPropertyAnimation(self, b"fill_color")
        self._anim.setDuration(duration_ms)
        self._anim.setStartValue(QColor(self._fill_color))
        self._anim.setEndValue(QColor(target_color))
        self._anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self._anim.start()

    def _set_fill_color_anim(self, color: QColor):
        self.set_fill_color(color)

    fill_color = pyqtProperty(QColor, 
        fget=lambda self: self._fill_color,
        fset=_set_fill_color_anim)

    # ========== 几何 ==========

    def boundingRect(self) -> QRectF:
        extra = 20  # 额外标签空间
        r = self._radius + self._border_width + extra
        return QRectF(-r, -r, 2 * r, 2 * r)

    def shape(self) -> QPainterPath:
        path = QPainterPath()
        path.addEllipse(QPointF(0, 0), self._radius + 4, self._radius + 4)
        return path

    # ========== 绘制 ==========

    def paint(self, painter: QPainter, option: QStyleOptionGraphicsItem,
              widget: Optional[QWidget]):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # ── 选中虚线光环 ──
        if self._state == VertexState.SELECTED or self.isSelected():
            pen = QPen(QColor("#1A5BA8"), 3, Qt.PenStyle.DashLine)
            pen.setDashPattern([4, 3])
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(QPointF(0, 0),
                              self._radius + 8, self._radius + 8)

        # ── 阴影 ──
        shadow_color = QColor(0, 0, 0, 30)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(shadow_color)
        painter.drawEllipse(QPointF(2, 2), self._radius, self._radius)

        # ── 脉冲光晕 ──
        if self._halo_visible and self._halo_opacity > 0:
            halo_color = QColor(26, 91, 168, int(self._halo_opacity * 100))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(halo_color)
            painter.drawEllipse(QPointF(0, 0),
                              self._radius + 14, self._radius + 14)

        # ── 主体渐变圆 ──
        gradient = QRadialGradient(QPointF(-2, -3), self._radius * 1.3)
        base_color = QColor(self._fill_color)
        gradient.setColorAt(0, base_color.lighter(140))
        gradient.setColorAt(0.6, base_color)
        gradient.setColorAt(1, base_color.darker(130))

        border_pen = QPen(self._border_color, self._border_width)
        border_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(border_pen)
        painter.setBrush(QBrush(gradient))
        painter.drawEllipse(QPointF(0, 0), self._radius, self._radius)

        # ── 顶部高光 ──
        highlight_grad = QRadialGradient(QPointF(-self._radius*0.25, -self._radius*0.35), self._radius*0.55)
        highlight_grad.setColorAt(0, QColor(255, 255, 255, 90))
        highlight_grad.setColorAt(1, QColor(255, 255, 255, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(highlight_grad)
        painter.drawEllipse(QPointF(0, 0), self._radius - 1, self._radius - 1)

        # ── 连接端口指示器（hover or edge-drag mode） ──
        if self._show_ports or self._state == VertexState.HOVERED:
            port_r = 4
            painter.setPen(QPen(QColor("#FFFFFF"), 1.5))
            for deg in (0, 90, 180, 270):
                rad = math.radians(deg)
                px = (self._radius + 1) * math.cos(rad)
                py = (self._radius + 1) * math.sin(rad)
                painter.setBrush(QBrush(QColor("#1A5BA8")))
                painter.drawEllipse(QPointF(px, py), port_r, port_r)

        # ── 源点/汇点标记 ──
        if self._source_marked:
            pen = QPen(QColor("#00C853"), 3)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(QPointF(0, 0), self._radius + 8, self._radius + 8)
            painter.drawText(QRectF(-15, -self._radius - 22, 30, 14),
                           Qt.AlignmentFlag.AlignCenter, "S")
        if self._sink_marked:
            pen = QPen(QColor("#FF1744"), 3)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(QPointF(0, 0), self._radius + 8, self._radius + 8)
            painter.drawText(QRectF(-15, -self._radius - 22, 30, 14),
                           Qt.AlignmentFlag.AlignCenter, "T")

        # ── 标签文字 ──
        painter.setPen(QPen(self._label_color))
        font = QFont("Microsoft YaHei", max(9, int(self._radius * 0.5)))
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(self.boundingRect().adjusted(-5, -3, 5, 3),
                        Qt.AlignmentFlag.AlignCenter, self._label)

        # ── 额外标注标签 ──
        if self._extra_label:
            painter.setPen(QPen(QColor("#1A5BA8")))
            font = QFont("Consolas", 9)
            font.setBold(True)
            painter.setFont(font)
            y_offset = self._radius + 16
            # 背景气泡
            fm = painter.fontMetrics()
            tw = fm.horizontalAdvance(self._extra_label) + 12
            bg_rect = QRectF(-tw/2, y_offset - 2, tw, 18)
            painter.setPen(QPen(QColor("#DBEAFE"), 1))
            painter.setBrush(QColor(255, 255, 255, 220))
            painter.drawRoundedRect(bg_rect, 6, 6)
            painter.setPen(QPen(QColor("#1A5BA8")))
            painter.drawText(bg_rect, Qt.AlignmentFlag.AlignCenter,
                           self._extra_label)

    # ========== 交互 ==========

    def mousePressEvent(self, event: QGraphicsSceneMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._is_dragging = True
            self.drag_started.emit(self._id)
            self.clicked.emit(self._id)
        elif event.button() == Qt.MouseButton.RightButton:
            self.right_clicked.emit(self._id)
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event: QGraphicsSceneMouseEvent):
        self.double_clicked.emit(self._id)
        super().mouseDoubleClickEvent(event)

    def mouseReleaseEvent(self, event: QGraphicsSceneMouseEvent):
        if self._is_dragging:
            self._is_dragging = False
            new_pos = self.pos()
            self.drag_finished.emit(self._id, new_pos.x(), new_pos.y())
        super().mouseReleaseEvent(event)

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            pos = self.pos()
            self.position_changed.emit(self._id, pos.x(), pos.y())
        return super().itemChange(change, value)

    def hoverEnterEvent(self, event):
        if self._state in (VertexState.NORMAL, VertexState.HOVERED):
            self._state = VertexState.HOVERED
            if self._state == VertexState.HOVERED:
                self.setCursor(Qt.CursorShape.OpenHandCursor)
        super().hoverEnterEvent(event)

    def hoverLeaveEvent(self, event):
        if self._state == VertexState.HOVERED:
            # 仅当颜色未被算法修改时恢复
            if self._fill_color == QColor(VERTEX_DEFAULT_FILL):
                self._state = VertexState.NORMAL
            self.setCursor(Qt.CursorShape.ArrowCursor)
        super().hoverLeaveEvent(event)


class EdgeItem(QGraphicsObject):
    """边图形项"""

    clicked = pyqtSignal(str, str)
    right_clicked = pyqtSignal(str, str)

    def __init__(self, source_id: str, target_id: str,
                 weight: float, directed: bool,
                 source_vertex: VertexItem,
                 target_vertex: VertexItem):
        super().__init__()
        self._source_id = source_id
        self._target_id = target_id
        self._weight = weight
        self._directed = directed
        self._source_vertex = source_vertex
        self._target_vertex = target_vertex

        self._color = QColor(EDGE_DEFAULT_COLOR)
        self._width = EDGE_DEFAULT_WIDTH
        self._style = Qt.PenStyle.SolidLine
        self._state = EdgeState.NORMAL
        self._curve_offset = 0.0
        self._weight_visible = True
        self._extra_label = ""
        self._arrow_visible = directed

        self.setAcceptHoverEvents(True)
        self.setZValue(5)
        self.update_geometry()

    @property
    def source_id(self): return self._source_id
    @property
    def target_id(self): return self._target_id
    @property
    def weight(self): return self._weight

    def set_color(self, color: QColor):
        self._color = QColor(color)
        self.update()

    def set_width(self, w: float):
        self._width = w
        self.update()

    def set_style(self, style: Qt.PenStyle):
        self._style = style
        self.update()

    def set_state(self, state: EdgeState):
        self._state = state
        self.update()

    def set_weight_visible(self, visible: bool):
        self._weight_visible = visible
        self.update()

    def set_weight(self, weight: float):
        self._weight = weight
        self.update()

    def set_extra_label(self, text: str):
        self._extra_label = text or ""
        self.update()

    def set_curve_offset(self, offset: float):
        self._curve_offset = offset
        self.update_geometry()

    def animate_color_to(self, target_color: QColor, duration_ms: int = 400):
        self._anim = QPropertyAnimation(self, b"edge_color")
        self._anim.setDuration(duration_ms)
        self._anim.setStartValue(QColor(self._color))
        self._anim.setEndValue(QColor(target_color))
        self._anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self._anim.start()

    def _set_edge_color_anim(self, color: QColor):
        self.set_color(color)

    edge_color = pyqtProperty(QColor,
        fget=lambda self: self._color,
        fset=_set_edge_color_anim)

    def update_geometry(self):
        """当端点移动时更新边的几何路径"""
        self.prepareGeometryChange()
        self.update()

    def boundingRect(self) -> QRectF:
        return self._calc_bounding_rect()

    def shape(self) -> QPainterPath:
        path = QPainterPath()
        line = self._calc_line()
        # 使用 QPainterPathStroker 创建粗线用于命中检测
        try:
            from PyQt6.QtGui import QPainterPathStroker
            stroker = QPainterPathStroker()
            stroker.setWidth(self._width + 10)
            stroker.setCapStyle(Qt.PenCapStyle.RoundCap)
            stroker.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            return stroker.createStroke(line)
        except Exception:
            # 回退：返回宽矩形包围盒路径
            rect = self._calc_bounding_rect()
            path.addRect(rect.adjusted(-10, -10, 10, 10))
            return path

    def paint(self, painter: QPainter, option, widget):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        if self._source_id == self._target_id:
            self._paint_self_loop(painter)
            return

        # ── 选中/高亮发光底层 ──
        if self._state in (EdgeState.SELECTED, EdgeState.HIGHLIGHTED,
                           EdgeState.PATH_EDGE, EdgeState.MST_EDGE,
                           EdgeState.MATCHED, EdgeState.AUGMENTING_PATH):
            glow_pen = QPen(QColor(self._color).lighter(160), self._width + 5)
            glow_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            glow_pen.setStyle(Qt.PenStyle.SolidLine)
            painter.setPen(glow_pen)
            line = self._calc_line()
            painter.drawPath(line)

        # ── 主体线条 ──
        pen = QPen(self._color, self._width, self._style)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)

        line = self._calc_line()
        painter.drawPath(line)

        # ── 箭头 ──
        if self._arrow_visible:
            self._paint_arrow(painter)

        # ── 权重标签 ──
        if self._weight_visible:
            self._paint_weight_label(painter)

    def _calc_line(self) -> QPainterPath:
        """计算边的绘制路径"""
        p1 = self._source_vertex.center()
        p2 = self._target_vertex.center()

        path = QPainterPath()

        if abs(self._curve_offset) < 0.01:
            # 直线
            angle = math.atan2(p2.y() - p1.y(), p2.x() - p1.x())
            start = QPointF(p1.x() + self._source_vertex.radius * math.cos(angle),
                           p1.y() + self._source_vertex.radius * math.sin(angle))
            end = QPointF(p2.x() - self._target_vertex.radius * math.cos(angle),
                         p2.y() - self._target_vertex.radius * math.sin(angle))
            path.moveTo(start)
            path.lineTo(end)
        else:
            # 曲线
            angle = math.atan2(p2.y() - p1.y(), p2.x() - p1.x())
            perp_x = -math.sin(angle) * self._curve_offset
            perp_y = math.cos(angle) * self._curve_offset
            mid = QPointF((p1.x() + p2.x()) / 2 + perp_x,
                         (p1.y() + p2.y()) / 2 + perp_y)

            start = QPointF(p1.x() + self._source_vertex.radius * math.cos(angle),
                           p1.y() + self._source_vertex.radius * math.sin(angle))
            end = QPointF(p2.x() - self._target_vertex.radius * math.cos(angle),
                         p2.y() - self._target_vertex.radius * math.sin(angle))

            path.moveTo(start)
            path.quadTo(mid, end)

        return path

    def _paint_self_loop(self, painter: QPainter):
        center = self._source_vertex.center()
        r = self._source_vertex.radius
        loop_r = SELF_LOOP_RADIUS

        painter.setPen(QPen(self._color, self._width, self._style))
        rect = QRectF(center.x() + r, center.y() - loop_r,
                     loop_r * 1.5, loop_r * 2)
        painter.drawArc(rect.toRect(), 0, -270 * 16)

    def _paint_arrow(self, painter: QPainter):
        p1 = self._source_vertex.center()
        p2 = self._target_vertex.center()
        angle = math.atan2(p2.y() - p1.y(), p2.x() - p1.x())
        end = QPointF(p2.x() - self._target_vertex.radius * math.cos(angle),
                     p2.y() - self._target_vertex.radius * math.sin(angle))

        arrow_size = EDGE_ARROW_SIZE
        points = [
            end,
            QPointF(end.x() - arrow_size * math.cos(angle - 0.5),
                   end.y() - arrow_size * math.sin(angle - 0.5)),
            QPointF(end.x() - arrow_size * math.cos(angle + 0.5),
                   end.y() - arrow_size * math.sin(angle + 0.5)),
        ]

        painter.setBrush(QBrush(self._color))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawPolygon(QPolygonF(points))

    def _paint_weight_label(self, painter: QPainter):
        p1 = self._source_vertex.center()
        p2 = self._target_vertex.center()
        mid = QPointF((p1.x() + p2.x()) / 2, (p1.y() + p2.y()) / 2)

        weight_text = f"{self._weight:.1f}" if self._weight != int(self._weight) \
            else str(int(self._weight))
        text = f"{weight_text}\n{self._extra_label}" if self._extra_label else weight_text
        font = QFont("Consolas", 10)
        font.setBold(True)
        painter.setFont(font)
        fm = painter.fontMetrics()
        lines = text.split("\n")
        tw = max(fm.horizontalAdvance(line) for line in lines) + 12
        th = fm.height() * len(lines) + 6

        # 背景气泡
        bg_rect = QRectF(mid.x() - tw/2, mid.y() - th/2 - 8, tw, th + 4)
        painter.setPen(QPen(QColor("#CBD5E1"), 1))
        painter.setBrush(QColor(255, 255, 255, 235))
        painter.drawRoundedRect(bg_rect, 8, 8)

        # 文字
        painter.setPen(QPen(QColor("#334155")))
        painter.drawText(bg_rect, Qt.AlignmentFlag.AlignCenter, text)

    def _calc_bounding_rect(self) -> QRectF:
        p1 = self._source_vertex.center()
        p2 = self._target_vertex.center()
        return QRectF(
            min(p1.x(), p2.x()) - 30,
            min(p1.y(), p2.y()) - 30,
            abs(p2.x() - p1.x()) + 60,
            abs(p2.y() - p1.y()) + 60,
        )

    def mousePressEvent(self, event: QGraphicsSceneMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self._source_id, self._target_id)
        elif event.button() == Qt.MouseButton.RightButton:
            self.right_clicked.emit(self._source_id, self._target_id)
        super().mousePressEvent(event)

    def hoverEnterEvent(self, event):
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        super().hoverEnterEvent(event)



