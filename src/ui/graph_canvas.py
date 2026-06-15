"""图可视化画布 — QGraphicsView 子类"""
from typing import Dict, List, Tuple, Optional
import math

from PyQt6.QtWidgets import (
    QGraphicsView, QGraphicsScene, QGraphicsItem,
    QGraphicsRectItem, QMenu, QInputDialog, QMessageBox,
    QRubberBand, QGraphicsLineItem, QGraphicsPolygonItem
)
from PyQt6.QtCore import (
    Qt, QRectF, QPointF, QTimer, pyqtSignal, pyqtSlot, QLineF
)
from PyQt6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont,
    QMouseEvent, QWheelEvent, QKeyEvent,
    QTransform, QCursor, QPolygonF, QAction
)

from src.core.graph_model import GraphModel
from src.ui.canvas_items import VertexItem, EdgeItem
from src.utils.constants import (
    CANVAS_DEFAULT_WIDTH, CANVAS_DEFAULT_HEIGHT,
    CANVAS_BACKGROUND, CANVAS_GRID_COLOR, SNAP_GRID_SIZE,
    VERTEX_DEFAULT_FILL, EDGE_DEFAULT_COLOR,
    EditMode, VERTEX_DEFAULT_RADIUS, VertexState, EdgeState, EdgeStyle
)


