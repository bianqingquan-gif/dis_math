"""连通性算法：Tarjan割点/桥/SCC / Kosaraju SCC"""
from typing import List, Dict, Set, Tuple, Optional

from src.core.graph_model import GraphModel
from src.core.step_recorder import StepRecorder, AlgorithmResult
from src.algorithms.base import AlgorithmBase


class TarjanCutVertex(AlgorithmBase):
    """Tarjan 割点检测"""

    @staticmethod
    def name(): return "Tarjan 割点检测"
    @staticmethod
    def name_en(): return "tarjan_cut_vertex"
    @staticmethod
    def description(): return "通过DFS和low值检测图中的割点"
    @staticmethod
    def complexity(): return "O(V + E)"
    @staticmethod
    def category(): return "连通性"
    @staticmethod
    def chapter(): return 2

    def run(self, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        vertices = self.graph.get_vertex_ids()
        n = len(vertices)
        if n == 0:
            return self.make_result(False, "图中没有顶点")

        dfn: Dict[str, int] = {}
        low: Dict[str, int] = {}
        parent: Dict[str, Optional[str]] = {}
        cut_vertices: Set[str] = set()
        self._timer = 0

        def dfs(u: str):
            self._timer += 1
            dfn[u] = low[u] = self._timer
            children = 0

            self.record_step(
                f"发现顶点 {self.graph.get_vertex(u).label}，dfn={self._timer}",
                highlighted_vertices=[u],
                vertex_colors={u: "#FFA500"},
                vertex_labels_extra={u: f"dfn={self._timer}"},
            )

            for v in self.graph.get_neighbors(u):
                if v not in dfn:
                    children += 1
                    parent[v] = u
                    dfs(v)
                    low[u] = min(low[u], low[v])

                    self.record_step(
                        f"回溯: {self.graph.get_vertex(u).label}←"
                        f"{self.graph.get_vertex(v).label}, "
                        f"low[{self.graph.get_vertex(u).label}]="
                        f"min({low[u]},{low[v]})={low[u]}",
                        highlighted_vertices=[u],
                        vertex_labels_extra={u: f"dfn={dfn[u]},low={low[u]}"},
                    )

                    # 割点判定
                    if parent.get(u) is not None and low[v] >= dfn[u]:
                        cut_vertices.add(u)
                        self.record_step(
                            f"⚠️ 割点: {self.graph.get_vertex(u).label} "
                            f"(low[{self.graph.get_vertex(v).label}]="
                            f"{low[v]} ≥ dfn[{self.graph.get_vertex(u).label}]={dfn[u]})",
                            highlighted_vertices=[u],
                            vertex_colors={u: "#FF0000"},
                        )

                elif v != parent.get(u):
                    low[u] = min(low[u], dfn[v])
                    self.record_step(
                        f"回边: {self.graph.get_vertex(u).label}→"
                        f"{self.graph.get_vertex(v).label}, "
                        f"low[{self.graph.get_vertex(u).label}]="
                        f"min({low[u]},{dfn[v]})={low[u]}",
                        highlighted_edges=[(u, v)],
                        edge_colors={f"{u},{v}": "#C62828"},
                    )

            # 根节点特殊判定
            if parent.get(u) is None and children >= 2:
                cut_vertices.add(u)
                self.record_step(
                    f"⚠️ 割点(根): {self.graph.get_vertex(u).label} "
                    f"(DFS根有{children}个子节点)",
                    highlighted_vertices=[u],
                    vertex_colors={u: "#FF0000"},
                )

        for v in vertices:
            if v not in dfn:
                parent[v] = None
                dfs(v)

        self.record_step(
            f"检测完成，共{len(cut_vertices)}个割点: "
            f"{', '.join(self.graph.get_vertex(v).label for v in cut_vertices)}",
            highlighted_vertices=list(cut_vertices),
            vertex_colors={v: "#FF0000" for v in cut_vertices},
            vertex_labels_extra={v: f"dfn={dfn.get(v, 0)}\nlow={low.get(v, 0)}" for v in vertices},
            data_snapshot={"cut_vertices": list(cut_vertices), "dfn": dict(dfn), "low": dict(low)},
            duration_ms=1400,
        )
        self.recorder.finish_recording()
        return self.make_result(True,
            f"找到{len(cut_vertices)}个割点",
            {"cut_vertices": list(cut_vertices)})


class TarjanSCC(AlgorithmBase):
    """Tarjan 强连通分量"""

    @staticmethod
    def name(): return "Tarjan SCC"
    @staticmethod
    def name_en(): return "tarjan_scc"
    @staticmethod
    def description(): return "单次DFS求解有向图的强连通分量"
    @staticmethod
    def complexity(): return "O(V + E)"
    @staticmethod
    def category(): return "连通性"
    @staticmethod
    def chapter(): return 2
    @staticmethod
    def requires_directed(): return True

    def run(self, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        vertices = self.graph.get_vertex_ids()
        if not vertices:
            return self.make_result(False, "图中没有顶点")

        dfn: Dict[str, int] = {}
        low: Dict[str, int] = {}
        in_stack: Dict[str, bool] = {v: False for v in vertices}
        stack: List[str] = []
        sccs: List[List[str]] = []
        self._timer = 0

        def dfs(u: str):
            self._timer += 1
            dfn[u] = low[u] = self._timer
            stack.append(u)
            in_stack[u] = True

            self.record_step(
                f"Push {self.graph.get_vertex(u).label}，dfn={self._timer}",
                highlighted_vertices=[u],
                vertex_colors={u: "#FFA500"},
                data_snapshot={"stack_size": len(stack)},
            )

            for v in self.graph.get_out_neighbors(u):
                if v not in dfn:
                    dfs(v)
                    low[u] = min(low[u], low[v])
                elif in_stack[v]:
                    low[u] = min(low[u], dfn[v])

            # SCC根判定
            if dfn[u] == low[u]:
                scc = []
                while True:
                    w = stack.pop()
                    in_stack[w] = False
                    scc.append(w)
                    if w == u:
                        break

                sccs.append(scc)
                from src.utils.constants import COLORING_PALETTE
                color = COLORING_PALETTE[(len(sccs)-1) % len(COLORING_PALETTE)].name()

                self.record_step(
                    f"🎯 发现SCC: {{{', '.join(self.graph.get_vertex(v).label for v in scc)}}}",
                    highlighted_vertices=scc,
                    vertex_colors={v: color for v in scc},
                )

        for v in vertices:
            if v not in dfn:
                dfs(v)

        labels = {v: f"SCC{i+1}" for i, comp in enumerate(sccs) for v in comp}
        self.record_step(
            f"共 {len(sccs)} 个强连通分量",
            highlighted_vertices=[v for comp in sccs for v in comp],
            vertex_labels_extra=labels,
            data_snapshot={"sccs": [list(comp) for comp in sccs]},
            duration_ms=1400,
        )
        self.recorder.finish_recording()
        return self.make_result(True,
            f"找到{len(sccs)}个SCC",
            {"sccs": sccs})


class KosarajuSCC(AlgorithmBase):
    """Kosaraju 强连通分量"""

    @staticmethod
    def name(): return "Kosaraju SCC"
    @staticmethod
    def name_en(): return "kosaraju_scc"
    @staticmethod
    def description(): return "两次DFS求解强连通分量"
    @staticmethod
    def complexity(): return "O(V + E)"
    @staticmethod
    def category(): return "连通性"
    @staticmethod
    def chapter(): return 2
    @staticmethod
    def requires_directed(): return True

    def run(self, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        vertices = self.graph.get_vertex_ids()
        if not vertices:
            return self.make_result(False, "图中没有顶点")

        # 第一次DFS：计算完成时间
        visited = set()
        finish_order = []

        def dfs1(u: str):
            visited.add(u)
            self.record_step(
                f"DFS1: 访问 {self.graph.get_vertex(u).label}",
                highlighted_vertices=[u],
                vertex_colors={u: "#FFA500"},
            )
            for v in self.graph.get_out_neighbors(u):
                if v not in visited:
                    dfs1(v)
            finish_order.append(u)
            self.record_step(
                f"DFS1: 完成 {self.graph.get_vertex(u).label}",
                vertex_colors={u: "#B0C4DE"},
            )

        self.record_step("=== 第一次DFS：计算完成时间 ===")
        for v in vertices:
            if v not in visited:
                dfs1(v)

        self.record_step(
            f"完成时间顺序: {', '.join(self.graph.get_vertex(v).label for v in finish_order)}"
        )

        # 第二次DFS：在逆图上按完成时间降序
        visited.clear()
        sccs = []

        def dfs2(u: str, scc: List[str]):
            visited.add(u)
            scc.append(u)
            for v in self.graph.get_in_neighbors(u):
                if v not in visited:
                    dfs2(v, scc)

        self.record_step("=== 第二次DFS：在逆图上求SCC ===")
        for u in reversed(finish_order):
            if u not in visited:
                scc = []
                dfs2(u, scc)
                sccs.append(scc)
                from src.utils.constants import COLORING_PALETTE
                color = COLORING_PALETTE[(len(sccs)-1) % len(COLORING_PALETTE)].name()
                self.record_step(
                    f"🎯 SCC: {{{', '.join(self.graph.get_vertex(v).label for v in scc)}}}",
                    highlighted_vertices=scc,
                    vertex_colors={v: color for v in scc},
                )

        labels = {v: f"SCC{i+1}" for i, comp in enumerate(sccs) for v in comp}
        self.record_step(
            f"共 {len(sccs)} 个强连通分量",
            highlighted_vertices=[v for comp in sccs for v in comp],
            vertex_labels_extra=labels,
            data_snapshot={"sccs": [list(comp) for comp in sccs]},
            duration_ms=1400,
        )
        self.recorder.finish_recording()
        return self.make_result(True,
            f"找到{len(sccs)}个SCC",
            {"sccs": sccs})
