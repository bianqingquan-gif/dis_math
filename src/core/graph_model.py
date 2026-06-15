"""图数据模型 - 系统的单一真值源"""
from __future__ import annotations
import uuid
from typing import List, Tuple, Optional, Dict, OrderedDict as ODType
from collections import OrderedDict
from copy import deepcopy

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtGui import QColor

from src.core.graph_elements import Vertex, Edge
from src.utils.constants import (
    VERTEX_DEFAULT_FILL, EDGE_DEFAULT_COLOR,
    MAX_VERTICES, MAX_EDGES
)


class GraphModel(QObject):
    """图数据模型 —— 系统的唯一真值源 (Single Source of Truth)

    管理所有顶点和边的增删改查，通过信号通知视图更新。
    """

    # ==================== 信号 ====================
    graph_changed = pyqtSignal()
    vertex_added = pyqtSignal(str, float, float)
    vertex_removed = pyqtSignal(str)
    vertex_moved = pyqtSignal(str, float, float)
    vertex_label_changed = pyqtSignal(str, str)
    vertex_color_changed = pyqtSignal(str, QColor)
    edge_added = pyqtSignal(str, str, float)
    edge_removed = pyqtSignal(str, str)
    edge_weight_changed = pyqtSignal(str, str, float)
    edge_color_changed = pyqtSignal(str, str, QColor)
    graph_cleared = pyqtSignal()
    selection_changed = pyqtSignal()

    def __init__(self, directed: bool = False, weighted: bool = False):
        super().__init__()
        self.directed = directed
        self.weighted = weighted
        self.name: str = "未命名图"

        # 使用 OrderedDict 保持插入顺序
        self._vertices: OrderedDict[str, Vertex] = OrderedDict()
        self._edges: OrderedDict[Tuple[str, str], Edge] = OrderedDict()

        # 选择状态
        self._selected_vertices: set = set()
        self._selected_edges: set = set()

        # ── 撤销/重做栈 ──
        self._undo_stack: List[dict] = []
        self._redo_stack: List[dict] = []
        self._undo_enabled: bool = True
        self._max_undo: int = 50

        # ── 源点/汇点标记（供算法用） ──
        self._source_vertex: Optional[str] = None
        self._sink_vertex: Optional[str] = None

    # ==================== 顶点操作 ====================

    def add_vertex(self, x: float = 0.0, y: float = 0.0,
                   label: str = None) -> str:
        """添加顶点，返回顶点ID"""
        if len(self._vertices) >= MAX_VERTICES:
            raise ValueError(f"顶点数量已达到上限 {MAX_VERTICES}")
        self._push_undo()
        vid = str(uuid.uuid4())[:8]
        if label is None:
            label = self._next_default_label()
        vertex = Vertex(id=vid, label=label, x=x, y=y)
        self._vertices[vid] = vertex
        self.vertex_added.emit(vid, x, y)
        self.graph_changed.emit()
        return vid

    def remove_vertex(self, vertex_id: str) -> None:
        """删除顶点及其关联的所有边"""
        if vertex_id not in self._vertices:
            return
        self._push_undo()
        # 删除关联边
        edges_to_remove = []
        for (u, v), edge in self._edges.items():
            if u == vertex_id or v == vertex_id:
                edges_to_remove.append((u, v))
        for key in edges_to_remove:
            self._remove_edge_internal(key[0], key[1], push_undo=False)

        del self._vertices[vertex_id]
        self._selected_vertices.discard(vertex_id)
        self.vertex_removed.emit(vertex_id)
        self.graph_changed.emit()

    def get_vertex(self, vertex_id: str) -> Optional[Vertex]:
        return self._vertices.get(vertex_id)

    def get_all_vertices(self) -> List[Vertex]:
        return list(self._vertices.values())

    def get_vertex_ids(self) -> List[str]:
        return list(self._vertices.keys())

    def set_vertex_position(self, vertex_id: str,
                           x: float, y: float) -> None:
        vertex = self._vertices.get(vertex_id)
        if vertex:
            vertex.x = x
            vertex.y = y
            self.vertex_moved.emit(vertex_id, x, y)

    def set_vertex_label(self, vertex_id: str, label: str) -> None:
        vertex = self._vertices.get(vertex_id)
        if vertex and vertex.label != label:
            self._push_undo()
            vertex.label = label
            self.vertex_label_changed.emit(vertex_id, label)
            self.graph_changed.emit()

    def set_vertex_color(self, vertex_id: str, color: QColor) -> None:
        vertex = self._vertices.get(vertex_id)
        if vertex:
            vertex.color = QColor(color)
            self.vertex_color_changed.emit(vertex_id, QColor(color))

    def set_vertex_border_color(self, vertex_id: str, color: QColor) -> None:
        vertex = self._vertices.get(vertex_id)
        if vertex:
            vertex.border_color = QColor(color)

    def vertex_count(self) -> int:
        return len(self._vertices)

    # ==================== 边操作 ====================

    def add_edge(self, u: str, v: str, weight: float = 1.0,
                 directed: bool = None) -> bool:
        """添加边，返回是否成功"""
        if u not in self._vertices or v not in self._vertices:
            return False
        if u == v:
            return False  # 暂不支持自环
        if len(self._edges) >= MAX_EDGES:
            raise ValueError(f"边数量已达到上限 {MAX_EDGES}")

        is_directed = directed if directed is not None else self.directed

        # 检查重边
        key = (u, v)
        if key in self._edges:
            return False
        if not is_directed and (v, u) in self._edges:
            return False

        self._push_undo()
        edge = Edge(source=u, target=v, weight=weight, directed=is_directed)
        self._edges[key] = edge
        self.edge_added.emit(u, v, weight)
        self.graph_changed.emit()
        return True

    def remove_edge(self, u: str, v: str) -> None:
        if self._remove_edge_internal(u, v):
            self.graph_changed.emit()

    def _remove_edge_internal(self, u: str, v: str, push_undo: bool = True) -> bool:
        key = (u, v)
        rev_key = (v, u)
        if key in self._edges:
            if push_undo:
                self._push_undo()
            del self._edges[key]
            self._selected_edges.discard(key)
            self.edge_removed.emit(u, v)
            return True
        elif rev_key in self._edges and not self._edges[rev_key].directed:
            if push_undo:
                self._push_undo()
            del self._edges[rev_key]
            self._selected_edges.discard(rev_key)
            self.edge_removed.emit(v, u)
            return True
        return False

    def get_edge(self, u: str, v: str) -> Optional[Edge]:
        edge = self._edges.get((u, v))
        if edge:
            return edge
        edge = self._edges.get((v, u))
        if edge and not edge.directed:
            return edge
        return None

    def get_all_edges(self) -> List[Edge]:
        return list(self._edges.values())

    def set_edge_weight(self, u: str, v: str, weight: float) -> None:
        edge = self.get_edge(u, v)
        if edge and edge.weight != weight:
            self._push_undo()
            edge.weight = weight
            self.edge_weight_changed.emit(u, v, weight)
            self.graph_changed.emit()

    def set_edge_color(self, u: str, v: str, color: QColor) -> None:
        edge = self.get_edge(u, v)
        if edge:
            edge.color = QColor(color)
            self.edge_color_changed.emit(u, v, QColor(color))

    def set_edge_style(self, u: str, v: str, style: int) -> None:
        edge = self.get_edge(u, v)
        if edge:
            edge.style = style

    def edge_count(self) -> int:
        return len(self._edges)

    def has_edge(self, u: str, v: str) -> bool:
        if (u, v) in self._edges:
            return True
        edge = self._edges.get((v, u))
        return edge is not None and not edge.directed

    def get_edge_key(self, u: str, v: str) -> Optional[Tuple[str, str]]:
        """获取边的规范键"""
        if (u, v) in self._edges:
            return (u, v)
        edge = self._edges.get((v, u))
        if edge and not edge.directed:
            return (v, u)
        return None

    # ==================== 源点/汇点 ====================

    def set_source_vertex(self, vertex_id: Optional[str]) -> None:
        self._source_vertex = vertex_id

    def get_source_vertex(self) -> Optional[str]:
        return self._source_vertex

    def set_sink_vertex(self, vertex_id: Optional[str]) -> None:
        self._sink_vertex = vertex_id

    def get_sink_vertex(self) -> Optional[str]:
        return self._sink_vertex

    # ==================== 撤销/重做 ====================

    def _push_undo(self) -> None:
        """保存当前状态到撤销栈"""
        if not self._undo_enabled:
            return
        snapshot = {
            'vertices': OrderedDict((k, v.copy()) for k, v in self._vertices.items()),
            'edges': OrderedDict((k, e.copy()) for k, e in self._edges.items()),
            'directed': self.directed,
            'weighted': self.weighted,
            'name': self.name,
        }
        self._undo_stack.append(snapshot)
        if len(self._undo_stack) > self._max_undo:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def undo(self) -> bool:
        if not self._undo_stack:
            return False
        # 当前状态压入重做栈
        current = {
            'vertices': OrderedDict((k, v.copy()) for k, v in self._vertices.items()),
            'edges': OrderedDict((k, e.copy()) for k, e in self._edges.items()),
            'directed': self.directed,
            'weighted': self.weighted,
            'name': self.name,
        }
        self._redo_stack.append(current)

        # 恢复上一个状态
        snapshot = self._undo_stack.pop()
        self._undo_enabled = False
        self._vertices = snapshot['vertices']
        self._edges = snapshot['edges']
        self.directed = snapshot['directed']
        self.weighted = snapshot['weighted']
        self.name = snapshot['name']
        self._undo_enabled = True
        self._selected_vertices.clear()
        self._selected_edges.clear()
        self.graph_changed.emit()
        return True

    def redo(self) -> bool:
        if not self._redo_stack:
            return False
        # 当前状态压入撤销栈
        current = {
            'vertices': OrderedDict((k, v.copy()) for k, v in self._vertices.items()),
            'edges': OrderedDict((k, e.copy()) for k, e in self._edges.items()),
            'directed': self.directed,
            'weighted': self.weighted,
            'name': self.name,
        }
        self._undo_stack.append(current)

        # 恢复重做状态
        snapshot = self._redo_stack.pop()
        self._undo_enabled = False
        self._vertices = snapshot['vertices']
        self._edges = snapshot['edges']
        self.directed = snapshot['directed']
        self.weighted = snapshot['weighted']
        self.name = snapshot['name']
        self._undo_enabled = True
        self._selected_vertices.clear()
        self._selected_edges.clear()
        self.graph_changed.emit()
        return True

    def can_undo(self) -> bool:
        return len(self._undo_stack) > 0

    def can_redo(self) -> bool:
        return len(self._redo_stack) > 0

    def clear(self) -> None:
        if not self._vertices and not self._edges:
            self._selected_vertices.clear()
            self._selected_edges.clear()
            self._source_vertex = None
            self._sink_vertex = None
            self.graph_cleared.emit()
            self.graph_changed.emit()
            return
        self._push_undo()
        self._vertices.clear()
        self._edges.clear()
        self._selected_vertices.clear()
        self._selected_edges.clear()
        self._source_vertex = None
        self._sink_vertex = None
        self.graph_cleared.emit()
        self.graph_changed.emit()

    def get_neighbors(self, vertex_id: str) -> List[str]:
        """获取所有邻居（无向图=相邻，有向图=出边目标）"""
        neighbors = set()
        for (u, v), edge in self._edges.items():
            if u == vertex_id:
                neighbors.add(v)
            if v == vertex_id and not edge.directed:
                neighbors.add(u)
        return list(neighbors)

    def get_out_neighbors(self, vertex_id: str) -> List[str]:
        """出边邻居"""
        return [v for (u, v) in self._edges if u == vertex_id]

    def get_in_neighbors(self, vertex_id: str) -> List[str]:
        """入边邻居"""
        if self.directed:
            return [u for (u, v), e in self._edges.items() 
                   if v == vertex_id and e.directed]
        return self.get_out_neighbors(vertex_id)

    def get_degree(self, vertex_id: str) -> int:
        count = 0
        for (u, v) in self._edges:
            if u == vertex_id or v == vertex_id:
                count += 1
        return count

    def get_in_degree(self, vertex_id: str) -> int:
        return sum(1 for (u, v) in self._edges if v == vertex_id)

    def get_out_degree(self, vertex_id: str) -> int:
        return sum(1 for (u, v) in self._edges if u == vertex_id)

    # ==================== 选中状态 ====================

    def select_vertex(self, vertex_id: str) -> None:
        if vertex_id in self._vertices:
            self._selected_vertices.add(vertex_id)
            self._vertices[vertex_id].selected = True
            self.selection_changed.emit()

    def deselect_vertex(self, vertex_id: str) -> None:
        self._selected_vertices.discard(vertex_id)
        if vertex_id in self._vertices:
            self._vertices[vertex_id].selected = False
        self.selection_changed.emit()

    def select_edge(self, u: str, v: str) -> None:
        key = self.get_edge_key(u, v)
        if key:
            self._selected_edges.add(key)
            self._edges[key].selected = True
            self.selection_changed.emit()

    def deselect_edge(self, u: str, v: str) -> None:
        key = self.get_edge_key(u, v)
        if key:
            self._selected_edges.discard(key)
            if key in self._edges:
                self._edges[key].selected = False
            self.selection_changed.emit()

    def clear_selection(self) -> None:
        for vid in self._selected_vertices:
            if vid in self._vertices:
                self._vertices[vid].selected = False
        for key in self._selected_edges:
            if key in self._edges:
                self._edges[key].selected = False
        self._selected_vertices.clear()
        self._selected_edges.clear()
        self.selection_changed.emit()

    def get_selected_vertices(self) -> List[str]:
        return list(self._selected_vertices)

    def get_selected_edges(self) -> List[Tuple[str, str]]:
        return list(self._selected_edges)

    # ==================== 序列化 ====================

    def to_dict(self) -> dict:
        return {
            "format": "graphlab-edu",
            "version": "1.0",
            "metadata": {"name": self.name},
            "graph": {
                "directed": self.directed,
                "weighted": self.weighted,
                "vertices": [v.to_dict() for v in self._vertices.values()],
                "edges": [e.to_dict() for e in self._edges.values()],
            }
        }

    @classmethod
    def from_dict(cls, data: dict) -> "GraphModel":
        gdata = data.get("graph", data)
        model = cls(
            directed=gdata.get("directed", False),
            weighted=gdata.get("weighted", False),
        )
        meta = data.get("metadata", {})
        model.name = meta.get("name", "未命名图")

        # 阻止信号，批量加载
        model.blockSignals(True)
        for vd in gdata.get("vertices", []):
            vertex = Vertex.from_dict(vd)
            model._vertices[vertex.id] = vertex
        for ed in gdata.get("edges", []):
            edge = Edge.from_dict(ed)
            model._edges[edge.key] = edge
        model.blockSignals(False)
        model.graph_changed.emit()
        return model

    # ==================== NetworkX 桥接 ====================

    def to_networkx(self):
        """转换为 NetworkX 图"""
        import networkx as nx
        if self.directed:
            g = nx.DiGraph()
        else:
            g = nx.Graph()

        for v in self._vertices.values():
            g.add_node(v.id, label=v.label, pos=(v.x, v.y))
        for e in self._edges.values():
            g.add_edge(e.source, e.target, weight=e.weight)
        return g

    def from_networkx(self, g) -> None:
        """从 NetworkX 图加载"""
        import networkx as nx
        self.directed = isinstance(g, (nx.DiGraph, nx.MultiDiGraph))
        self.blockSignals(True)
        self.clear()
        for node, data in g.nodes(data=True):
            pos = data.get('pos', (0, 0))
            label = data.get('label', str(node))
            vid = str(node)
            vertex = Vertex(id=vid, label=label,
                          x=pos[0] if isinstance(pos, tuple) else 0,
                          y=pos[1] if isinstance(pos, tuple) else 0)
            self._vertices[vid] = vertex
        for u, v, data in g.edges(data=True):
            weight = data.get('weight', 1.0)
            edge = Edge(source=str(u), target=str(v), weight=weight,
                       directed=self.directed)
            self._edges[(str(u), str(v))] = edge
        self.blockSignals(False)
        self.graph_changed.emit()

    # ==================== 辅助方法 ====================

    def _next_default_label(self) -> str:
        """生成默认顶点标签: A, B, C, ... Z, AA, AB, ..."""
        used = {v.label for v in self._vertices.values()}
        n = len(self._vertices)
        label = ""
        temp = n
        while True:
            label = chr(65 + (temp % 26)) + label
            temp = temp // 26 - 1
            if temp < 0:
                break
        # 确保唯一
        while label in used:
            n += 1
            label = ""
            temp = n
            while True:
                label = chr(65 + (temp % 26)) + label
                temp = temp // 26 - 1
                if temp < 0:
                    break
        return label

    def reset_all_colors(self) -> None:
        """重置所有顶点和边的颜色为默认"""
        for v in self._vertices.values():
            v.color = QColor(VERTEX_DEFAULT_FILL)
            self.vertex_color_changed.emit(v.id, QColor(v.color))
        for e in self._edges.values():
            e.color = QColor(EDGE_DEFAULT_COLOR)
            self.edge_color_changed.emit(e.source, e.target, QColor(e.color))
        self.graph_changed.emit()
