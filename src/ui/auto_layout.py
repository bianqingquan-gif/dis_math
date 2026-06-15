"""自动布局引擎"""
from typing import Dict, List, Tuple
import math
import random

from src.core.graph_model import GraphModel
from src.utils.constants import LayoutType


class LayoutEngine:
    """自动布局引擎 —— 提供多种图布局算法"""

    def __init__(self, graph_model: GraphModel):
        self.model = graph_model
        self._area_width = 3000
        self._area_height = 2000
        self._iterations = 100

    def compute_layout(self, layout_type: LayoutType,
                       **kwargs) -> Dict[str, Tuple[float, float]]:
        """计算布局，返回 {vertex_id: (x, y)}"""
        handlers = {
            LayoutType.FORCE_DIRECTED: self._force_directed,
            LayoutType.CIRCULAR: self._circular,
            LayoutType.HIERARCHICAL: self._hierarchical,
            LayoutType.GRID: self._grid,
            LayoutType.BIPARTITE: self._bipartite,
        }
        handler = handlers.get(layout_type, self._force_directed)
        return handler(**kwargs)

    def _force_directed(self, **kwargs) -> Dict[str, Tuple[float, float]]:
        """Fruchterman-Reingold 力导向布局"""
        vertices = self.model.get_vertex_ids()
        n = len(vertices)
        if n == 0:
            return {}

        area_w = kwargs.get('width', self._area_width)
        area_h = kwargs.get('height', self._area_height)
        iterations = kwargs.get('iterations', self._iterations)

        k = math.sqrt(area_w * area_h / n) if n > 0 else 100

        # 初始化随机位置
        pos = {v: (random.uniform(area_w*0.25, area_w*0.75),
                   random.uniform(area_h*0.25, area_h*0.75))
               for v in vertices}

        def cool(t, total):
            return area_w * 0.1 * (1 - t / total)

        for iter_idx in range(iterations):
            temp = cool(iter_idx, iterations)
            disp = {v: [0.0, 0.0] for v in vertices}

            # 斥力
            for i, u in enumerate(vertices):
                for v in vertices[i+1:]:
                    dx = pos[u][0] - pos[v][0]
                    dy = pos[u][1] - pos[v][1]
                    dist = max(math.sqrt(dx*dx + dy*dy), 0.01)
                    force = k * k / dist
                    fx = dx / dist * force
                    fy = dy / dist * force
                    disp[u][0] += fx
                    disp[u][1] += fy
                    disp[v][0] -= fx
                    disp[v][1] -= fy

            # 引力
            for e in self.model.get_all_edges():
                u, v = e.source, e.target
                if u not in pos or v not in pos:
                    continue
                dx = pos[u][0] - pos[v][0]
                dy = pos[u][1] - pos[v][1]
                dist = max(math.sqrt(dx*dx + dy*dy), 0.01)
                force = dist * dist / k
                fx = dx / dist * force
                fy = dy / dist * force
                disp[u][0] -= fx
                disp[u][1] -= fy
                disp[v][0] += fx
                disp[v][1] += fy

            # 应用位移
            for v in vertices:
                d = math.sqrt(disp[v][0]**2 + disp[v][1]**2)
                if d > 0:
                    scale = min(d, temp) / d
                    pos[v] = (pos[v][0] + disp[v][0] * scale,
                             pos[v][1] + disp[v][1] * scale)
                    pos[v] = (max(50, min(area_w - 50, pos[v][0])),
                             max(50, min(area_h - 50, pos[v][1])))

        return pos

    def _circular(self, **kwargs) -> Dict[str, Tuple[float, float]]:
        """圆形布局"""
        vertices = self.model.get_vertex_ids()
        n = len(vertices)
        if n == 0:
            return {}

        cx = kwargs.get('cx', self._area_width / 2)
        cy = kwargs.get('cy', self._area_height / 2)
        radius = kwargs.get('radius', min(self._area_width, self._area_height) * 0.35)

        pos = {}
        for i, v in enumerate(vertices):
            angle = 2 * math.pi * i / n - math.pi / 2
            pos[v] = (cx + radius * math.cos(angle),
                     cy + radius * math.sin(angle))
        return pos

    def _hierarchical(self, **kwargs) -> Dict[str, Tuple[float, float]]:
        """分层布局（适合DAG和树）"""
        vertices = self.model.get_vertex_ids()
        n = len(vertices)
        if n == 0:
            return {}

        # 计算每个顶点的层级（拓扑排序思想）
        indegree = {v: self.model.get_in_degree(v) for v in vertices}
        layer = {}
        queue = [v for v in vertices if indegree[v] == 0]
        if not queue:
            queue = [vertices[0]]

        for v in queue:
            layer[v] = 0

        head = 0
        while head < len(queue):
            u = queue[head]
            head += 1
            for v in self.model.get_out_neighbors(u):
                if v not in layer:
                    layer[v] = layer.get(u, 0) + 1
                    queue.append(v)
                else:
                    layer[v] = max(layer[v], layer.get(u, 0) + 1)

        # 没有入边的顶点
        for v in vertices:
            if v not in layer:
                layer[v] = 0

        max_layer = max(layer.values(), default=0) + 1
        layer_vertices = {}
        for v, l in layer.items():
            layer_vertices.setdefault(l, []).append(v)

        area_w = kwargs.get('width', self._area_width)
        area_h = kwargs.get('height', self._area_height)

        pos = {}
        for l, vlist in layer_vertices.items():
            y = 100 + l * (area_h - 200) / max(max_layer, 1)
            for i, v in enumerate(vlist):
                x = 100 + (i + 1) * (area_w - 200) / (len(vlist) + 1)
                pos[v] = (x, y)

        return pos

    def _grid(self, **kwargs) -> Dict[str, Tuple[float, float]]:
        """网格布局"""
        vertices = self.model.get_vertex_ids()
        n = len(vertices)
        if n == 0:
            return {}

        cols = kwargs.get('cols', int(math.ceil(math.sqrt(n))))
        rows = int(math.ceil(n / cols))
        spacing = kwargs.get('spacing', 150)
        start_x = kwargs.get('start_x', 200)
        start_y = kwargs.get('start_y', 200)

        pos = {}
        for i, v in enumerate(vertices):
            row = i // cols
            col = i % cols
            pos[v] = (start_x + col * spacing,
                     start_y + row * spacing)
        return pos

    def _bipartite(self, left_set: List[str] = None,
                   right_set: List[str] = None, **kwargs
                   ) -> Dict[str, Tuple[float, float]]:
        """二分图布局"""
        from src.core.graph_property import GraphProperty
        is_bip, (l, r) = GraphProperty.is_bipartite(self.model)

        left = left_set or l
        right = right_set or r

        spacing = kwargs.get('spacing', 120)
        center_x = self._area_width / 2
        start_y = 150

        pos = {}
        for i, v in enumerate(left):
            pos[v] = (center_x - 300, start_y + i * spacing)
        for i, v in enumerate(right):
            pos[v] = (center_x + 300, start_y + i * spacing)

        return pos
