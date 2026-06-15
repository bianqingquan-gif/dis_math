"""图性质计算器 —— 静态工具类"""
from typing import List, Tuple, Optional, Dict
from collections import deque
import networkx as nx
from src.core.graph_model import GraphModel


class GraphProperty:
    """图性质的数学判定 —— 所有方法为纯函数"""

    @staticmethod
    def is_connected(graph: GraphModel) -> bool:
        """无向图是否连通"""
        if graph.vertex_count() == 0:
            return True
        start = graph.get_vertex_ids()[0]
        visited = GraphProperty._bfs_vertices(graph, start)
        return len(visited) == graph.vertex_count()

    @staticmethod
    def is_strongly_connected(graph: GraphModel) -> bool:
        """有向图是否强连通"""
        if graph.vertex_count() == 0:
            return True
        g = graph.to_networkx()
        if not isinstance(g, nx.DiGraph):
            return GraphProperty.is_connected(graph)
        return nx.is_strongly_connected(g)

    @staticmethod
    def is_weakly_connected(graph: GraphModel) -> bool:
        """有向图是否弱连通（忽略方向）"""
        if not graph.directed:
            return GraphProperty.is_connected(graph)
        g = graph.to_networkx()
        return nx.is_weakly_connected(g)

    @staticmethod
    def connected_components(graph: GraphModel) -> List[List[str]]:
        """获取所有连通分量"""
        visited = set()
        components = []
        for vid in graph.get_vertex_ids():
            if vid not in visited:
                comp = GraphProperty._bfs_vertices(graph, vid)
                visited.update(comp)
                components.append(sorted(comp))
        return components

    @staticmethod
    def is_bipartite(graph: GraphModel) -> Tuple[bool, Tuple[List[str], List[str]]]:
        """判断图是否为二分图，返回 (是否二分, (左部, 右部))"""
        if graph.vertex_count() == 0:
            return True, ([], [])

        color: Dict[str, int] = {}
        left, right = [], []

        for start in graph.get_vertex_ids():
            if start in color:
                continue
            queue = deque([start])
            color[start] = 0
            left.append(start)

            while queue:
                u = queue.popleft()
                for v in graph.get_neighbors(u):
                    if v not in color:
                        color[v] = 1 - color[u]
                        if color[v] == 0:
                            left.append(v)
                        else:
                            right.append(v)
                        queue.append(v)
                    elif color[v] == color[u]:
                        return False, ([], [])

        return True, (left, right)

    @staticmethod
    def is_tree(graph: GraphModel) -> bool:
        """判断是否为树"""
        if graph.vertex_count() == 0:
            return True
        return (GraphProperty.is_connected(graph) and
                graph.edge_count() == graph.vertex_count() - 1)

    @staticmethod
    def is_forest(graph: GraphModel) -> Tuple[bool, int]:
        """判断是否为森林，返回 (是否森林, 连通分量数)"""
        components = GraphProperty.connected_components(graph)
        c = len(components)
        expected_edges = graph.vertex_count() - c
        is_forest = graph.edge_count() == expected_edges
        return is_forest, c

    @staticmethod
    def is_complete(graph: GraphModel) -> bool:
        """判断是否为完全图 K_n"""
        n = graph.vertex_count()
        if n <= 1:
            return True
        expected = n * (n - 1) // 2
        if graph.directed:
            expected = n * (n - 1)
        return graph.edge_count() == expected

    @staticmethod
    def is_regular(graph: GraphModel) -> Optional[int]:
        """判断是否为正则图，返回度数（若不是则None）"""
        if graph.vertex_count() == 0:
            return 0
        degrees = set()
        for vid in graph.get_vertex_ids():
            degrees.add(graph.get_degree(vid))
        if len(degrees) == 1:
            return degrees.pop()
        return None

    @staticmethod
    def is_planar(graph: GraphModel) -> bool:
        """判断是否为平面图（使用 NetworkX）"""
        try:
            g = graph.to_networkx()
            is_planar, _ = nx.check_planarity(g)
            return is_planar
        except Exception:
            # 使用欧拉公式快速否定：简单图 E ≤ 3V - 6 (V ≥ 3)
            n = graph.vertex_count()
            m = graph.edge_count()
            if n >= 3 and m > 3 * n - 6:
                return False
            return True

    @staticmethod
    def has_eulerian_circuit(graph: GraphModel) -> Tuple[bool, str]:
        """判断是否存在欧拉回路，返回 (是否存在, 理由)"""
        if graph.vertex_count() == 0:
            return False, "图为空"
        if graph.directed:
            if not GraphProperty.is_strongly_connected(graph):
                return False, "图不是强连通的"
            for vid in graph.get_vertex_ids():
                if graph.get_in_degree(vid) != graph.get_out_degree(vid):
                    return False, f"顶点 {vid} 入度≠出度"
            return True, "所有顶点入度=出度，且图强连通"
        else:
            if not GraphProperty.is_connected(graph):
                return False, "图不连通"
            odd_count = sum(1 for vid in graph.get_vertex_ids()
                          if graph.get_degree(vid) % 2 == 1)
            if odd_count == 0:
                return True, "所有顶点度数为偶数"
            return False, f"有 {odd_count} 个奇度顶点"

    @staticmethod
    def has_eulerian_trail(graph: GraphModel) -> Tuple[bool, str]:
        """判断是否存在欧拉迹（不要求回到起点）"""
        if graph.vertex_count() == 0:
            return False, "图为空"
        if graph.directed:
            if not GraphProperty.is_weakly_connected(graph):
                return False, "图不是弱连通的"
            diff_count = 0
            for vid in graph.get_vertex_ids():
                diff = graph.get_out_degree(vid) - graph.get_in_degree(vid)
                if diff == 1:
                    diff_count += 1
                elif diff == -1:
                    diff_count += 1
                elif diff != 0:
                    return False, f"顶点 {vid} 出入度不平衡"
            return diff_count in (0, 2), f"出入度差正值顶点数={diff_count}"
        else:
            if not GraphProperty.is_connected(graph):
                return False, "图不连通"
            odd_count = sum(1 for vid in graph.get_vertex_ids()
                          if graph.get_degree(vid) % 2 == 1)
            if odd_count in (0, 2):
                return True, f"恰有 {odd_count} 个奇度顶点"
            return False, f"有 {odd_count} 个奇度顶点（需要0或2个）"

    @staticmethod
    def degree_sequence(graph: GraphModel) -> List[int]:
        """获取降序度序列"""
        seq = [graph.get_degree(vid) for vid in graph.get_vertex_ids()]
        seq.sort(reverse=True)
        return seq

    @staticmethod
    def is_graphic_sequence(seq: List[int]) -> bool:
        """Havel-Hakimi 算法判定度序列是否可图"""
        seq = sorted([x for x in seq if x > 0], reverse=True)
        while seq:
            d = seq.pop(0)
            if d > len(seq):
                return False
            for i in range(d):
                seq[i] -= 1
                if seq[i] < 0:
                    return False
            seq = sorted([x for x in seq if x > 0], reverse=True)
        return True

    @staticmethod
    def chromatic_number_upper_bound(graph: GraphModel) -> int:
        """色数上界（贪心着色结果）"""
        if graph.vertex_count() == 0:
            return 0
        from src.algorithms.coloring import GreedyColoring
        n = graph.vertex_count()
        if n <= 30:
            result = GreedyColoring._compute_colors(graph)
            return result["colors_used"]
        return graph.get_degree(max(graph.get_vertex_ids(),
            key=lambda v: graph.get_degree(v))) + 1 if n > 0 else 0

    @staticmethod
    def connectivity_kappa(graph: GraphModel) -> int:
        """点连通度"""
        if graph.vertex_count() <= 1:
            return 0
        if GraphProperty.is_complete(graph):
            return graph.vertex_count() - 1
        try:
            g = graph.to_networkx()
            return nx.node_connectivity(g)
        except Exception:
            return 0

    @staticmethod
    def edge_connectivity_lambda(graph: GraphModel) -> int:
        """边连通度"""
        if graph.vertex_count() <= 1:
            return 0
        try:
            g = graph.to_networkx()
            return nx.edge_connectivity(g)
        except Exception:
            return 0

    @staticmethod
    def girth(graph: GraphModel) -> int:
        """最短环长度（围长）"""
        try:
            g = graph.to_networkx()
            # NetworkX 的 girth 可能不可用，手动 BFS
            return GraphProperty._compute_girth(graph)
        except Exception:
            return 0

    @staticmethod
    def _compute_girth(graph: GraphModel) -> int:
        """BFS计算最短环长度"""
        n = graph.vertex_count()
        min_cycle = n + 1
        for start in graph.get_vertex_ids():
            dist = {start: 0}
            parent = {start: None}
            queue = deque([start])
            while queue:
                u = queue.popleft()
                for v in graph.get_neighbors(u):
                    if v not in dist:
                        dist[v] = dist[u] + 1
                        parent[v] = u
                        queue.append(v)
                    elif parent[u] != v and parent.get(v) != u:
                        cycle_len = dist[u] + dist[v] + 1
                        if cycle_len < min_cycle:
                            min_cycle = cycle_len
        return min_cycle if min_cycle <= n else 0

    @staticmethod
    def diameter(graph: GraphModel) -> int:
        """图的直径"""
        if graph.vertex_count() <= 1:
            return 0
        max_dist = 0
        for start in graph.get_vertex_ids():
            dist = GraphProperty._bfs_distance(graph, start)
            if dist:
                max_dist = max(max_dist, max(dist.values()))
        return max_dist

    @staticmethod
    def _bfs_vertices(graph: GraphModel, start: str) -> List[str]:
        """BFS 获取从start可达的所有顶点"""
        visited = {start}
        queue = deque([start])
        while queue:
            u = queue.popleft()
            for v in graph.get_neighbors(u):
                if v not in visited:
                    visited.add(v)
                    queue.append(v)
        return list(visited)

    @staticmethod
    def _bfs_distance(graph: GraphModel, start: str) -> Dict[str, int]:
        """BFS 计算从start到所有顶点的距离"""
        dist = {start: 0}
        queue = deque([start])
        while queue:
            u = queue.popleft()
            for v in graph.get_neighbors(u):
                if v not in dist:
                    dist[v] = dist[u] + 1
                    queue.append(v)
        return dist
