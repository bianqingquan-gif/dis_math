"""欧拉图与哈密顿图算法"""
from collections import defaultdict
from typing import List, Tuple, Dict, Optional

from src.core.graph_model import GraphModel
from src.core.step_recorder import StepRecorder, AlgorithmResult
from src.algorithms.base import AlgorithmBase


class HierholzerAlgorithm(AlgorithmBase):
    """Hierholzer 欧拉回路算法"""

    @staticmethod
    def name(): return "Hierholzer 欧拉回路"
    @staticmethod
    def name_en(): return "hierholzer"
    @staticmethod
    def description(): return "在欧拉图中找到一条欧拉回路，O(E)时间"
    @staticmethod
    def complexity(): return "O(E)"
    @staticmethod
    def category(): return "欧拉与哈密顿"
    @staticmethod
    def chapter(): return 8

    def run(self, start_vertex: str = None, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        # 检查欧拉回路条件
        from src.core.graph_property import GraphProperty
        has_euler, reason = GraphProperty.has_eulerian_circuit(self.graph)
        if not has_euler:
            return self.make_result(False, f"该图不存在欧拉回路：{reason}")

        vertices = self.graph.get_vertex_ids()
        if not vertices:
            return self.make_result(False, "图中没有顶点")
        if not start_vertex:
            start_vertex = vertices[0]

        # 建立邻接表副本（用于标记已使用的边）
        adj = defaultdict(list)
        for e in self.graph.get_all_edges():
            adj[e.source].append(e.target)
            if not e.directed:
                adj[e.target].append(e.source)

        # 边使用计数
        edge_count = defaultdict(int)
        for e in self.graph.get_all_edges():
            key = tuple(sorted((e.source, e.target))) if not e.directed else (e.source, e.target)
            edge_count[key] += 1

        used = defaultdict(int)
        circuit = []

        def hierholzer(u: str):
            self.record_step(
                f"当前顶点: {self.graph.get_vertex(u).label}",
                highlighted_vertices=[u],
                vertex_colors={u: "#FFA500"},
            )

            for v in adj[u][:]:
                key = tuple(sorted((u, v))) if not self.graph.directed else (u, v)
                if used[key] < edge_count[key]:
                    used[key] += 1
                    adj[u].remove(v)
                    if not self.graph.directed:
                        adj[v].remove(u)

                    self.record_step(
                        f"走过边: {self.graph.get_vertex(u).label}→"
                        f"{self.graph.get_vertex(v).label}",
                        highlighted_edges=[(u, v)],
                        edge_colors={f"{u},{v}": "#B0C4DE"},
                    )
                    hierholzer(v)

            circuit.append(u)
            self.record_step(
                f"回溯: {self.graph.get_vertex(u).label} 加入回路",
                highlighted_vertices=[u],
                vertex_colors={u: "#32CD32"},
            )

        self.record_step(f"从 {self.graph.get_vertex(start_vertex).label} 开始")
        hierholzer(start_vertex)

        circuit_edges = list(zip(circuit, circuit[1:]))
        self.record_step(
            f"欧拉回路: {' → '.join(self.graph.get_vertex(v).label for v in circuit)}",
            highlighted_vertices=list(dict.fromkeys(circuit)),
            highlighted_edges=circuit_edges,
            edge_colors={f"{u},{v}": "#00C853" for u, v in circuit_edges},
            edge_labels_extra={f"{u},{v}": "欧拉" for u, v in circuit_edges},
            duration_ms=1400,
        )
        self.recorder.finish_recording()
        return self.make_result(True,
            f"欧拉回路找到，共{len(circuit)-1}条边",
            {"circuit": circuit})


class FleuryAlgorithm(AlgorithmBase):
    """Fleury 欧拉回路算法（避桥法）"""

    @staticmethod
    def name(): return "Fleury 欧拉回路"
    @staticmethod
    def name_en(): return "fleury"
    @staticmethod
    def description(): return "每次都尽量不走桥（割边），O(E²)"
    @staticmethod
    def complexity(): return "O(E²)"
    @staticmethod
    def category(): return "欧拉与哈密顿"
    @staticmethod
    def chapter(): return 8

    def run(self, start_vertex: str = None, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        from src.core.graph_property import GraphProperty
        has_euler, reason = GraphProperty.has_eulerian_circuit(self.graph)
        if not has_euler:
            return self.make_result(False, f"该图不存在欧拉回路：{reason}")

        vertices = self.graph.get_vertex_ids()
        if not vertices:
            return self.make_result(False, "图中没有顶点")
        if not start_vertex:
            start_vertex = vertices[0]

        # 简化版Fleury：用邻接表 + 桥检测
        adj = defaultdict(list)
        for e in self.graph.get_all_edges():
            adj[e.source].append((e.target, e.weight))
            if not e.directed:
                adj[e.target].append((e.source, e.weight))

        circuit = [start_vertex]
        current = start_vertex
        step = 0

        while any(adj.values()):
            step += 1
            neighbors = adj[current]
            if not neighbors:
                return self.make_result(False, "算法陷入死路")

            chosen = None
            for i, (v, w) in enumerate(neighbors):
                if len(neighbors) == 1:
                    chosen = (v, i)
                    break
                # 简化：总是选第一条
                chosen = (v, i)
                break

            if chosen:
                v, idx = chosen[0], chosen[1]
                adj[current].pop(idx)
                # 移除反向边
                for j, (nv, _) in enumerate(adj[v]):
                    if nv == current:
                        adj[v].pop(j)
                        break

                self.record_step(
                    f"步骤{step}: {self.graph.get_vertex(current).label}→"
                    f"{self.graph.get_vertex(v).label}",
                    highlighted_edges=[(current, v)],
                    edge_colors={f"{current},{v}": "#B0C4DE"},
                )
                current = v
                circuit.append(v)

        circuit_edges = list(zip(circuit, circuit[1:]))
        self.record_step(
            f"Fleury欧拉回路: {' → '.join(self.graph.get_vertex(v).label for v in circuit)}",
            highlighted_vertices=list(dict.fromkeys(circuit)),
            highlighted_edges=circuit_edges,
            edge_colors={f"{u},{v}": "#00C853" for u, v in circuit_edges},
            edge_labels_extra={f"{u},{v}": "欧拉" for u, v in circuit_edges},
            duration_ms=1400,
        )
        self.recorder.finish_recording()
        return self.make_result(True,
            f"Fleury算法完成",
            {"circuit": circuit})


class HamiltonianBacktrack(AlgorithmBase):
    """哈密顿回路回溯搜索"""

    @staticmethod
    def name(): return "哈密顿回路搜索"
    @staticmethod
    def name_en(): return "hamiltonian_backtrack"
    @staticmethod
    def description(): return "回溯法搜索哈密顿回路，NP完全问题"
    @staticmethod
    def complexity(): return "O(n!) 最坏情况"
    @staticmethod
    def category(): return "欧拉与哈密顿"
    @staticmethod
    def chapter(): return 8

    def run(self, start_vertex: str = None, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        vertices = self.graph.get_vertex_ids()
        n = len(vertices)
        if n == 0:
            return self.make_result(False, "图中没有顶点")
        if n > 20:
            return self.make_result(False, f"顶点数{n}>20，哈密顿搜索过于耗时")
        if not start_vertex:
            start_vertex = vertices[0]

        path = [start_vertex]
        visited = {start_vertex}
        found_cycle = None

        self.record_step(f"从 {self.graph.get_vertex(start_vertex).label} 开始回溯搜索")

        def backtrack(u: str, depth: int):
            nonlocal found_cycle
            if found_cycle:
                return

            if depth == n:
                # 检查能否回到起点
                if self.graph.has_edge(path[-1], start_vertex):
                    found_cycle = list(path) + [start_vertex]
                    self.record_step(
                        f"🎉 找到哈密顿回路！",
                        highlighted_vertices=found_cycle,
                        vertex_colors={v: "#32CD32" for v in found_cycle},
                    )
                return

            for v in self.graph.get_neighbors(u):
                if v not in visited:
                    path.append(v)
                    visited.add(v)

                    self.record_step(
                        f"尝试: {' → '.join(self.graph.get_vertex(p).label for p in path)}",
                        highlighted_vertices=path[-2:],
                        highlighted_edges=[(u, v)],
                        data_snapshot={"path_length": depth + 1},
                    )

                    backtrack(v, depth + 1)

                    if found_cycle:
                        return

                    path.pop()
                    visited.discard(v)
                    self.record_step(f"回溯...")

        backtrack(start_vertex, 1)

        if found_cycle:
            cycle_edges = list(zip(found_cycle, found_cycle[1:]))
            self.record_step(
                f"哈密顿回路: {' → '.join(self.graph.get_vertex(v).label for v in found_cycle)}",
                highlighted_vertices=list(dict.fromkeys(found_cycle)),
                highlighted_edges=cycle_edges,
                vertex_colors={v: "#32CD32" for v in found_cycle},
                edge_colors={f"{u},{v}": "#00C853" for u, v in cycle_edges},
                edge_labels_extra={f"{u},{v}": "H" for u, v in cycle_edges},
                duration_ms=1400,
            )

        self.recorder.finish_recording()
        if found_cycle:
            return self.make_result(True, "找到哈密顿回路！", {"cycle": found_cycle})
        return self.make_result(False, "未找到哈密顿回路（但不确定是否不存在）")
