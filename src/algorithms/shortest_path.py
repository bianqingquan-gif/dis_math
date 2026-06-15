"""最短路径算法：Dijkstra / Bellman-Ford / Floyd-Warshall / A* / SPFA"""
import heapq
from collections import deque
from typing import Dict, List, Tuple, Optional
import math

from src.core.graph_model import GraphModel
from src.core.step_recorder import StepRecorder, AlgorithmResult
from src.algorithms.base import AlgorithmBase


class DijkstraAlgorithm(AlgorithmBase):
    """Dijkstra 最短路径算法"""

    @staticmethod
    def name(): return "Dijkstra 最短路径"
    @staticmethod
    def name_en(): return "dijkstra"
    @staticmethod
    def description(): return "求非负权图中单源最短路径的贪心算法"
    @staticmethod
    def complexity(): return "O((V+E) log V)"
    @staticmethod
    def category(): return "最短路径"
    @staticmethod
    def chapter(): return 5
    @staticmethod
    def requires_weighted(): return True
    @staticmethod
    def requires_source(): return True

    def run(self, source: str = None, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        if not source:
            vids = self.graph.get_vertex_ids()
            if not vids:
                return self.make_result(False, "图中没有顶点")
            source = vids[0]

        vertices = self.graph.get_vertex_ids()
        dist: Dict[str, float] = {v: float('inf') for v in vertices}
        prev: Dict[str, Optional[str]] = {v: None for v in vertices}
        dist[source] = 0
        visited = set()
        pq = [(0, source)]

        self.record_step(
            f"初始化：dist[{self.graph.get_vertex(source).label}] = 0，其余为 ∞",
            highlighted_vertices=[source],
            vertex_colors={source: "#00C853"},
            vertex_labels_extra={source: "0"},
            data_snapshot={"dist": dict(dist), "pq": list(pq)},
        )

        for v in vertices:
            if v != source:
                self.record_step(
                    f"顶点 {self.graph.get_vertex(v).label}：dist = ∞",
                    vertex_labels_extra={v: "∞"},
                )

        step = 0
        while pq:
            d, u = heapq.heappop(pq)
            if u in visited:
                continue
            visited.add(u)

            self.record_step(
                f"步骤{step+1}: 取出距离最小的顶点 {self.graph.get_vertex(u).label}，dist={d}",
                highlighted_vertices=[u],
                vertex_colors={u: "#FFA500"},
                vertex_labels_extra={u: str(d) if d != float('inf') else "∞"},
                data_snapshot={"dist": {k: v for k, v in dist.items()},
                              "visited": list(visited)},
            )

            for v in self.graph.get_neighbors(u):
                if v in visited:
                    continue
                edge = self.graph.get_edge(u, v)
                weight = edge.weight if edge else 1.0
                new_dist = dist[u] + weight

                if new_dist < dist[v]:
                    old_dist = dist[v]
                    dist[v] = new_dist
                    prev[v] = u
                    heapq.heappush(pq, (new_dist, v))

                    old_str = f"{old_dist:.1f}" if old_dist != float('inf') else "∞"
                    new_str = f"{new_dist:.1f}"
                    self.record_step(
                        f"松弛边 {self.graph.get_vertex(u).label}→{self.graph.get_vertex(v).label}: "
                        f"dist[{self.graph.get_vertex(v).label}] {old_str} → {new_str}",
                        highlighted_vertices=[v],
                        highlighted_edges=[(u, v)],
                        vertex_colors={v: "#FFD700"},
                        vertex_labels_extra={v: new_str},
                        edge_colors={f"{u},{v}": "#FFD700"},
                        data_snapshot={"dist": dict(dist), "pq_size": len(pq)},
                    )

            step += 1

        # 高亮最短路径树
        tree_edges = [(p, v) for v, p in prev.items() if p is not None]
        final_labels = {
            v: ("∞" if dist[v] == float('inf') else f"{dist[v]:.1f}")
            for v in vertices
        }
        self.record_step(
            "最短路径树构建完毕：绿色边组成从源点出发的最短路径树",
            description_detail="所有顶点的最短距离已确定，绿色边表示 predecessor 关系。",
            highlighted_vertices=list(visited),
            highlighted_edges=tree_edges,
            vertex_labels_extra=final_labels,
            vertex_colors={v: ("#00C853" if v == source else "#90CAF9") for v in visited},
            edge_colors={f"{u},{v}": "#00C853" for u, v in tree_edges},
            data_snapshot={"dist": dict(dist), "prev": dict(prev)},
            duration_ms=1200,
        )
        for vid in vertices:
            if vid != source and prev[vid]:
                path_edges = []
                cur = vid
                while prev[cur] is not None:
                    path_edges.append((prev[cur], cur))
                    cur = prev[cur]
                path_edges.reverse()
                self.record_step(
                    f"最短路径: {self.graph.get_vertex(source).label}→...→"
                    f"{self.graph.get_vertex(prev[vid]).label}→"
                    f"{self.graph.get_vertex(vid).label}，距离={dist[vid]:.1f}",
                    highlighted_vertices=[source, vid],
                    highlighted_edges=path_edges,
                    vertex_labels_extra=final_labels,
                    edge_colors={f"{u},{v}": "#FFD600" for u, v in path_edges},
                    duration_ms=1000,
                )

        self.recorder.finish_recording()
        return self.make_result(True,
            f"Dijkstra完成，从{self.graph.get_vertex(source).label}出发",
            {"dist": dist, "prev": prev, "source": source})


class BellmanFordAlgorithm(AlgorithmBase):
    """Bellman-Ford 最短路径算法"""

    @staticmethod
    def name(): return "Bellman-Ford 最短路径"
    @staticmethod
    def name_en(): return "bellman_ford"
    @staticmethod
    def description(): return "可处理负权边的单源最短路径，可检测负权环"
    @staticmethod
    def complexity(): return "O(VE)"
    @staticmethod
    def category(): return "最短路径"
    @staticmethod
    def chapter(): return 5
    @staticmethod
    def requires_weighted(): return True
    @staticmethod
    def requires_source(): return True

    def run(self, source: str = None, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        vertices = self.graph.get_vertex_ids()
        if not vertices:
            return self.make_result(False, "图中没有顶点")
        if not source:
            source = vertices[0]

        dist: Dict[str, float] = {v: float('inf') for v in vertices}
        prev: Dict[str, Optional[str]] = {v: None for v in vertices}
        dist[source] = 0

        self.record_step(
            f"初始化：dist[{self.graph.get_vertex(source).label}] = 0，其余=∞",
            highlighted_vertices=[source],
            vertex_colors={source: "#00C853"},
            vertex_labels_extra={source: "0"},
        )

        edges = self.graph.get_all_edges()
        n = len(vertices)

        for i in range(n - 1):
            self.record_step(f"--- 第 {i+1} 轮松弛 (共 {n-1} 轮) ---")
            updated = False
            for edge in edges:
                u, v = edge.source, edge.target
                if dist[u] != float('inf') and dist[u] + edge.weight < dist[v]:
                    old = dist[v]
                    dist[v] = dist[u] + edge.weight
                    prev[v] = u
                    updated = True

                    old_s = f"{old:.1f}" if old != float('inf') else "∞"
                    self.record_step(
                        f"松弛 {self.graph.get_vertex(u).label}→"
                        f"{self.graph.get_vertex(v).label}: "
                        f"dist[{self.graph.get_vertex(v).label}] {old_s} → {dist[v]:.1f}",
                        highlighted_edges=[(u, v)],
                        vertex_labels_extra={v: f"{dist[v]:.1f}"},
                    )

                # 无向图的另一个方向
                if not edge.directed and dist[v] != float('inf') and dist[v] + edge.weight < dist[u]:
                    old = dist[u]
                    dist[u] = dist[v] + edge.weight
                    prev[u] = v
                    updated = True
                    self.record_step(
                        f"松弛(反向) {self.graph.get_vertex(v).label}→"
                        f"{self.graph.get_vertex(u).label}: "
                        f"dist[{self.graph.get_vertex(u).label}] {old:.1f} → {dist[u]:.1f}",
                        highlighted_edges=[(v, u)],
                    )

            if not updated:
                self.record_step(f"第{i+1}轮无更新，提前结束")
                break

        # 负环检测
        negative_cycle = False
        self.record_step("--- 第 |V| 轮：负权环检测 ---")
        for edge in edges:
            u, v = edge.source, edge.target
            if dist[u] != float('inf') and dist[u] + edge.weight < dist[v]:
                negative_cycle = True
                self.record_step(
                    f"⚠️ 检测到负权环！边 {self.graph.get_vertex(u).label}→"
                    f"{self.graph.get_vertex(v).label} 可被继续松弛",
                    highlighted_edges=[(u, v)],
                    edge_colors={f"{u},{v}": "#FF0000"},
                )
                break

        if negative_cycle:
            self.recorder.finish_recording()
            return self.make_result(False, "图中存在负权环！")
        tree_edges = [(p, v) for v, p in prev.items() if p is not None]
        self.record_step(
            "Bellman-Ford 最短路径树构建完成",
            highlighted_edges=tree_edges,
            vertex_labels_extra={
                v: ("∞" if dist[v] == float('inf') else f"{dist[v]:.1f}")
                for v in vertices
            },
            edge_colors={f"{u},{v}": "#00C853" for u, v in tree_edges},
            duration_ms=1200,
        )
        self.recorder.finish_recording()
        return self.make_result(True,
            f"Bellman-Ford完成，从{self.graph.get_vertex(source).label}出发",
            {"dist": dist, "prev": prev})


class FloydWarshallAlgorithm(AlgorithmBase):
    """Floyd-Warshall 全源最短路径"""

    @staticmethod
    def name(): return "Floyd-Warshall 全源最短路径"
    @staticmethod
    def name_en(): return "floyd_warshall"
    @staticmethod
    def description(): return "动态规划求所有顶点对之间的最短路径"
    @staticmethod
    def complexity(): return "O(V³)"
    @staticmethod
    def space_complexity(): return "O(V²)"
    @staticmethod
    def category(): return "最短路径"
    @staticmethod
    def chapter(): return 5

    def run(self, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        vertices = self.graph.get_vertex_ids()
        n = len(vertices)
        if n == 0:
            return self.make_result(False, "图中没有顶点")
        if n > 50:
            return self.make_result(False, f"顶点数{n}>50，Floyd-Warshall可能较慢")

        idx = {v: i for i, v in enumerate(vertices)}
        INF = float('inf')

        # 初始化距离矩阵
        dist = [[INF] * n for _ in range(n)]
        nxt = [[None] * n for _ in range(n)]
        for i in range(n):
            dist[i][i] = 0

        for edge in self.graph.get_all_edges():
            i, j = idx[edge.source], idx[edge.target]
            dist[i][j] = min(dist[i][j], edge.weight)
            nxt[i][j] = edge.target
            if not edge.directed:
                dist[j][i] = min(dist[j][i], edge.weight)
                nxt[j][i] = edge.source

        self.record_step("初始化距离矩阵 D⁰", data_snapshot={
            "matrix": [[f"{dist[i][j]:.0f}" if dist[i][j] != INF else "∞"
                       for j in range(n)] for i in range(n)]
        })

        for k in range(n):
            vk = vertices[k]
            self.record_step(
                f"考虑中间顶点 {self.graph.get_vertex(vk).label}（k={k+1}/{n}）",
                highlighted_vertices=[vk],
                vertex_colors={vk: "#FFA500"},
            )

            for i in range(n):
                for j in range(n):
                    if dist[i][k] != INF and dist[k][j] != INF:
                        new_dist = dist[i][k] + dist[k][j]
                        if new_dist < dist[i][j]:
                            vi, vj = vertices[i], vertices[j]
                            old = dist[i][j]
                            dist[i][j] = new_dist
                            nxt[i][j] = nxt[i][k]
                            self.record_step(
                                f"更新: {self.graph.get_vertex(vi).label}→"
                                f"{self.graph.get_vertex(vj).label}: "
                                f"{old:.1f} → {new_dist:.1f}（经过{self.graph.get_vertex(vk).label}）",
                            )

        self.record_step("全源最短路径计算完成")
        self.recorder.finish_recording()

        # 构建结果
        result_dist = {}
        for i, vi in enumerate(vertices):
            for j, vj in enumerate(vertices):
                if i != j and dist[i][j] != INF:
                    result_dist[f"{vi},{vj}"] = dist[i][j]

        return self.make_result(True,
            f"Floyd-Warshall完成，{n}个顶点",
            {"dist_matrix": dist, "vertex_index": idx})


class SPFAAlgorithm(AlgorithmBase):
    """SPFA 最短路径（Bellman-Ford的队列优化）"""

    @staticmethod
    def name(): return "SPFA 最短路径"
    @staticmethod
    def name_en(): return "spfa"
    @staticmethod
    def description(): return "Bellman-Ford的队列优化版本，期望O(kE)"
    @staticmethod
    def complexity(): return "O(kE)，最坏 O(VE)"
    @staticmethod
    def category(): return "最短路径"
    @staticmethod
    def chapter(): return 5
    @staticmethod
    def requires_weighted(): return True
    @staticmethod
    def requires_source(): return True

    def run(self, source: str = None, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        vertices = self.graph.get_vertex_ids()
        if not vertices:
            return self.make_result(False, "图中没有顶点")
        if not source:
            source = vertices[0]

        dist = {v: float('inf') for v in vertices}
        in_queue = {v: False for v in vertices}
        count = {v: 0 for v in vertices}
        dist[source] = 0
        queue = deque([source])
        in_queue[source] = True

        self.record_step(
            f"初始化：{self.graph.get_vertex(source).label}入队，dist=0",
            highlighted_vertices=[source],
            vertex_colors={source: "#00C853"},
        )

        while queue:
            u = queue.popleft()
            in_queue[u] = False

            self.record_step(
                f"出队: {self.graph.get_vertex(u).label}，dist={dist[u]:.1f}",
                highlighted_vertices=[u],
                vertex_colors={u: "#FFA500"},
                data_snapshot={"queue_size": len(queue)},
            )

            for v in self.graph.get_neighbors(u):
                edge = self.graph.get_edge(u, v)
                weight = edge.weight if edge else 1.0
                new_dist = dist[u] + weight

                if new_dist < dist[v]:
                    old = dist[v]
                    dist[v] = new_dist
                    old_s = f"{old:.1f}" if old != float('inf') else "∞"
                    self.record_step(
                        f"松弛 {self.graph.get_vertex(u).label}→"
                        f"{self.graph.get_vertex(v).label}: {old_s}→{new_dist:.1f}",
                        highlighted_edges=[(u, v)],
                        vertex_labels_extra={v: f"{new_dist:.1f}"},
                    )

                    if not in_queue[v]:
                        queue.append(v)
                        in_queue[v] = True
                        count[v] += 1
                        if count[v] > len(vertices):
                            self.recorder.finish_recording()
                            return self.make_result(False, "检测到负权环！")

        self.recorder.finish_recording()
        return self.make_result(True,
            f"SPFA完成，从{self.graph.get_vertex(source).label}出发",
            {"dist": dist})
