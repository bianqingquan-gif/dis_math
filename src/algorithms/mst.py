"""最小生成树算法：Prim / Kruskal"""
import heapq
from typing import Dict, List, Tuple, Optional

from src.core.graph_model import GraphModel
from src.core.step_recorder import StepRecorder, AlgorithmResult
from src.algorithms.base import AlgorithmBase


class PrimAlgorithm(AlgorithmBase):
    """Prim 最小生成树"""

    @staticmethod
    def name(): return "Prim 最小生成树"
    @staticmethod
    def name_en(): return "prim"
    @staticmethod
    def description(): return "从一个顶点开始，每次选择连通当前树与外部的最小权边"
    @staticmethod
    def complexity(): return "O(E log V)"
    @staticmethod
    def category(): return "最小生成树"
    @staticmethod
    def chapter(): return 6
    @staticmethod
    def requires_weighted(): return True

    def run(self, start_vertex: str = None, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        vertices = self.graph.get_vertex_ids()
        if not vertices:
            return self.make_result(False, "图中没有顶点")
        if not start_vertex:
            start_vertex = vertices[0]

        mst_edges: List[Tuple[str, str]] = []
        mst_weight: float = 0
        visited = set()
        # 优先队列: (weight, u, v) 表示从u到v的边
        pq: List[Tuple[float, str, str]] = []

        def add_edges(vid: str):
            for neighbor in self.graph.get_neighbors(vid):
                if neighbor not in visited:
                    edge = self.graph.get_edge(vid, neighbor)
                    weight = edge.weight if edge else 1.0
                    heapq.heappush(pq, (weight, vid, neighbor))

        visited.add(start_vertex)
        add_edges(start_vertex)
        self.record_step(
            f"从顶点 {self.graph.get_vertex(start_vertex).label} 开始构建MST",
            highlighted_vertices=[start_vertex],
            vertex_colors={start_vertex: "#00C853"},
        )

        step = 0
        while pq and len(visited) < len(vertices):
            weight, u, v = heapq.heappop(pq)
            if v in visited:
                self.record_step(
                    f"跳过边 {self.graph.get_vertex(u).label}→"
                    f"{self.graph.get_vertex(v).label}（{v}已在树中）",
                    highlighted_edges=[(u, v)],
                    edge_colors={f"{u},{v}": "#BDBDBD"},
                )
                continue

            visited.add(v)
            mst_edges.append((u, v))
            mst_weight += weight
            step += 1

            self.record_step(
                f"步骤{step}: 加入MST边 {self.graph.get_vertex(u).label}→"
                f"{self.graph.get_vertex(v).label}，权重={weight:.1f}",
                highlighted_vertices=[v],
                highlighted_edges=[(u, v)],
                vertex_colors={v: "#32CD32"},
                edge_colors={f"{u},{v}": "#32CD32"},
                data_snapshot={
                    "mst_weight": mst_weight,
                    "visited_count": len(visited),
                },
            )

            add_edges(v)

        self.record_step(
            f"MST构建完成！总权重 = {mst_weight:.1f}，{len(mst_edges)}条边",
            highlighted_edges=mst_edges,
            edge_colors={f"{u},{v}": "#00C853" for u, v in mst_edges},
            edge_labels_extra={f"{u},{v}": "MST" for u, v in mst_edges},
            vertex_colors={v: "#90CAF9" for v in visited},
            data_snapshot={"mst_edges": list(mst_edges), "total_weight": mst_weight},
            duration_ms=1400,
        )
        self.recorder.finish_recording()
        return self.make_result(True,
            f"Prim完成，MST总权重={mst_weight:.1f}",
            {"mst_edges": mst_edges, "total_weight": mst_weight})


class KruskalAlgorithm(AlgorithmBase):
    """Kruskal 最小生成树"""

    @staticmethod
    def name(): return "Kruskal 最小生成树"
    @staticmethod
    def name_en(): return "kruskal"
    @staticmethod
    def description(): return "所有边按权值排序，贪心加入不构成环的最小边"
    @staticmethod
    def complexity(): return "O(E log E)"
    @staticmethod
    def category(): return "最小生成树"
    @staticmethod
    def chapter(): return 6
    @staticmethod
    def requires_weighted(): return True

    def run(self, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        vertices = self.graph.get_vertex_ids()
        edges = self.graph.get_all_edges()
        if not vertices or not edges:
            return self.make_result(False, "图中没有顶点或边")

        # 排序所有边
        sorted_edges = sorted(edges, key=lambda e: e.weight)

        self.record_step(
            f"共{len(sorted_edges)}条边，按权重排序：",
            data_snapshot={"sorted": [(e.source, e.target, e.weight) 
                                       for e in sorted_edges[:10]]},
        )
        for i, e in enumerate(sorted_edges[:min(10, len(sorted_edges))]):
            self.record_step(
                f"  {i+1}. {self.graph.get_vertex(e.source).label}→"
                f"{self.graph.get_vertex(e.target).label}: {e.weight:.1f}"
            )

        # 并查集
        parent = {v: v for v in vertices}
        rank = {v: 0 for v in vertices}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(x, y):
            rx, ry = find(x), find(y)
            if rx == ry:
                return False
            if rank[rx] < rank[ry]:
                parent[rx] = ry
            elif rank[rx] > rank[ry]:
                parent[ry] = rx
            else:
                parent[ry] = rx
                rank[rx] += 1
            return True

        # 连通分量颜色映射
        component_colors = {}
        color_idx = 0

        def get_component_color(vid):
            root = find(vid)
            if root not in component_colors:
                nonlocal color_idx
                from src.utils.constants import COLORING_PALETTE
                component_colors[root] = COLORING_PALETTE[
                    color_idx % len(COLORING_PALETTE)].name()
                color_idx += 1
            return component_colors[root]

        mst_edges = []
        mst_weight = 0
        step = 0

        for edge in sorted_edges:
            u, v = edge.source, edge.target
            w = edge.weight
            ru, rv = find(u), find(v)

            if ru != rv:
                union(u, v)
                mst_edges.append((u, v))
                mst_weight += w
                step += 1

                self.record_step(
                    f"步骤{step}: 接受边 {self.graph.get_vertex(u).label}→"
                    f"{self.graph.get_vertex(v).label}，权重={w:.1f}",
                    highlighted_edges=[(u, v)],
                    edge_colors={f"{u},{v}": "#32CD32"},
                    data_snapshot={
                        "mst_weight": mst_weight,
                        "components": "合并两个连通分量",
                    },
                )
            else:
                self.record_step(
                    f"拒绝边 {self.graph.get_vertex(u).label}→"
                    f"{self.graph.get_vertex(v).label}（权重={w:.1f}），"
                    f"会形成环！",
                    highlighted_edges=[(u, v)],
                    edge_colors={f"{u},{v}": "#C62828"},
                )

        self.record_step(
            f"MST构建完成！总权重 = {mst_weight:.1f}",
            highlighted_edges=mst_edges,
            edge_colors={f"{u},{v}": "#00C853" for u, v in mst_edges},
            edge_labels_extra={f"{u},{v}": "MST" for u, v in mst_edges},
            data_snapshot={"mst_edges": list(mst_edges), "total_weight": mst_weight},
            duration_ms=1400,
        )
        self.recorder.finish_recording()
        return self.make_result(True,
            f"Kruskal完成，MST总权重={mst_weight:.1f}",
            {"mst_edges": mst_edges, "total_weight": mst_weight})
