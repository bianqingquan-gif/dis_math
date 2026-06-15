"""图的遍历算法：DFS / BFS / 边分类"""
from collections import deque
from typing import List, Set

from src.core.graph_model import GraphModel
from src.core.step_recorder import StepRecorder, AlgorithmResult
from src.algorithms.base import AlgorithmBase


class DFSTraversal(AlgorithmBase):
    """深度优先搜索"""

    @staticmethod
    def name(): return "DFS 深度优先搜索"
    @staticmethod
    def name_en(): return "dfs"
    @staticmethod
    def description(): return "沿路径尽可能深入，无法继续时回溯"
    @staticmethod
    def complexity(): return "O(V + E)"
    @staticmethod
    def category(): return "遍历"
    @staticmethod
    def chapter(): return 4

    def run(self, start_vertex: str = None, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        if not start_vertex:
            vertices = self.graph.get_vertex_ids()
            if not vertices:
                return self.make_result(False, "图中没有顶点")
            start_vertex = vertices[0]

        visited = set()
        discovery_order = []
        discovery_time = {}
        finish_time = {}
        self._time = 0
        tree_edges = []
        back_edges = []

        def dfs(u: str):
            self._time += 1
            discovery_time[u] = self._time
            visited.add(u)
            discovery_order.append(u)

            self.record_step(
                f"访问顶点 {self.graph.get_vertex(u).label}({u})，发现时间 = {self._time}",
                highlighted_vertices=[u],
                vertex_colors={u: "#FFA500"},
                vertex_labels_extra={u: f"d={self._time}"},
                data_snapshot={
                    "stack": list(discovery_order),
                    "visited": list(visited),
                    "discovery_time": dict(discovery_time),
                },
            )

            for v in self.graph.get_neighbors(u):
                if v not in visited:
                    tree_edges.append((u, v))
                    self.record_step(
                        f"树边: {self.graph.get_vertex(u).label} → {self.graph.get_vertex(v).label}",
                        highlighted_edges=[(u, v)],
                        edge_colors={f"{u},{v}": "#2E7D32"},
                    )
                    dfs(v)
                elif v in discovery_time and v not in finish_time:
                    back_edges.append((u, v))
                    self.record_step(
                        f"回边: {self.graph.get_vertex(u).label} → {self.graph.get_vertex(v).label}（检测到环！）",
                        highlighted_edges=[(u, v)],
                        edge_colors={f"{u},{v}": "#C62828"},
                    )

            self._time += 1
            finish_time[u] = self._time
            self.record_step(
                f"完成顶点 {self.graph.get_vertex(u).label}({u})，完成时间 = {self._time}",
                highlighted_vertices=[u],
                vertex_colors={u: "#B0C4DE"},
                vertex_labels_extra={u: f"d={discovery_time[u]}/f={self._time}"},
            )

        self.record_step(f"从顶点 {self.graph.get_vertex(start_vertex).label} 开始 DFS")
        dfs(start_vertex)

        # 处理剩下的连通分量
        for vid in self.graph.get_vertex_ids():
            if vid not in visited:
                self.record_step(f"发现新的连通分量，从 {self.graph.get_vertex(vid).label} 开始")
                dfs(vid)

        final_vertex_labels = {
            v: f"d={discovery_time[v]}/f={finish_time[v]}"
            for v in discovery_time if v in finish_time
        }
        final_edge_colors = {f"{u},{v}": "#2E7D32" for u, v in tree_edges}
        final_edge_colors.update({f"{u},{v}": "#C62828" for u, v in back_edges})
        self.record_step(
            f"DFS 总览：访问序列 {' → '.join(self.graph.get_vertex(v).label for v in discovery_order)}",
            highlighted_vertices=discovery_order,
            highlighted_edges=tree_edges + back_edges,
            vertex_labels_extra=final_vertex_labels,
            edge_colors=final_edge_colors,
            data_snapshot={
                "discovery_order": list(discovery_order),
                "tree_edges": list(tree_edges),
                "back_edges": list(back_edges),
            },
            duration_ms=1400,
        )

        self.recorder.finish_recording()
        return self.make_result(True,
            f"DFS完成，访问了{len(discovery_order)}个顶点",
            {
                "discovery_order": discovery_order,
                "discovery_time": discovery_time,
                "finish_time": finish_time,
                "tree_edges": tree_edges,
                "back_edges": back_edges,
            })


class BFSTraversal(AlgorithmBase):
    """广度优先搜索"""

    @staticmethod
    def name(): return "BFS 广度优先搜索"
    @staticmethod
    def name_en(): return "bfs"
    @staticmethod
    def description(): return "按层扩展，先访问离起点近的顶点"
    @staticmethod
    def complexity(): return "O(V + E)"
    @staticmethod
    def category(): return "遍历"
    @staticmethod
    def chapter(): return 4

    def run(self, start_vertex: str = None, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        if not start_vertex:
            vertices = self.graph.get_vertex_ids()
            if not vertices:
                return self.make_result(False, "图中没有顶点")
            start_vertex = vertices[0]

        visited = set()
        distance = {}
        parent = {}
        level_order = []
        tree_edges = []
        queue = deque()

        self.record_step(f"从顶点 {self.graph.get_vertex(start_vertex).label} 开始 BFS")

        visited.add(start_vertex)
        distance[start_vertex] = 0
        parent[start_vertex] = None
        queue.append(start_vertex)
        current_level = 0

        self.record_step(
            f"第{current_level}层: 顶点 {self.graph.get_vertex(start_vertex).label} 入队，dist=0",
            highlighted_vertices=[start_vertex],
            vertex_colors={start_vertex: "#00C853"},
            vertex_labels_extra={start_vertex: "dist=0"},
            data_snapshot={"queue": list(queue), "dist": dict(distance)},
        )

        while queue:
            u = queue.popleft()
            level_order.append(u)
            level = distance[u]

            if level > current_level:
                current_level = level

            self.record_step(
                f"出队顶点 {self.graph.get_vertex(u).label}（第{level}层），处理其邻居",
                highlighted_vertices=[u],
                vertex_colors={u: "#FFA500"},
                data_snapshot={"queue": list(queue), "dist": dict(distance)},
            )

            for v in self.graph.get_neighbors(u):
                if v not in visited:
                    visited.add(v)
                    distance[v] = distance[u] + 1
                    parent[v] = u
                    queue.append(v)
                    tree_edges.append((u, v))

                    self.record_step(
                        f"发现顶点 {self.graph.get_vertex(v).label}，dist={distance[v]}，入队",
                        highlighted_vertices=[v],
                        highlighted_edges=[(u, v)],
                        vertex_colors={v: "#00C853"},
                        vertex_labels_extra={v: f"dist={distance[v]}"},
                        edge_colors={f"{u},{v}": "#2E7D32"},
                        data_snapshot={"queue": list(queue), "dist": dict(distance)},
                    )

            self.record_step(
                f"顶点 {self.graph.get_vertex(u).label} 处理完毕",
                highlighted_vertices=[u],
                vertex_colors={u: "#B0C4DE"},
            )

        self.record_step(
            f"BFS 总览：按层访问 {' → '.join(self.graph.get_vertex(v).label for v in level_order)}",
            highlighted_vertices=level_order,
            highlighted_edges=tree_edges,
            vertex_labels_extra={v: f"dist={distance[v]}" for v in distance},
            vertex_colors={v: "#90CAF9" for v in level_order},
            edge_colors={f"{u},{v}": "#2E7D32" for u, v in tree_edges},
            data_snapshot={"level_order": list(level_order), "dist": dict(distance)},
            duration_ms=1400,
        )

        self.recorder.finish_recording()
        return self.make_result(True,
            f"BFS完成，访问了{len(level_order)}个顶点，最大距离={max(distance.values())}",
            {
                "level_order": level_order,
                "distance": distance,
                "parent": parent,
                "tree_edges": tree_edges,
            })


class EdgeClassifier(AlgorithmBase):
    """DFS边分类：树边/回边/前向边/横叉边"""

    @staticmethod
    def name(): return "DFS 边分类"
    @staticmethod
    def name_en(): return "edge_classify"
    @staticmethod
    def description(): return "通过DFS将边分为树边、回边、前向边和横叉边"
    @staticmethod
    def complexity(): return "O(V + E)"
    @staticmethod
    def category(): return "遍历"
    @staticmethod
    def chapter(): return 4
    @staticmethod
    def requires_directed(): return True

    def run(self, start_vertex: str = None, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        vertices = self.graph.get_vertex_ids()
        if not vertices:
            return self.make_result(False, "图中没有顶点")
        if not start_vertex:
            start_vertex = vertices[0]

        WHITE, GRAY, BLACK = 0, 1, 2
        color = {v: WHITE for v in vertices}
        discovery = {}
        finish = {}
        self._time = 0
        classifications = {"tree": [], "back": [], "forward": [], "cross": []}

        def dfs(u: str):
            self._time += 1
            discovery[u] = self._time
            color[u] = GRAY

            self.record_step(
                f"发现顶点 {self.graph.get_vertex(u).label}（白色→灰色），d={self._time}",
                highlighted_vertices=[u],
                vertex_colors={u: "#FFA500"},
            )

            for v in self.graph.get_out_neighbors(u):
                if color[v] == WHITE:
                    classifications["tree"].append((u, v))
                    self.record_step(
                        f"树边: {self.graph.get_vertex(u).label} → {self.graph.get_vertex(v).label}",
                        highlighted_edges=[(u, v)],
                        edge_colors={f"{u},{v}": "#2E7D32"},
                    )
                    dfs(v)
                elif color[v] == GRAY:
                    classifications["back"].append((u, v))
                    self.record_step(
                        f"回边: {self.graph.get_vertex(u).label} → {self.graph.get_vertex(v).label}",
                        highlighted_edges=[(u, v)],
                        edge_colors={f"{u},{v}": "#C62828"},
                    )
                elif discovery[u] < discovery[v]:
                    classifications["forward"].append((u, v))
                    self.record_step(
                        f"前向边: {self.graph.get_vertex(u).label} → {self.graph.get_vertex(v).label}",
                        highlighted_edges=[(u, v)],
                        edge_colors={f"{u},{v}": "#1565C0"},
                    )
                else:
                    classifications["cross"].append((u, v))
                    self.record_step(
                        f"横叉边: {self.graph.get_vertex(u).label} → {self.graph.get_vertex(v).label}",
                        highlighted_edges=[(u, v)],
                        edge_colors={f"{u},{v}": "#E65100"},
                    )

            self._time += 1
            finish[u] = self._time
            color[u] = BLACK
            self.record_step(
                f"完成顶点 {self.graph.get_vertex(u).label}（灰色→黑色），f={self._time}",
                highlighted_vertices=[u],
                vertex_colors={u: "#B0C4DE"},
            )

        dfs(start_vertex)
        for v in vertices:
            if color[v] == WHITE:
                dfs(v)

        self.recorder.finish_recording()
        return self.make_result(True,
            f"边分类完成：树边{len(classifications['tree'])}条，"
            f"回边{len(classifications['back'])}条，"
            f"前向边{len(classifications['forward'])}条，"
            f"横叉边{len(classifications['cross'])}条",
            classifications)