class GraphCanvas(QGraphicsView):
    """图可视化画布 — 系统的可视化前端"""

    # 信号
    vertex_clicked = pyqtSignal(str)
    vertex_double_clicked = pyqtSignal(str)
    vertex_right_clicked = pyqtSignal(str, QPointF)
    edge_clicked = pyqtSignal(str, str)
    edge_double_clicked = pyqtSignal(str, str)
    edge_right_clicked = pyqtSignal(str, str, QPointF)
    canvas_clicked = pyqtSignal(QPointF)
    canvas_right_clicked = pyqtSignal(QPointF)
    canvas_double_clicked = pyqtSignal(QPointF)
    vertex_drag_finished = pyqtSignal(str, float, float)
    selection_updated = pyqtSignal()
    edit_mode_changed = pyqtSignal(EditMode)

    def __init__(self, graph_model: GraphModel, parent=None):
        super().__init__(parent)

        self._model: Optional[GraphModel] = None
        self._scene = QGraphicsScene(self)
        self._scene.setSceneRect(0, 0, CANVAS_DEFAULT_WIDTH, CANVAS_DEFAULT_HEIGHT)
        self._scene.setItemIndexMethod(QGraphicsScene.ItemIndexMethod.NoIndex)
        self.setScene(self._scene)

        # 图元索引
        self._vertex_items: Dict[str, VertexItem] = {}
        self._edge_items: Dict[Tuple[str, str], EdgeItem] = {}
        self._incremental_update_handled = False

        # 编辑状态
        self._edit_mode = EditMode.SMART
        self._show_grid = True
        self._snap_to_grid = False
        self._grid_size = SNAP_GRID_SIZE

        # 拖拽状态
        self._drag_source: Optional[str] = None
        self._drag_line: Optional[QGraphicsLineItem] = None
        self._drag_arrow: Optional[QGraphicsPolygonItem] = None
        self._is_dragging_edge = False
        self._is_dragging_vertex = False
        self._drag_start_pos: Optional[QPointF] = None
        self._drag_original_pos: Optional[QPointF] = None
        self._snap_target_id: Optional[str] = None
        self._link_drag_locked = False
        self._vertex_move_undo_pushed = False
        self._vertex_moved_distance = 0.0
        self._pan_start: Optional[QPointF] = None

        # 视图配置
        self.setRenderHints(
            QPainter.RenderHint.Antialiasing |
            QPainter.RenderHint.SmoothPixmapTransform
        )
        self.setViewportUpdateMode(
            QGraphicsView.ViewportUpdateMode.BoundingRectViewportUpdate
        )
        self.setOptimizationFlag(QGraphicsView.OptimizationFlag.DontSavePainterState, True)
        self.setCacheMode(QGraphicsView.CacheModeFlag.CacheBackground)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.setDragMode(QGraphicsView.DragMode.NoDrag)
        self.setTransformationAnchor(
            QGraphicsView.ViewportAnchor.AnchorUnderMouse
        )
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setMouseTracking(True)

        # ── 空画布提示文字 ──
        self._help_overlay_visible = True
        self._help_items = []

        self.set_graph_model(graph_model)

    def set_graph_model(self, model: GraphModel):
        """绑定图数据模型"""
        if self._model:
            for signal, slot in (
                (self._model.graph_changed, self._on_graph_changed),
                (self._model.selection_changed, self.on_selection_changed),
            ):
                try:
                    signal.disconnect(slot)
                except TypeError:
                    pass

        self._model = model
        self._rebuild_all_items()

        if model:
            model.graph_changed.connect(self._on_graph_changed)
            model.selection_changed.connect(self.on_selection_changed)

    def _rebuild_all_items(self):
        """重建所有图元"""
        self._scene.clear()
        self._vertex_items.clear()
        self._edge_items.clear()

        if not self._model:
            return

        for v in self._model.get_all_vertices():
            self._create_vertex_item(v.id, v.label, v.x, v.y)

        for e in self._model.get_all_edges():
            self._create_edge_item(e.source, e.target, e.weight)

    def _create_vertex_item(self, vid: str, label: str,
                           x: float, y: float) -> VertexItem:
        item = VertexItem(vid, label, x, y)
        vertex = self._model.get_vertex(vid) if self._model else None
        if vertex:
            item.set_radius(vertex.radius)
            item.set_fill_color(vertex.color)
            item.set_border_color(vertex.border_color)
            item.setSelected(vertex.selected)
            item.set_state(VertexState.SELECTED if vertex.selected else VertexState.NORMAL)
        item.position_changed.connect(self._on_vertex_moved)
        item.clicked.connect(self._on_vertex_clicked)
        item.double_clicked.connect(self._on_vertex_double_clicked)
        item.right_clicked.connect(lambda vid=vid: self._on_vertex_right_clicked(vid))
        item.drag_started.connect(self._on_vertex_drag_start)
        item.drag_finished.connect(self._on_vertex_drag_finish)
        self._scene.addItem(item)
        self._vertex_items[vid] = item
        return item

    def _create_edge_item(self, u: str, v: str, weight: float):
        src = self._vertex_items.get(u)
        tgt = self._vertex_items.get(v)
        if not src or not tgt:
            return None

        directed = self._model.directed if self._model else False
        item = EdgeItem(u, v, weight, directed, src, tgt)
        edge = self._model.get_edge(u, v) if self._model else None
        if edge:
            item.set_color(edge.color)
            item.set_width(edge.width)
            item.set_state(EdgeState.SELECTED if edge.selected else EdgeState.NORMAL)
        item.clicked.connect(self._on_edge_clicked)
        item.right_clicked.connect(self._on_edge_right_clicked)
        self._scene.addItem(item)
        key = (u, v)
        self._edge_items[key] = item
        return item

    # ========== 从 Model 更新画布 ==========

    @pyqtSlot()
    def _on_graph_changed(self):
        if self._incremental_update_handled:
            self._incremental_update_handled = False
            self.viewport().update()
            return
        self._rebuild_all_items()
        self.viewport().update()

    @pyqtSlot(str, float, float)
    def on_vertex_added(self, vid: str, x: float, y: float):
        v = self._model.get_vertex(vid)
        if v:
            self._create_vertex_item(vid, v.label, x, y)
            self._incremental_update_handled = True

    @pyqtSlot(str)
    def on_vertex_removed(self, vid: str):
        item = self._vertex_items.pop(vid, None)
        if item:
            self._scene.removeItem(item)
            self._incremental_update_handled = True
        # 移除关联边
        for key in list(self._edge_items.keys()):
            if key[0] == vid or key[1] == vid:
                edge_item = self._edge_items.pop(key, None)
                if edge_item:
                    self._scene.removeItem(edge_item)
                    self._incremental_update_handled = True

    @pyqtSlot(str, float, float)
    def on_vertex_moved(self, vid: str, x: float, y: float):
        item = self._vertex_items.get(vid)
        if item:
            item.setPos(x, y)
            self._update_connected_edges(vid)

    @pyqtSlot(str, str)
    def on_vertex_label_changed(self, vid: str, label: str):
        item = self._vertex_items.get(vid)
        if item:
            item.set_label(label)
            self._incremental_update_handled = True

    @pyqtSlot(str, str, float)
    def on_edge_added(self, u: str, v: str, weight: float):
        key = (u, v)
        if key not in self._edge_items:
            self._create_edge_item(u, v, weight)
            self._incremental_update_handled = True

    @pyqtSlot(str, str)
    def on_edge_removed(self, u: str, v: str):
        key = (u, v)
        rev_key = (v, u)
        for k in [key, rev_key]:
            item = self._edge_items.pop(k, None)
            if item:
                self._scene.removeItem(item)
                self._incremental_update_handled = True

    @pyqtSlot()
    def on_graph_cleared(self):
        self._rebuild_all_items()
        self._incremental_update_handled = True

    @pyqtSlot(str, QColor)
    def on_vertex_color_changed(self, vid: str, color: QColor):
        item = self._vertex_items.get(vid)
        if item:
            item.set_fill_color(color)

    @pyqtSlot(str, str, float)
    def on_edge_weight_changed(self, u: str, v: str, weight: float):
        for key in [(u, v), (v, u)]:
            item = self._edge_items.get(key)
            if item:
                item.set_weight(weight)
                return

    @pyqtSlot(str, str, QColor)
    def on_edge_color_changed(self, u: str, v: str, color: QColor):
        for key in [(u, v), (v, u)]:
            item = self._edge_items.get(key)
            if item:
                item.set_color(color)
                return

    @pyqtSlot()
    def on_selection_changed(self):
        if not self._model:
            return
        selected_vertices = set(self._model.get_selected_vertices())
        selected_edges = set(self._model.get_selected_edges())
        for vid, item in self._vertex_items.items():
            selected = vid in selected_vertices
            item.setSelected(selected)
            item.set_state(VertexState.SELECTED if selected else VertexState.NORMAL)
        for key, item in self._edge_items.items():
            item.set_state(EdgeState.SELECTED if key in selected_edges else EdgeState.NORMAL)
        self.selection_updated.emit()

    def _update_connected_edges(self, vid: str):
        """更新连接到指定顶点的所有边的几何"""
        for (u, v), item in self._edge_items.items():
            if u == vid or v == vid:
                item.update_geometry()

    # ========== 视图控制 ==========

    def zoom_in(self, factor: float = 1.15):
        self.scale(factor, factor)

    def zoom_out(self, factor: float = 1.15):
        self.scale(1 / factor, 1 / factor)

    def zoom_to_fit(self):
        self.fitInView(self._scene.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def fit_to_graph(self, margin: float = 120.0):
        """缩放并居中到当前图，适合模板/文件加载后立即展示。"""
        if not self._vertex_items and not self._edge_items:
            self.reset_zoom()
            self.centerOn(self._scene.sceneRect().center())
            return

        bounds = self._scene.itemsBoundingRect().adjusted(-margin, -margin, margin, margin)
        if bounds.width() < 100:
            bounds.adjust(-50, 0, 50, 0)
        if bounds.height() < 100:
            bounds.adjust(0, -50, 0, 50)

        # 模板中可能存在负坐标；扩展 sceneRect 后滚动条和 fitInView 都能覆盖到。
        self._scene.setSceneRect(self._scene.sceneRect().united(bounds))
        self.reset_zoom()
        self.fitInView(bounds, Qt.AspectRatioMode.KeepAspectRatio)
        self.centerOn(bounds.center())

    def reset_zoom(self):
        self.setTransform(QTransform())

    def center_on_vertex(self, vertex_id: str):
        item = self._vertex_items.get(vertex_id)
        if item:
            self.centerOn(item.pos())

    # ========== 编辑模式 ==========

    def set_edit_mode(self, mode: EditMode):
        self._edit_mode = mode
        self.edit_mode_changed.emit(mode)

        cursors = {
            EditMode.SMART: Qt.CursorShape.ArrowCursor,
            EditMode.DELETE: Qt.CursorShape.ForbiddenCursor,
            EditMode.PAN: Qt.CursorShape.OpenHandCursor,
        }
        self.setCursor(cursors.get(mode, Qt.CursorShape.ArrowCursor))

    def get_edit_mode(self) -> EditMode:
        return self._edit_mode

    def set_snap_to_grid(self, enabled: bool):
        self._snap_to_grid = enabled

    def set_show_grid(self, enabled: bool):
        self._show_grid = enabled
        self.viewport().update()

    # ========== 鼠标事件（统一智能模式） ==========

    def mousePressEvent(self, event: QMouseEvent):
        scene_pos = self.mapToScene(event.pos())

        # ── 平移模式 ──
        if self._edit_mode == EditMode.PAN:
            if event.button() == Qt.MouseButton.LeftButton:
                self._pan_start = event.pos()
                self.setCursor(Qt.CursorShape.ClosedHandCursor)
                event.accept()
            return

        # ── 右键：任何模式下都弹出上下文菜单 ──
        if event.button() == Qt.MouseButton.RightButton:
            item = self._scene.itemAt(scene_pos, self.transform())
            vertex = self._find_vertex_item(item)
            edge = self._find_edge_item(item)
            if vertex:
                self.vertex_right_clicked.emit(vertex.vertex_id, scene_pos)
            elif edge:
                self.edge_right_clicked.emit(edge.source_id, edge.target_id, scene_pos)
            else:
                self.canvas_right_clicked.emit(scene_pos)
            event.accept()
            return

        # ── 左键按下 ──
        if event.button() == Qt.MouseButton.LeftButton:
            item = self._scene.itemAt(scene_pos, self.transform())
            vertex = self._find_vertex_item(item)
            edge = self._find_edge_item(item)

            # 删除模式
            if self._edit_mode == EditMode.DELETE:
                if vertex:
                    self._model.remove_vertex(vertex.vertex_id)
                elif edge:
                    self._model.remove_edge(edge.source_id, edge.target_id)
                event.accept()
                return

            # 智能模式
            if vertex:
                # 按住顶点：可能是拖拽移动 OR 拖拽建边
                self._drag_source = vertex.vertex_id
                self._drag_start_pos = scene_pos
                self._drag_original_pos = QPointF(vertex.pos())
                self._snap_target_id = None
                self._link_drag_locked = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
                self._vertex_move_undo_pushed = False
                self._vertex_moved_distance = 0.0
                self._is_dragging_vertex = True
                for vid, vitem in self._vertex_items.items():
                    vitem.set_show_ports(vid != vertex.vertex_id)
                # 选中逻辑
                if not (event.modifiers() & Qt.KeyboardModifier.ControlModifier):
                    self._model.clear_selection()
                self._model.select_vertex(vertex.vertex_id)
                self.vertex_clicked.emit(vertex.vertex_id)
                event.accept()
                if self._link_drag_locked:
                    self._is_dragging_edge = True
                    self.setCursor(Qt.CursorShape.CrossCursor)
                    return
            elif edge:
                if not (event.modifiers() & Qt.KeyboardModifier.ControlModifier):
                    self._model.clear_selection()
                self._model.select_edge(edge.source_id, edge.target_id)
                self.edge_clicked.emit(edge.source_id, edge.target_id)
            else:
                self._model.clear_selection()
                self.canvas_clicked.emit(scene_pos)

        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent):
        scene_pos = self.mapToScene(event.pos())
        item = self._scene.itemAt(scene_pos, self.transform())
        vertex = self._find_vertex_item(item)
        edge = self._find_edge_item(item)

        if vertex:
            self.vertex_double_clicked.emit(vertex.vertex_id)
        elif edge:
            self.edge_double_clicked.emit(edge.source_id, edge.target_id)
        else:
            # 双击空白 → 智能模式下创建顶点
            if self._edit_mode in (EditMode.SMART,):
                x, y = scene_pos.x(), scene_pos.y()
                if self._snap_to_grid:
                    x = round(x / self._grid_size) * self._grid_size
                    y = round(y / self._grid_size) * self._grid_size
                self._model.add_vertex(x, y)
                self.canvas_double_clicked.emit(scene_pos)

        super().mouseDoubleClickEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent):
        scene_pos = self.mapToScene(event.pos())

        # ── 平移模式 ──
        if self._edit_mode == EditMode.PAN and self._pan_start:
            delta = event.pos() - self._pan_start
            self._pan_start = event.pos()
            self.horizontalScrollBar().setValue(
                self.horizontalScrollBar().value() - delta.x())
            self.verticalScrollBar().setValue(
                self.verticalScrollBar().value() - delta.y())
            return

        # ── 智能模式：拖拽顶点（移动 OR 建边） ──
        if self._is_dragging_vertex and self._drag_source:
            src_item = self._vertex_items.get(self._drag_source)
            if not src_item:
                return

            # 计算拖拽距离
            dx = scene_pos.x() - self._drag_start_pos.x()
            dy = scene_pos.y() - self._drag_start_pos.y()
            self._vertex_moved_distance = math.sqrt(dx*dx + dy*dy)

            # 检查是否悬停在另一个顶点上（磁吸检测）。必须排除源点，
            # 因为源点在移动过程中可能正好跟随鼠标，导致旧逻辑永远命中源点自身。
            target = self._nearest_vertex_at_scene_pos(
                scene_pos,
                exclude_id=self._drag_source,
                tolerance=VERTEX_DEFAULT_RADIUS + 34,
            )

            link_mode = self._link_drag_locked or bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
            if link_mode:
                self._is_dragging_edge = True
                if self._drag_original_pos is not None and src_item.pos() != self._drag_original_pos:
                    src_item.setPos(self._drag_original_pos)
                    self._model.set_vertex_position(
                        self._drag_source,
                        self._drag_original_pos.x(),
                        self._drag_original_pos.y()
                    )

            if self._vertex_moved_distance > 15 or link_mode:
                if not self._drag_line:
                    self._drag_line = QGraphicsLineItem()
                    self._drag_line.setZValue(100)
                    self._scene.addItem(self._drag_line)

                preview_end = target.center() if target else scene_pos
                preview_pen = QPen(
                    QColor("#2563EB"),
                    3,
                    Qt.PenStyle.SolidLine if target else Qt.PenStyle.DashLine,
                )
                self._drag_line.setPen(preview_pen)
                self._drag_line.setLine(QLineF(src_item.center(), preview_end))

            if target and target.vertex_id != self._drag_source and (self._vertex_moved_distance > 15 or link_mode):
                # ── 拖拽到另一顶点 → 创建边 ──
                self._is_dragging_edge = True
                if self._drag_original_pos is not None and src_item.pos() != self._drag_original_pos:
                    src_item.setPos(self._drag_original_pos)
                    self._model.set_vertex_position(
                        self._drag_source,
                        self._drag_original_pos.x(),
                        self._drag_original_pos.y()
                    )
                src_item.set_show_ports(True)
                target.set_show_ports(True)

                # 目标顶点高亮脉冲
                if self._snap_target_id != target.vertex_id:
                    target.start_pulse_animation(400)
                    self._snap_target_id = target.vertex_id
                self.setCursor(Qt.CursorShape.CrossCursor)
                event.accept()
                return
            elif link_mode:
                src_item.set_show_ports(True)
                self.setCursor(Qt.CursorShape.CrossCursor)
                event.accept()
                return
            elif not target and self._vertex_moved_distance > 5:
                # ── 拖拽到空白 → 移动顶点 ──
                self._is_dragging_edge = False
                self._snap_target_id = None
                if not self._vertex_move_undo_pushed:
                    self._model._push_undo()
                    self._vertex_move_undo_pushed = True
                self.setCursor(Qt.CursorShape.ClosedHandCursor)
                super().mouseMoveEvent(event)
            else:
                super().mouseMoveEvent(event)
            return

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent):
        scene_pos = self.mapToScene(event.pos())

        # ── 平移模式 ──
        if self._edit_mode == EditMode.PAN:
            self._pan_start = None
            self.setCursor(Qt.CursorShape.OpenHandCursor)
            return

        # ── 清理拖拽预览线 ──
        if self._drag_line:
            self._scene.removeItem(self._drag_line)
            self._drag_line = None

        # ── 智能模式：释放拖拽 ──
        if self._is_dragging_vertex and self._drag_source:
            # 关闭端口
            for vitem in self._vertex_items.values():
                vitem.set_show_ports(False)

            target = self._nearest_vertex_at_scene_pos(
                scene_pos,
                exclude_id=self._drag_source,
                tolerance=VERTEX_DEFAULT_RADIUS + 34,
            )
            edge_created = False

            if target and target.vertex_id != self._drag_source and (self._vertex_moved_distance > 15 or self._is_dragging_edge):
                # ── 创建边 ──
                if self._vertex_move_undo_pushed and self._model.can_undo():
                    self._model._undo_stack.pop()
                    self._vertex_move_undo_pushed = False
                if self._drag_original_pos is not None:
                    src_item = self._vertex_items.get(self._drag_source)
                    if src_item:
                        src_item.setPos(self._drag_original_pos)
                        self._model.set_vertex_position(
                            self._drag_source,
                            self._drag_original_pos.x(),
                            self._drag_original_pos.y()
                        )
                target_id = target.vertex_id
                directed = self._model.directed  # 跟随图的默认方向设定
                self._model.add_edge(self._drag_source, target.vertex_id,
                                    directed=directed)
                fresh_target = self._vertex_items.get(target_id)
                if fresh_target:
                    fresh_target.start_pulse_animation(300)
                edge_created = True
            elif self._vertex_moved_distance < 8:
                # 几乎没动 → 纯点击（选中已在 press 时处理）
                pass
            # 拖拽移动由 VertexItem 的 ItemIsMovable 自动处理

            self._drag_source = None
            self._drag_original_pos = None
            self._snap_target_id = None
            self._link_drag_locked = False
            self._vertex_move_undo_pushed = False
            self._is_dragging_vertex = False
            self._is_dragging_edge = False
            self._vertex_moved_distance = 0.0
            self.setCursor(Qt.CursorShape.ArrowCursor)
            if not edge_created:
                super().mouseReleaseEvent(event)
            else:
                event.accept()
            return

        super().mouseReleaseEvent(event)

    def wheelEvent(self, event: QWheelEvent):
        delta = event.angleDelta().y()
        if delta > 0:
            self.zoom_in()
        else:
            self.zoom_out()
        event.accept()

    def _find_vertex_item(self, item: QGraphicsItem) -> Optional[VertexItem]:
        """从QGraphicsItem查找VertexItem"""
        while item is not None:
            if isinstance(item, VertexItem):
                return item
            item = item.parentItem()
        return None

    def _find_edge_item(self, item: QGraphicsItem) -> Optional[EdgeItem]:
        while item is not None:
            if isinstance(item, EdgeItem):
                return item
            item = item.parentItem()
        return None

    def _nearest_vertex_at_scene_pos(self, pos: QPointF, exclude_id: Optional[str] = None,
                                     tolerance: float = VERTEX_DEFAULT_RADIUS + 12) -> Optional[VertexItem]:
        """通过距离检测获取最近顶点，可排除源点用于拖拽磁吸。"""
        best_item = None
        best_dist2 = tolerance * tolerance
        for item in self._vertex_items.values():
            if exclude_id and item.vertex_id == exclude_id:
                continue
            dx = item.pos().x() - pos.x()
            dy = item.pos().y() - pos.y()
            dist2 = dx*dx + dy*dy
            if dist2 <= best_dist2:
                best_item = item
                best_dist2 = dist2
        return best_item

    def _vertex_at_scene_pos(self, pos: QPointF) -> Optional[VertexItem]:
        """通过距离检测获取指定位置的顶点"""
        return self._nearest_vertex_at_scene_pos(pos)

    # ========== 交互回调 ==========

    def _on_vertex_moved(self, vid: str, x: float, y: float):
        if self._snap_to_grid:
            x = round(x / self._grid_size) * self._grid_size
            y = round(y / self._grid_size) * self._grid_size
        self._model.set_vertex_position(vid, x, y)
        self._update_connected_edges(vid)

    def _on_vertex_clicked(self, vid: str):
        if self._edit_mode == EditMode.SMART:
            self.vertex_clicked.emit(vid)

    def _on_vertex_double_clicked(self, vid: str):
        self.vertex_double_clicked.emit(vid)

    def _on_vertex_right_clicked(self, vid: str):
        self.vertex_right_clicked.emit(vid, self.mapToScene(
            self.mapFromGlobal(self.cursor().pos())))

    def _on_vertex_drag_start(self, vid: str):
        self._drag_source = vid

    def _on_vertex_drag_finish(self, vid: str, x: float, y: float):
        if self._snap_to_grid:
            x = round(x / self._grid_size) * self._grid_size
            y = round(y / self._grid_size) * self._grid_size
        self.vertex_drag_finished.emit(vid, x, y)

    def _on_edge_clicked(self, u: str, v: str):
        self.edge_clicked.emit(u, v)

    def _on_edge_right_clicked(self, u: str, v: str):
        self.edge_right_clicked.emit(u, v, self.mapToScene(
            self.mapFromGlobal(self.cursor().pos())))

    def _edge_at_scene_pos(self, pos: QPointF) -> Optional[EdgeItem]:
        """通过形状检测获取指定位置的边"""
        for item in self._edge_items.values():
            if item.shape().contains(pos - item.pos()) if hasattr(item, 'shape') else False:
                return item
            # 备用：距离检测
            line = item._calc_line() if hasattr(item, '_calc_line') else None
            if line:
                # 简单检测：点到线段距离 < 10
                for pct in [0.1, 0.3, 0.5, 0.7, 0.9]:
                    pt = line.pointAtPercent(pct)
                    if abs(pt.x() - pos.x()) < 12 and abs(pt.y() - pos.y()) < 12:
                        return item
        return None

    def _status_msg(self, msg: str):
        """在状态栏显示临时消息（通过信号传递）"""
        print(f"[Canvas] {msg}")

    # ========== 背景绘制 ==========

    def drawBackground(self, painter: QPainter, rect: QRectF):
        # 填充背景
        painter.fillRect(rect, QBrush(CANVAS_BACKGROUND))

        # 绘制网格
        if self._show_grid:
            painter.setPen(QPen(CANVAS_GRID_COLOR, 0.5))
            left = int(rect.left()) - (int(rect.left()) % self._grid_size)
            top = int(rect.top()) - (int(rect.top()) % self._grid_size)

            for x in range(left, int(rect.right()), self._grid_size):
                painter.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))
            for y in range(top, int(rect.bottom()), self._grid_size):
                painter.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))

        # ── 空画布提示文字 ──
        if self._model and self._model.vertex_count() == 0:
            cx = self._scene.sceneRect().center().x()
            cy = self._scene.sceneRect().center().y()

            painter.setFont(QFont("Microsoft YaHei", 20))
            painter.setPen(QPen(QColor(180, 190, 205), 1))
            painter.drawText(QRectF(cx-300, cy-120, 600, 40),
                           Qt.AlignmentFlag.AlignCenter,
                           "📐 开始构建图论模型")

            painter.setFont(QFont("Microsoft YaHei", 11))
            painter.setPen(QPen(QColor(170, 180, 195), 1))
            tips = [
                "🧠 智能模式 — 三种操作无需切换",
                "🖱 双击空白 → 创建新顶点",
                "↔ 拖拽顶点到空白 → 移动顶点",
                "🔗 拖拽顶点到另一顶点 → 创建边（磁吸提示）",
                "🎯 按住 Shift 拖拽顶点 → 自主连边，源点不移动",
                "🗑 按 D 切换删除模式 · 按 H 切换平移模式",
                "📚 按 Ctrl+F1 打开完整使用教程",
            ]
            y = cy - 50
            for tip in tips:
                painter.drawText(QRectF(cx-280, y, 560, 22),
                               Qt.AlignmentFlag.AlignCenter, tip)
                y += 26

    # ── 标记源点/汇点 ──
    def mark_source_vertex(self, vid: str):
        item = self._vertex_items.get(vid)
        if item:
            item.set_source_marked(True)

    def mark_sink_vertex(self, vid: str):
        item = self._vertex_items.get(vid)
        if item:
            item.set_sink_marked(True)

    def clear_source_sink_marks(self):
        for item in self._vertex_items.values():
            item.set_source_marked(False)
            item.set_sink_marked(False)

    # ========== 动画接口（给动画引擎调用） ==========

    @pyqtSlot(str, object, int)
    def highlight_vertex(self, vertex_id: str, color: QColor, duration_ms: int):
        item = self._vertex_items.get(vertex_id)
        if item:
            item.animate_color_to(color, duration_ms)

    @pyqtSlot(str, str, object, int)
    def highlight_edge(self, u: str, v: str, color: QColor, duration_ms: int):
        for key in [(u, v), (v, u)]:
            item = self._edge_items.get(key)
            if item:
                item.animate_color_to(color, duration_ms)
                return

    @pyqtSlot(str, int)
    def pulse_vertex(self, vertex_id: str, duration_ms: int):
        item = self._vertex_items.get(vertex_id)
        if item:
            item.start_pulse_animation(duration_ms)

    @pyqtSlot(str, str)
    def set_vertex_extra_label(self, vertex_id: str, text: str):
        item = self._vertex_items.get(vertex_id)
        if item:
            item.set_extra_label(text)

    @pyqtSlot(str, str, str)
    def set_edge_extra_label(self, u: str, v: str, text: str):
        for key in [(u, v), (v, u)]:
            item = self._edge_items.get(key)
            if item:
                item.set_extra_label(text)
                return

    def set_edge_style(self, u: str, v: str, style: int):
        style_map = {
            EdgeStyle.SOLID.value: Qt.PenStyle.SolidLine,
            EdgeStyle.DASHED.value: Qt.PenStyle.DashLine,
            EdgeStyle.DOTTED.value: Qt.PenStyle.DotLine,
            EdgeStyle.DASHDOT.value: Qt.PenStyle.DashDotLine,
        }
        pen_style = style_map.get(style, Qt.PenStyle.SolidLine)
        for key in [(u, v), (v, u)]:
            item = self._edge_items.get(key)
            if item:
                item.set_style(pen_style)
                return

    def clear_extra_labels(self):
        for item in self._vertex_items.values():
            item.set_extra_label("")
        for item in self._edge_items.values():
            item.set_extra_label("")

    @pyqtSlot()
    def reset_highlights(self):
        for vid, item in self._vertex_items.items():
            vertex = self._model.get_vertex(vid) if self._model else None
            item.set_fill_color(vertex.color if vertex else QColor(VERTEX_DEFAULT_FILL))
            item.set_extra_label("")
        for key, item in self._edge_items.items():
            edge = self._model.get_edge(*key) if self._model else None
            item.set_color(edge.color if edge else QColor(EDGE_DEFAULT_COLOR))
            item.set_extra_label("")
