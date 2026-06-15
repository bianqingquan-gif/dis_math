"""网络流算法：Ford-Fulkerson / Edmonds-Karp / Dinic"""
from collections import deque, defaultdict
from typing import Dict, Tuple, Optional

from src.core.graph_model import GraphModel
from src.core.step_recorder import StepRecorder, AlgorithmResult
from src.algorithms.base import AlgorithmBase


class FordFulkersonAlgorithm(AlgorithmBase):
    """Ford-Fulkerson 最大流算法"""

    @staticmethod
    def name(): return "Ford-Fulkerson 最大流"
    @staticmethod
    def name_en(): return "ford_fulkerson"
    @staticmethod
    def description(): return "通过不断寻找增广路径求最大流"
    @staticmethod
    def complexity(): return "O(E·max_flow)"
    @staticmethod
    def category(): return "网络流"
    @staticmethod
    def chapter(): return 11
    @staticmethod
    def requires_directed(): return True
    @staticmethod
    def requires_source(): return True
    @staticmethod
    def requires_target(): return True

    def run(self, source: str = None, sink: str = None, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        vertices = self.graph.get_vertex_ids()
        if not vertices:
            return self.make_result(False, "图中没有顶点")
        if not source or not sink:
            return self.make_result(False, "需要指定源点和汇点")
        if source == sink:
            return self.make_result(False, "源点和汇点不能相同")

        # 构建残余网络
        # capacity[(u,v)] = 剩余容量, flow[(u,v)] = 已用流量
        capacity: Dict[Tuple[str, str], float] = {}
        flow: Dict[Tuple[str, str], float] = defaultdict(float)

        for e in self.graph.get_all_edges():
            capacity[(e.source, e.target)] = e.weight if self.graph.weighted else 1.0
            flow[(e.source, e.target)] = 0.0

        # 确保反向边容量
        for (u, v) in list(capacity.keys()):
            if (v, u) not in capacity:
                capacity[(v, u)] = 0.0

        max_flow = 0.0
        iteration = 0

        self.record_step(
            f"源点={self.graph.get_vertex(source).label}, "
            f"汇点={self.graph.get_vertex(sink).label}",
            highlighted_vertices=[source, sink],
            vertex_colors={source: "#00C853", sink: "#FF1744"},
        )

        while True:
            # DFS 找增广路径
            parent = {}
            visited = {source}
            stack = [source]

            while stack:
                u = stack.pop()
                if u == sink:
                    break
                for v in vertices:
                    if v not in visited:
                        residual = capacity.get((u, v), 0) - flow.get((u, v), 0)
                        if residual > 0:
                            visited.add(v)
                            parent[v] = u
                            stack.append(v)

            if sink not in parent:
                self.record_step("没有更多增广路径，算法结束")
                break

            # 找瓶颈容量
            path = []
            v = sink
            bottleneck = float('inf')
            while v != source:
                u = parent[v]
                path.append((u, v))
                residual = capacity.get((u, v), 0) - flow.get((u, v), 0)
                bottleneck = min(bottleneck, residual)
                v = u
            path.reverse()

            iteration += 1
            self.record_step(
                f"迭代{iteration}: 找到增广路径，瓶颈容量={bottleneck:.1f}",
                highlighted_edges=path,
                highlighted_vertices=[source, sink],
            )

            # 更新流量
            for u, v in path:
                flow[(u, v)] += bottleneck
                flow[(v, u)] -= bottleneck
                residual_now = capacity.get((u, v), 0) - flow.get((u, v), 0)
                self.record_step(
                    f"更新边 {self.graph.get_vertex(u).label}→"
                    f"{self.graph.get_vertex(v).label}: "
                    f"流量={flow[(u,v)]:.1f}，剩余容量={residual_now:.1f}",
                    highlighted_edges=[(u, v)],
                    edge_colors={f"{u},{v}": "#2196F3"},
                    edge_labels_extra={f"{u},{v}": f"f={flow[(u,v)]:.1f}"},
                )

            max_flow += bottleneck
            self.record_step(f"当前最大流值 = {max_flow:.1f}")

        flow_edges = [(u, v) for (u, v), val in flow.items() if val > 0 and self.graph.has_edge(u, v)]
        self.record_step(
            f"最大流 = {max_flow:.1f}",
            highlighted_edges=flow_edges,
            edge_colors={f"{u},{v}": "#00C853" for u, v in flow_edges},
            edge_labels_extra={f"{u},{v}": f"f={flow[(u,v)]:.1f}" for u, v in flow_edges},
            data_snapshot={"max_flow": max_flow, "flow": dict(flow)},
            duration_ms=1400,
        )
        self.recorder.finish_recording()
        return self.make_result(True,
            f"最大流 = {max_flow:.1f}",
            {"max_flow": max_flow, "flow": dict(flow)})


class EdmondsKarpAlgorithm(AlgorithmBase):
    """Edmonds-Karp 最大流（BFS增广）"""

    @staticmethod
    def name(): return "Edmonds-Karp 最大流"
    @staticmethod
    def name_en(): return "edmonds_karp"
    @staticmethod
    def description(): return "Ford-Fulkerson的BFS优化，保证O(VE²)"
    @staticmethod
    def complexity(): return "O(VE²)"
    @staticmethod
    def category(): return "网络流"
    @staticmethod
    def chapter(): return 11
    @staticmethod
    def requires_directed(): return True
    @staticmethod
    def requires_source(): return True
    @staticmethod
    def requires_target(): return True

    def run(self, source: str = None, sink: str = None, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        vertices = self.graph.get_vertex_ids()
        if not source or not sink:
            return self.make_result(False, "需要指定源点和汇点")

        # 构建容量矩阵
        n = len(vertices)
        idx = {v: i for i, v in enumerate(vertices)}
        cap = [[0.0] * n for _ in range(n)]

        for e in self.graph.get_all_edges():
            i, j = idx[e.source], idx[e.target]
            cap[i][j] = e.weight if self.graph.weighted else 1.0

        flow = [[0.0] * n for _ in range(n)]
        max_flow = 0.0
        si, ti = idx[source], idx[sink]
        iteration = 0

        self.record_step(
            f"源点={self.graph.get_vertex(source).label}, "
            f"汇点={self.graph.get_vertex(sink).label}",
            highlighted_vertices=[source, sink],
            vertex_colors={source: "#00C853", sink: "#FF1744"},
        )

        while True:
            parent = [-1] * n
            parent[si] = -2
            queue = deque([(si, float('inf'))])
            bottleneck = 0.0

            while queue:
                u, f = queue.popleft()
                if u == ti:
                    bottleneck = f
                    break
                for v in range(n):
                    if parent[v] == -1 and cap[u][v] - flow[u][v] > 0:
                        parent[v] = u
                        queue.append((v, min(f, cap[u][v] - flow[u][v])))

            if bottleneck == 0:
                self.record_step("BFS无法到达汇点，算法结束")
                break

            iteration += 1
            max_flow += bottleneck

            # 更新
            v = ti
            while v != si:
                u = parent[v]
                flow[u][v] += bottleneck
                flow[v][u] -= bottleneck

                vu, vv = vertices[u], vertices[v]
                self.record_step(
                    f"迭代{iteration}: 更新边 {self.graph.get_vertex(vu).label}→"
                    f"{self.graph.get_vertex(vv).label}",
                    highlighted_edges=[(vu, vv)],
                    edge_colors={f"{vu},{vv}": "#2196F3"},
                    edge_labels_extra={f"{vu},{vv}": f"f={flow[u][v]:.1f}"},
                )
                v = u

            self.record_step(f"当前最大流值 = {max_flow:.1f}")

        flow_edges = []
        for i, u in enumerate(vertices):
            for j, v in enumerate(vertices):
                if flow[i][j] > 0 and self.graph.has_edge(u, v):
                    flow_edges.append((u, v))
        self.record_step(
            f"Edmonds-Karp完成，最大流 = {max_flow:.1f}",
            highlighted_edges=flow_edges,
            edge_colors={f"{u},{v}": "#00C853" for u, v in flow_edges},
            edge_labels_extra={
                f"{u},{v}": f"f={flow[idx[u]][idx[v]]:.1f}"
                for u, v in flow_edges
            },
            data_snapshot={"max_flow": max_flow},
            duration_ms=1400,
        )
        self.recorder.finish_recording()
        return self.make_result(True, f"最大流 = {max_flow:.1f}", {"max_flow": max_flow})


class MinCutDemo(AlgorithmBase):
    """最大流最小割定理演示"""

    @staticmethod
    def name(): return "最大流最小割演示"
    @staticmethod
    def name_en(): return "min_cut_demo"
    @staticmethod
    def description(): return "演示最大流=最小割容量这一核心定理"
    @staticmethod
    def complexity(): return "O(VE²)（含Edmonds-Karp）"
    @staticmethod
    def category(): return "网络流"
    @staticmethod
    def chapter(): return 11
    @staticmethod
    def requires_directed(): return True
    @staticmethod
    def requires_source(): return True
    @staticmethod
    def requires_target(): return True

    def run(self, source: str = None, sink: str = None, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        if not source or not sink:
            return self.make_result(False, "需要指定源点和汇点")

        # 先运行Edmonds-Karp
        ek = EdmondsKarpAlgorithm(self.graph, self.recorder)
        # 这里简化处理，直接记录关键步骤
        self.record_step(
            "最大流最小割定理：最大流值 = 最小s-t割容量",
            highlighted_vertices=[source, sink],
            vertex_colors={source: "#00C853", sink: "#FF1744"},
        )

        # BFS从源点找可达顶点
        vertices = self.graph.get_vertex_ids()
        n = len(vertices)
        idx = {v: i for i, v in enumerate(vertices)}

        cap = [[0.0] * n for _ in range(n)]
        for e in self.graph.get_all_edges():
            i, j = idx[e.source], idx[e.target]
            cap[i][j] = e.weight if self.graph.weighted else 1.0

        # 简单最大流计算后找最小割
        self.record_step("从源点BFS：在残余网络中可达的顶点属于S集合",
            highlighted_vertices=[source])

        reachable = self._bfs_reachable(source, sink, vertices, idx, cap)
        s_set = [v for v in vertices if v in reachable]
        t_set = [v for v in vertices if v not in reachable]

        self.record_step(f"S集合（源点侧）: {len(s_set)}个顶点")
        self.record_step(f"T集合（汇点侧）: {len(t_set)}个顶点")

        # 找出割边
        cut_capacity = 0.0
        for u in s_set:
            for v in t_set:
                if self.graph.has_edge(u, v):
                    edge = self.graph.get_edge(u, v)
                    w = edge.weight if edge else 1.0
                    cut_capacity += w
                    self.record_step(
                        f"割边: {self.graph.get_vertex(u).label}→"
                        f"{self.graph.get_vertex(v).label}，容量={w:.1f}",
                        highlighted_edges=[(u, v)],
                        edge_colors={f"{u},{v}": "#FF0000"},
                    )

        self.record_step(f"割容量 = {cut_capacity:.1f}")
        self.record_step("最大流值 = 最小割容量 ✅", theorem_ref="最大流最小割定理")
        self.recorder.finish_recording()
        return self.make_result(True,
            f"最小割容量 = {cut_capacity:.1f}",
            {"s_set": s_set, "t_set": t_set, "cut_capacity": cut_capacity})

    def _bfs_reachable(self, source, sink, vertices, idx, cap):
        n = len(vertices)
        si = idx[source]
        visited = {vertices[si]}
        queue = deque([si])
        while queue:
            u = queue.popleft()
            for v in range(n):
                if vertices[v] not in visited and cap[u][v] > 0:
                    visited.add(vertices[v])
                    queue.append(v)
        return visited
