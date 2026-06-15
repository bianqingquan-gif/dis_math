"""匹配理论算法：匈牙利算法 / Gale-Shapley"""
from collections import deque
from typing import List, Dict, Optional, Tuple

from src.core.graph_model import GraphModel
from src.core.step_recorder import StepRecorder, AlgorithmResult
from src.algorithms.base import AlgorithmBase


class HungarianAlgorithm(AlgorithmBase):
    """匈牙利算法 - 二分图最大匹配"""

    @staticmethod
    def name(): return "匈牙利算法"
    @staticmethod
    def name_en(): return "hungarian"
    @staticmethod
    def description(): return "求二分图的最大匹配，通过寻找增广路径"
    @staticmethod
    def complexity(): return "O(VE)"
    @staticmethod
    def category(): return "匹配理论"
    @staticmethod
    def chapter(): return 10

    def run(self, left_partition: List[str] = None, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        vertices = self.graph.get_vertex_ids()
        if not vertices:
            return self.make_result(False, "图中没有顶点")

        # 自动检测二分图划分
        from src.core.graph_property import GraphProperty
        is_bip, (left_set, right_set) = GraphProperty.is_bipartite(self.graph)
        if not is_bip:
            return self.make_result(False, "图不是二分图，无法使用匈牙利算法")

        if left_partition:
            left_set = [v for v in left_partition if v in left_set] or left_set

        self.record_step(
            f"二分图: 左部={len(left_set)}个顶点, 右部={len(right_set)}个顶点"
        )

        # 匹配映射: 右部顶点 → 左部顶点
        match: Dict[str, str] = {}
        match_count = 0

        for u in left_set:
            self.record_step(
                f"\n为左部顶点 {self.graph.get_vertex(u).label} 寻找匹配",
                highlighted_vertices=[u],
                vertex_colors={u: "#FFA500"},
            )

            # BFS/DFS 寻找增广路径
            visited = set()
            aug_path = self._find_augmenting_path(u, match, visited, left_set, right_set)

            if aug_path:
                # 沿增广路径翻转匹配
                self.record_step(
                    f"找到增广路径: {' → '.join(self.graph.get_vertex(v).label for v in aug_path)}",
                )
                for i in range(0, len(aug_path) - 1, 2):
                    a, b = aug_path[i], aug_path[i + 1]
                    match[b] = a
                    match_count = len(match)
                    self.record_step(
                        f"匹配: {self.graph.get_vertex(a).label} ↔ "
                        f"{self.graph.get_vertex(b).label}",
                        highlighted_edges=[(a, b)],
                        edge_colors={f"{a},{b}": "#32CD32"},
                    )
            else:
                self.record_step(
                    f"顶点 {self.graph.get_vertex(u).label} 无法找到匹配",
                    vertex_colors={u: "#B0C4DE"},
                )

        # 高亮所有匹配边
        for b, a in match.items():
            self.graph.set_edge_color(a, b, 
                __import__('PyQt6.QtGui', fromlist=['QColor']).QColor("#32CD32"))

        matched_edges = [(a, b) for b, a in match.items()]
        self.record_step(
            f"\n最大匹配完成！匹配数 = {match_count} = {len(match)}",
            highlighted_edges=matched_edges,
            edge_colors={f"{a},{b}": "#00C853" for a, b in matched_edges},
            edge_labels_extra={f"{a},{b}": "匹配" for a, b in matched_edges},
            data_snapshot={"match": dict(match), "match_count": match_count},
            duration_ms=1400,
        )
        self.recorder.finish_recording()
        return self.make_result(True,
            f"最大匹配数 = {match_count}",
            {"match": match, "match_count": match_count})

    def _find_augmenting_path(self, u: str, match: Dict[str, str],
                               visited: set, left_set: List[str],
                               right_set: List[str]) -> Optional[List[str]]:
        """DFS寻找从u出发的增广路径"""
        for v in self.graph.get_neighbors(u):
            if v in visited:
                continue
            visited.add(v)

            if v not in match:
                return [u, v]

            # v已被匹配，尝试让匹配v的左部顶点找其他匹配
            w = match[v]
            result = self._find_augmenting_path(w, match, visited, left_set, right_set)
            if result:
                return [u, v] + result

        return None


class GaleShapleyAlgorithm(AlgorithmBase):
    """Gale-Shapley 稳定婚姻算法"""

    @staticmethod
    def name(): return "Gale-Shapley 稳定婚姻"
    @staticmethod
    def name_en(): return "gale_shapley"
    @staticmethod
    def description(): return "求稳定匹配的经典算法，用于NRMP住院医师匹配等"
    @staticmethod
    def complexity(): return "O(n²)"
    @staticmethod
    def category(): return "匹配理论"
    @staticmethod
    def chapter(): return 10

    def run(self, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        vertices = self.graph.get_vertex_ids()
        if not vertices:
            return self.make_result(False, "图中没有顶点")

        from src.core.graph_property import GraphProperty
        is_bip, (left_set, right_set) = GraphProperty.is_bipartite(self.graph)
        if not is_bip:
            return self.make_result(False, "图不是二分图，无法使用稳定婚姻算法")
        if len(left_set) != len(right_set):
            return self.make_result(False, "左右部顶点数必须相等")

        n = len(left_set)
        self.record_step(f"Gale-Shapley算法：{n}对匹配")

        # 简化版：用邻居顺序作为偏好列表
        free_men = list(left_set)
        women_match: Dict[str, Optional[str]] = {w: None for w in right_set}
        men_next_proposal: Dict[str, int] = {m: 0 for m in left_set}

        # 构建偏好：用邻居列表模拟
        men_pref = {}
        for m in left_set:
            men_pref[m] = self.graph.get_out_neighbors(m) or self.graph.get_neighbors(m)
        women_pref = {}
        for w in right_set:
            women_pref[w] = self.graph.get_in_neighbors(w) or self.graph.get_neighbors(w)

        step = 0
        while free_men:
            m = free_men[0]
            proposals = men_pref.get(m, [])
            idx = men_next_proposal.get(m, 0)

            if idx >= len(proposals):
                self.record_step(f"{self.graph.get_vertex(m).label} 已向所有人求过婚，放弃")
                free_men.pop(0)
                continue

            w = proposals[idx]
            men_next_proposal[m] = idx + 1
            step += 1

            self.record_step(
                f"步骤{step}: {self.graph.get_vertex(m).label} → "
                f"向 {self.graph.get_vertex(w).label} 求婚",
                highlighted_vertices=[m, w],
                highlighted_edges=[(m, w)],
            )

            if women_match[w] is None:
                women_match[w] = m
                free_men.pop(0)
                self.record_step(
                    f"{self.graph.get_vertex(w).label} 目前单身，接受求婚 💍",
                    highlighted_edges=[(m, w)],
                    edge_colors={f"{m},{w}": "#32CD32"},
                )
            else:
                m_prime = women_match[w]
                w_pref = women_pref.get(w, [])
                # 比较w更喜欢m还是m'
                if w_pref.index(m) < w_pref.index(m_prime) if m in w_pref and m_prime in w_pref else True:
                    women_match[w] = m
                    free_men.pop(0)
                    free_men.append(m_prime)
                    self.record_step(
                        f"{self.graph.get_vertex(w).label} 更喜欢 {self.graph.get_vertex(m).label}，"
                        f"抛弃 {self.graph.get_vertex(m_prime).label}",
                        highlighted_edges=[(m, w)],
                        edge_colors={f"{m},{w}": "#32CD32", f"{m_prime},{w}": "#C62828"},
                    )
                else:
                    self.record_step(
                        f"{self.graph.get_vertex(w).label} 拒绝 {self.graph.get_vertex(m).label}",
                        edge_colors={f"{m},{w}": "#C62828"},
                    )

        stable_edges = [(m, w) for w, m in women_match.items() if m]
        self.record_step(
            "所有匹配稳定！",
            highlighted_edges=stable_edges,
            edge_colors={f"{m},{w}": "#00C853" for m, w in stable_edges},
            edge_labels_extra={f"{m},{w}": "稳定" for m, w in stable_edges},
            data_snapshot={"match": dict(women_match)},
            duration_ms=1400,
        )
        self.recorder.finish_recording()
        return self.make_result(True,
            f"找到{n}对稳定匹配",
            {"match": women_match})
