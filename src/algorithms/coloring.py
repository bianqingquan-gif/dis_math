"""图着色算法"""
from typing import List, Dict, Optional

from src.core.graph_model import GraphModel
from src.core.step_recorder import StepRecorder, AlgorithmResult
from src.algorithms.base import AlgorithmBase
from src.utils.constants import COLORING_PALETTE


class GreedyColoring(AlgorithmBase):
    """贪心图着色（Welsh-Powell 算法）"""

    @staticmethod
    def name(): return "贪心图着色"
    @staticmethod
    def name_en(): return "greedy_coloring"
    @staticmethod
    def description(): return "按度数降序为顶点着色，每次选最小可用颜色"
    @staticmethod
    def complexity(): return "O(V²) 或 O(V+E)"
    @staticmethod
    def category(): return "图着色"
    @staticmethod
    def chapter(): return 9

    @staticmethod
    def _compute_colors(graph: GraphModel) -> dict:
        """纯计算版本（被 GraphProperty 调用）"""
        vertices = graph.get_vertex_ids()
        sorted_vertices = sorted(vertices, key=lambda v: graph.get_degree(v), reverse=True)
        vertex_color = {}
        for u in sorted_vertices:
            used = {vertex_color.get(v) for v in graph.get_neighbors(u) if v in vertex_color}
            c = 0
            while c in used:
                c += 1
            vertex_color[u] = c
        colors_used = max(vertex_color.values(), default=-1) + 1
        return {"vertex_color": vertex_color, "colors_used": colors_used}

    def run(self, ordering: str = "degree_desc", **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        vertices = self.graph.get_vertex_ids()
        n = len(vertices)
        if n == 0:
            return self.make_result(False, "图中没有顶点")

        # 排序
        if ordering == "degree_desc":
            sorted_vertices = sorted(vertices,
                key=lambda v: self.graph.get_degree(v), reverse=True)
            self.record_step("顶点按度数降序排列")
        else:
            sorted_vertices = vertices

        vertex_color: Dict[str, int] = {}
        colors_used = 0

        for u in sorted_vertices:
            # 收集邻居已用的颜色
            used_colors = set()
            for v in self.graph.get_neighbors(u):
                if v in vertex_color:
                    used_colors.add(vertex_color[v])

            # 分配最小可用颜色
            c = 0
            while c in used_colors:
                c += 1
            vertex_color[u] = c
            if c + 1 > colors_used:
                colors_used = c + 1

            palette_color = COLORING_PALETTE[c % len(COLORING_PALETTE)]
            color_name = palette_color.name()

            self.record_step(
                f"给 {self.graph.get_vertex(u).label}（度={self.graph.get_degree(u)}）"
                f" 分配颜色 {c+1}，已用颜色数={colors_used}",
                highlighted_vertices=[u],
                vertex_colors={u: color_name},
                data_snapshot={"used_colors": sorted(used_colors),
                              "colors_used": colors_used},
            )

        self.record_step(
            f"着色完成！使用 {colors_used} 种颜色",
            highlighted_vertices=list(vertex_color.keys()),
            vertex_colors={
                u: COLORING_PALETTE[c % len(COLORING_PALETTE)].name()
                for u, c in vertex_color.items()
            },
            vertex_labels_extra={u: f"色{c+1}" for u, c in vertex_color.items()},
            data_snapshot={"vertex_color": dict(vertex_color), "colors_used": colors_used},
            duration_ms=1400,
        )
        self.recorder.finish_recording()

        # 应用最终着色
        for u, c in vertex_color.items():
            palette_color = COLORING_PALETTE[c % len(COLORING_PALETTE)]
            self.graph.set_vertex_color(u, palette_color)

        return self.make_result(True,
            f"贪心着色完成，使用{colors_used}种颜色",
            {"vertex_color": vertex_color, "colors_used": colors_used})


class BacktrackColoring(AlgorithmBase):
    """回溯精确着色"""

    @staticmethod
    def name(): return "回溯图着色"
    @staticmethod
    def name_en(): return "backtrack_coloring"
    @staticmethod
    def description(): return "回溯法求精确色数，适用于小图"
    @staticmethod
    def complexity(): return "O(k^n)"
    @staticmethod
    def category(): return "图着色"
    @staticmethod
    def chapter(): return 9

    def run(self, target_colors: int = None, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        vertices = self.graph.get_vertex_ids()
        n = len(vertices)
        if n == 0:
            return self.make_result(False, "图中没有顶点")
        if n > 30:
            return self.make_result(False, f"顶点数{n}>30，回溯着色过于耗时")

        if target_colors is None:
            # 尝试找到最小色数
            for k in range(2, n + 1):
                result = self._try_color(k, vertices)
                if result["success"]:
                    self.recorder.finish_recording()
                    return self.make_result(True,
                        f"图是{k}-可着色的，色数χ(G)={k}", result)
            self.recorder.finish_recording()
            return self.make_result(True, f"色数χ(G)={n}", {"chromatic_number": n})

        result = self._try_color(target_colors, vertices)
        self.recorder.finish_recording()
        if result["success"]:
            return self.make_result(True,
                f"图可以用{target_colors}种颜色着色", result)
        return self.make_result(False,
            f"图不能用{target_colors}种颜色着色")

    def _try_color(self, k: int, vertices: List[str]) -> dict:
        """尝试用 k 种颜色着色"""
        color = {}
        idx_to_vid = vertices
        step_count = [0]

        def backtrack(i: int) -> bool:
            if i == len(idx_to_vid):
                return True

            vid = idx_to_vid[i]

            for c in range(k):
                # 检查邻居冲突
                valid = True
                for neighbor in self.graph.get_neighbors(vid):
                    if neighbor in color and color[neighbor] == c:
                        valid = False
                        break

                if not valid:
                    continue

                color[vid] = c
                step_count[0] += 1

                palette_color = COLORING_PALETTE[c % len(COLORING_PALETTE)]
                self.record_step(
                    f"尝试: {self.graph.get_vertex(vid).label} ← 颜色{c+1}",
                    highlighted_vertices=[vid],
                    vertex_colors={vid: palette_color.name()},
                    data_snapshot={"k": k, "step": step_count[0]},
                )

                if backtrack(i + 1):
                    return True

                del color[vid]
                self.record_step(f"回溯: {self.graph.get_vertex(vid).label} 颜色{c+1}无效")

            return False

        success = backtrack(0)
        return {"success": success, "vertex_color": dict(color), 
                "chromatic_number": k if success else None}
