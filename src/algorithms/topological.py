"""拓扑排序与关键路径算法"""
from collections import deque
from typing import List, Dict, Optional

from src.core.graph_model import GraphModel
from src.core.step_recorder import StepRecorder, AlgorithmResult
from src.algorithms.base import AlgorithmBase


class KahnTopoSort(AlgorithmBase):
    """Kahn 拓扑排序（BFS + 入度表）"""

    @staticmethod
    def name(): return "Kahn 拓扑排序"
    @staticmethod
    def name_en(): return "kahn_topo"
    @staticmethod
    def description(): return "基于入度表的BFS拓扑排序"
    @staticmethod
    def complexity(): return "O(V + E)"
    @staticmethod
    def category(): return "拓扑排序"
    @staticmethod
    def chapter(): return 7
    @staticmethod
    def requires_directed(): return True

    def run(self, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        vertices = self.graph.get_vertex_ids()
        indegree = {v: self.graph.get_in_degree(v) for v in vertices}

        self.record_step("计算所有顶点的入度",
            data_snapshot={"indegree": dict(indegree)})

        queue = deque([v for v in vertices if indegree[v] == 0])
        result = []

        if queue:
            q_labels = [self.graph.get_vertex(v).label for v in queue]
            self.record_step(f"入度为0的顶点入队: {', '.join(q_labels)}",
                highlighted_vertices=list(queue),
                vertex_colors={v: "#00C853" for v in queue})

        step = 0
        while queue:
            u = queue.popleft()
            result.append(u)
            step += 1

            self.record_step(
                f"步骤{step}: 输出 {self.graph.get_vertex(u).label}",
                highlighted_vertices=[u],
                vertex_colors={u: "#B0C4DE"},
                data_snapshot={"result": [self.graph.get_vertex(r).label for r in result]}
            )

            for v in self.graph.get_out_neighbors(u):
                indegree[v] -= 1
                self.record_step(
                    f"  {self.graph.get_vertex(v).label} 入度: {indegree[v]+1} → {indegree[v]}",
                    highlighted_vertices=[v] if indegree[v] == 0 else [],
                    vertex_colors={v: "#FFD700"},
                    vertex_labels_extra={v: f"in={indegree[v]}"},
                )
                if indegree[v] == 0:
                    queue.append(v)
                    self.record_step(
                        f"  {self.graph.get_vertex(v).label} 入度为0，入队",
                        highlighted_vertices=[v],
                        vertex_colors={v: "#00C853"},
                    )

        if len(result) < len(vertices):
            remaining = [v for v in vertices if v not in result]
            self.record_step(
                f"⚠️ 图中存在环！剩余{len(remaining)}个顶点无法排序",
                highlighted_vertices=remaining,
                vertex_colors={v: "#FF0000" for v in remaining},
            )
            self.recorder.finish_recording()
            return self.make_result(False, "图中存在环，无法进行拓扑排序")

        self.record_step(
            "拓扑排序完成！",
            highlighted_vertices=result,
            vertex_labels_extra={v: f"#{i+1}" for i, v in enumerate(result)},
            vertex_colors={v: "#90CAF9" for v in result},
            data_snapshot={"order": [self.graph.get_vertex(r).label for r in result]},
            duration_ms=1400,
        )
        self.recorder.finish_recording()
        return self.make_result(True,
            f"拓扑排序完成，共{len(result)}个顶点",
            {"order": result})


class DFSTopoSort(AlgorithmBase):
    """DFS 后序反转拓扑排序"""

    @staticmethod
    def name(): return "DFS 拓扑排序"
    @staticmethod
    def name_en(): return "dfs_topo"
    @staticmethod
    def description(): return "通过DFS后序反转得到拓扑排序"
    @staticmethod
    def complexity(): return "O(V + E)"
    @staticmethod
    def category(): return "拓扑排序"
    @staticmethod
    def chapter(): return 7
    @staticmethod
    def requires_directed(): return True

    def run(self, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        vertices = self.graph.get_vertex_ids()
        WHITE, GRAY, BLACK = 0, 1, 2
        color = {v: WHITE for v in vertices}
        order_stack = []

        self.record_step("开始DFS拓扑排序（三色标记法）")

        def dfs(u: str) -> bool:
            color[u] = GRAY
            self.record_step(
                f"发现 {self.graph.get_vertex(u).label}（白色→灰色）",
                highlighted_vertices=[u],
                vertex_colors={u: "#FFA500"},
                data_snapshot={"stack": [self.graph.get_vertex(v).label 
                                        for v in order_stack]},
            )

            for v in self.graph.get_out_neighbors(u):
                if color[v] == GRAY:
                    self.record_step(
                        f"⚠️ 检测到回边 {self.graph.get_vertex(u).label}→"
                        f"{self.graph.get_vertex(v).label}，存在环！",
                        highlighted_edges=[(u, v)],
                        edge_colors={f"{u},{v}": "#FF0000"},
                    )
                    return False
                elif color[v] == WHITE:
                    if not dfs(v):
                        return False

            color[u] = BLACK
            order_stack.append(u)
            self.record_step(
                f"完成 {self.graph.get_vertex(u).label}（灰色→黑色），压入结果栈",
                highlighted_vertices=[u],
                vertex_colors={u: "#B0C4DE"},
                data_snapshot={"stack": [self.graph.get_vertex(v).label 
                                        for v in order_stack]},
            )
            return True

        for v in vertices:
            if color[v] == WHITE:
                if not dfs(v):
                    self.recorder.finish_recording()
                    return self.make_result(False, "图中存在环！")

        result = list(reversed(order_stack))
        self.record_step(
            f"栈反转得到拓扑序列: "
            f"{' → '.join(self.graph.get_vertex(v).label for v in result)}",
            highlighted_vertices=result,
            vertex_labels_extra={v: f"#{i+1}" for i, v in enumerate(result)},
            vertex_colors={v: "#90CAF9" for v in result},
            data_snapshot={"order": [self.graph.get_vertex(r).label for r in result]},
            duration_ms=1400,
        )
        self.recorder.finish_recording()
        return self.make_result(True,
            f"DFS拓扑排序完成",
            {"order": result})


class CriticalPathMethod(AlgorithmBase):
    """关键路径方法 (CPM)"""

    @staticmethod
    def name(): return "关键路径 CPM"
    @staticmethod
    def name_en(): return "critical_path"
    @staticmethod
    def description(): return "求AOE网中的关键路径，分析工程最短工期"
    @staticmethod
    def complexity(): return "O(V + E)"
    @staticmethod
    def category(): return "拓扑排序"
    @staticmethod
    def chapter(): return 7
    @staticmethod
    def requires_directed(): return True
    @staticmethod
    def requires_weighted(): return True

    def run(self, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        vertices = self.graph.get_vertex_ids()
        n = len(vertices)
        if n == 0:
            return self.make_result(False, "图中没有顶点")

        # 计算入度
        indegree = {v: self.graph.get_in_degree(v) for v in vertices}
        outdegree = {v: self.graph.get_out_degree(v) for v in vertices}

        # 找源点和汇点
        sources = [v for v in vertices if indegree[v] == 0]
        sinks = [v for v in vertices if outdegree[v] == 0]

        if not sources or not sinks:
            return self.make_result(False, "图需要有明确的源点和汇点（入度为0和出度为0的顶点）")

        # 拓扑排序
        queue = deque(sources)
        topo_order = []
        indegree_copy = dict(indegree)
        while queue:
            u = queue.popleft()
            topo_order.append(u)
            for v in self.graph.get_out_neighbors(u):
                indegree_copy[v] -= 1
                if indegree_copy[v] == 0:
                    queue.append(v)

        # 计算 ve（最早发生时间）
        ve = {v: 0.0 for v in vertices}
        self.record_step("=== 正向计算最早发生时间 ve ===")
        for u in topo_order:
            for v in self.graph.get_out_neighbors(u):
                edge = self.graph.get_edge(u, v)
                w = edge.weight if edge else 1.0
                new_ve = ve[u] + w
                if new_ve > ve[v]:
                    self.record_step(
                        f"ve[{self.graph.get_vertex(v).label}] = "
                        f"max({ve[v]:.1f}, ve[{self.graph.get_vertex(u).label}]+{w:.1f})"
                        f" = {new_ve:.1f}",
                        highlighted_vertices=[v],
                        vertex_labels_extra={v: f"ve={new_ve:.1f}"},
                    )
                    ve[v] = new_ve

        total_time = max(ve.values())

        # 计算 vl（最晚发生时间）
        vl = {v: total_time for v in vertices}
        self.record_step(f"\n=== 逆向计算最晚发生时间 vl（总工期={total_time:.1f}）===")
        for u in reversed(topo_order):
            for v in self.graph.get_out_neighbors(u):
                edge = self.graph.get_edge(u, v)
                w = edge.weight if edge else 1.0
                new_vl = vl[v] - w
                if new_vl < vl[u]:
                    self.record_step(
                        f"vl[{self.graph.get_vertex(u).label}] = "
                        f"min({vl[u]:.1f}, vl[{self.graph.get_vertex(v).label}]-{w:.1f})"
                        f" = {new_vl:.1f}",
                        highlighted_vertices=[u],
                        vertex_labels_extra={u: f"vl={new_vl:.1f}"},
                    )
                    vl[u] = new_vl

        # 找关键路径
        self.record_step("\n=== 关键活动（ve[u] == vl[v] - w）===")
        critical_edges = []
        for u in vertices:
            for v in self.graph.get_out_neighbors(u):
                edge = self.graph.get_edge(u, v)
                w = edge.weight if edge else 1.0
                if abs(ve[u] - (vl[v] - w)) < 1e-9:
                    critical_edges.append((u, v))
                    self.record_step(
                        f"⭐ 关键活动: {self.graph.get_vertex(u).label}→"
                        f"{self.graph.get_vertex(v).label}，"
                        f"ve={ve[u]:.1f}，vl={vl[v]:.1f}，w={w:.1f}",
                        highlighted_edges=[(u, v)],
                        edge_colors={f"{u},{v}": "#FF0000"},
                    )

        self.record_step(
            f"关键路径分析完成，总工期={total_time:.1f}",
            highlighted_edges=critical_edges,
            edge_colors={f"{u},{v}": "#FF0000" for u, v in critical_edges},
            edge_labels_extra={f"{u},{v}": "关键" for u, v in critical_edges},
            vertex_labels_extra={v: f"ve={ve[v]:.1f}\nvl={vl[v]:.1f}" for v in vertices},
            data_snapshot={"ve": dict(ve), "vl": dict(vl), "critical_edges": list(critical_edges)},
            duration_ms=1400,
        )
        self.recorder.finish_recording()
        return self.make_result(True,
            f"关键路径分析完成，总工期={total_time:.1f}",
            {"ve": ve, "vl": vl, "critical_edges": critical_edges, 
             "total_time": total_time})
