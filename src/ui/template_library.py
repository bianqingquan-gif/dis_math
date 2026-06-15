"""图模板库 —— 预置常见教学图的工厂方法"""
from typing import List, Dict, Callable, Any
import math
import random

from PyQt6.QtCore import QObject, pyqtSignal

from src.core.graph_model import GraphModel


class TemplateLibrary(QObject):
    """图模板库"""

    template_selected = pyqtSignal(GraphModel, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._templates = {}

    # ================== 基本图族 ==================

    @staticmethod
    def complete_graph(n: int) -> GraphModel:
        """完全图 K_n"""
        model = GraphModel(directed=False, weighted=False)
        model.name = f"K_{n}"
        model.blockSignals(True)
        radius = min(150 * n, 600)
        cx, cy = 400, 350
        for i in range(n):
            angle = 2 * math.pi * i / n - math.pi / 2
            label = chr(65 + i) if i < 26 else f"V{i}"
            vid = label
            x = cx + radius * math.cos(angle)
            y = cy + radius * math.sin(angle)
            from src.core.graph_elements import Vertex
            model._vertices[vid] = Vertex(id=vid, label=label, x=x, y=y)
        for i in range(n):
            for j in range(i + 1, n):
                ui = chr(65 + i) if i < 26 else f"V{i}"
                uj = chr(65 + j) if j < 26 else f"V{j}"
                from src.core.graph_elements import Edge
                model._edges[(ui, uj)] = Edge(source=ui, target=uj)
        model.blockSignals(False)
        return model

    @staticmethod
    def cycle_graph(n: int) -> GraphModel:
        """环图 C_n"""
        model = GraphModel()
        model.name = f"C_{n}"
        model.blockSignals(True)
        from src.core.graph_elements import Vertex, Edge
        radius = min(150 * max(3, n), 600)
        cx, cy = 400, 350
        labels = [chr(65 + i) if i < 26 else f"V{i}" for i in range(n)]
        for i, label in enumerate(labels):
            angle = 2 * math.pi * i / n - math.pi / 2
            model._vertices[label] = Vertex(id=label, label=label,
                x=cx + radius * math.cos(angle), y=cy + radius * math.sin(angle))
        for i in range(n):
            model._edges[(labels[i], labels[(i+1) % n])] = Edge(
                source=labels[i], target=labels[(i+1) % n])
        model.blockSignals(False)
        return model

    @staticmethod
    def path_graph(n: int) -> GraphModel:
        """路径图 P_n"""
        model = GraphModel()
        model.name = f"P_{n}"
        model.blockSignals(True)
        from src.core.graph_elements import Vertex, Edge
        labels = [chr(65 + i) if i < 26 else f"V{i}" for i in range(n)]
        for i, label in enumerate(labels):
            model._vertices[label] = Vertex(id=label, label=label,
                x=100 + i * 120, y=350)
        for i in range(n - 1):
            model._edges[(labels[i], labels[i+1])] = Edge(
                source=labels[i], target=labels[i+1])
        model.blockSignals(False)
        return model

    @staticmethod
    def wheel_graph(n: int) -> GraphModel:
        """轮图 W_n（C_{n-1} + 中心）"""
        model = GraphModel()
        model.name = f"W_{n}"
        model.blockSignals(True)
        from src.core.graph_elements import Vertex, Edge
        m = n - 1
        radius = min(150 * max(3, m), 500)
        cx, cy = 400, 350
        labels = ['C'] + [chr(65 + i) if i < 26 else f"V{i}" for i in range(m)]
        model._vertices['C'] = Vertex(id='C', label='C', x=cx, y=cy)
        for i, label in enumerate(labels[1:]):
            angle = 2 * math.pi * i / m - math.pi / 2
            model._vertices[label] = Vertex(id=label, label=label,
                x=cx + radius * math.cos(angle), y=cy + radius * math.sin(angle))
            model._edges[('C', label)] = Edge(source='C', target=label)
        for i in range(m):
            model._edges[(labels[i+1], labels[(i+1) % m + 1])] = Edge(
                source=labels[i+1], target=labels[(i+1) % m + 1])
        model.blockSignals(False)
        return model

    @staticmethod
    def complete_bipartite(m: int, n: int) -> GraphModel:
        """完全二分图 K_{m,n}"""
        model = GraphModel()
        model.name = f"K_{{{m},{n}}}"
        model.blockSignals(True)
        from src.core.graph_elements import Vertex, Edge
        left_labels = [f"L{i+1}" for i in range(m)]
        right_labels = [f"R{i+1}" for i in range(n)]
        for i, label in enumerate(left_labels):
            model._vertices[label] = Vertex(id=label, label=label,
                x=200, y=150 + i * 120)
        for i, label in enumerate(right_labels):
            model._vertices[label] = Vertex(id=label, label=label,
                x=500, y=150 + i * 120)
        for u in left_labels:
            for v in right_labels:
                model._edges[(u, v)] = Edge(source=u, target=v)
        model.blockSignals(False)
        return model

    @staticmethod
    def peterson_graph() -> GraphModel:
        """Peterson 图"""
        model = GraphModel()
        model.name = "Peterson 图"
        model.blockSignals(True)
        from src.core.graph_elements import Vertex, Edge
        labels = [f"P{i+1}" for i in range(10)]
        cx, cy = 350, 300
        r_outer, r_inner = 200, 100
        for i in range(5):
            a = 2 * math.pi * i / 5 - math.pi / 2
            model._vertices[labels[i]] = Vertex(id=labels[i], label=labels[i],
                x=cx + r_outer * math.cos(a), y=cy + r_outer * math.sin(a))
        for i in range(5, 10):
            a = 2 * math.pi * (i-5) / 5 - math.pi / 2
            model._vertices[labels[i]] = Vertex(id=labels[i], label=labels[i],
                x=cx + r_inner * math.cos(a - 0.2), y=cy + r_inner * math.sin(a))
        edges_p = [(0,1),(1,2),(2,3),(3,4),(4,0),  # 外环
                   (5,7),(7,9),(9,6),(6,8),(8,5),  # 内环
                   (0,5),(1,6),(2,7),(3,8),(4,9)]  # 内外连接
        for u, v in edges_p:
            model._edges[(labels[u], labels[v])] = Edge(source=labels[u], target=labels[v])
        model.blockSignals(False)
        return model

    @staticmethod
    def grid_graph(rows: int, cols: int) -> GraphModel:
        """网格图"""
        model = GraphModel()
        model.name = f"Grid {rows}×{cols}"
        model.blockSignals(True)
        from src.core.graph_elements import Vertex, Edge
        spacing = 100
        for r in range(rows):
            for c in range(cols):
                vid = f"({r},{c})"
                model._vertices[vid] = Vertex(id=vid, label=vid,
                    x=150 + c * spacing, y=100 + r * spacing)
        for r in range(rows):
            for c in range(cols):
                vid = f"({r},{c})"
                if c + 1 < cols:
                    nid = f"({r},{c+1})"
                    model._edges[(vid, nid)] = Edge(source=vid, target=nid)
                if r + 1 < rows:
                    nid = f"({r+1},{c})"
                    model._edges[(vid, nid)] = Edge(source=vid, target=nid)
        model.blockSignals(False)
        return model

    @staticmethod
    def star_graph(n: int) -> GraphModel:
        """星图 K_{1,n}"""
        model = GraphModel()
        model.name = f"Star (K_{{1,{n}}})"
        model.blockSignals(True)
        from src.core.graph_elements import Vertex, Edge
        labels = [f"C"] + [f"V{i}" for i in range(n)]
        model._vertices['C'] = Vertex(id='C', label='C', x=400, y=300)
        radius = min(150 + n * 20, 500)
        for i in range(n):
            angle = 2 * math.pi * i / n
            model._vertices[labels[i+1]] = Vertex(id=labels[i+1], label=labels[i+1],
                x=400 + radius * math.cos(angle), y=300 + radius * math.sin(angle))
            model._edges[('C', labels[i+1])] = Edge(source='C', target=labels[i+1])
        model.blockSignals(False)
        return model

    # ================== 教学示例图 ==================

    @staticmethod
    def dijkstra_example_graph() -> GraphModel:
        """Dijkstra教学示例加权图"""
        model = GraphModel(weighted=True)
        model.name = "Dijkstra 示例图"
        model.blockSignals(True)
        from src.core.graph_elements import Vertex, Edge
        vdata = [('s', 100, 300), ('a', 300, 150), ('b', 300, 450),
                 ('c', 500, 200), ('d', 500, 400), ('t', 700, 300)]
        for vid, x, y in vdata:
            model._vertices[vid] = Vertex(id=vid, label=vid.upper(), x=x, y=y)
        edata = [('s','a',4),('s','b',2),('a','b',1),('a','c',5),
                 ('b','d',8),('c','t',6),('d','t',3),('c','d',2)]
        for u, v, w in edata:
            model._edges[(u, v)] = Edge(source=u, target=v, weight=w)
        model.blockSignals(False)
        return model

    @staticmethod
    def mst_example_graph() -> GraphModel:
        """MST教学示例加权图"""
        model = GraphModel(weighted=True)
        model.name = "MST 示例图"
        model.blockSignals(True)
        from src.core.graph_elements import Vertex, Edge
        vdata = [('A', 100, 200), ('B', 300, 100), ('C', 500, 150),
                 ('D', 200, 400), ('E', 400, 350), ('F', 600, 300)]
        for vid, x, y in vdata:
            model._vertices[vid] = Vertex(id=vid, label=vid, x=x, y=y)
        edata = [('A','B',3),('A','D',4),('B','C',5),('B','D',2),('B','E',7),
                 ('C','E',6),('C','F',4),('D','E',1),('E','F',2)]
        for u, v, w in edata:
            model._edges[(u, v)] = Edge(source=u, target=v, weight=w)
        model.blockSignals(False)
        return model

    @staticmethod
    def flow_network_example() -> GraphModel:
        """网络流教学示例"""
        model = GraphModel(directed=True, weighted=True)
        model.name = "网络流 示例图"
        model.blockSignals(True)
        from src.core.graph_elements import Vertex, Edge
        vdata = [('s', 100, 300), ('a', 300, 150), ('b', 300, 450),
                 ('c', 550, 200), ('d', 550, 400), ('t', 750, 300)]
        for vid, x, y in vdata:
            model._vertices[vid] = Vertex(id=vid, label=vid.upper(), x=x, y=y)
        edata = [('s','a',16),('s','b',13),('a','b',10),('a','c',12),
                 ('b','a',4),('b','d',14),('c','b',9),('c','t',20),
                 ('d','c',7),('d','t',4)]
        for u, v, w in edata:
            model._edges[(u, v)] = Edge(source=u, target=v, weight=w, directed=True)
        model.blockSignals(False)
        return model

    @staticmethod
    def coloring_example_graph() -> GraphModel:
        """图着色教学示例"""
        model = GraphModel()
        model.name = "图着色 示例图"
        model.blockSignals(True)
        from src.core.graph_elements import Vertex, Edge
        labels = ['A','B','C','D','E','F']
        cx, cy, r = 350, 300, 220
        for i, label in enumerate(labels):
            a = 2 * math.pi * i / 6 - math.pi / 2
            model._vertices[label] = Vertex(id=label, label=label,
                x=cx + r * math.cos(a), y=cy + r * math.sin(a))
        e_pairs = [('A','B'),('B','C'),('C','D'),('D','E'),('E','F'),('F','A'),
                   ('A','C'),('A','D'),('B','E'),('C','F')]
        for u, v in e_pairs:
            model._edges[(u, v)] = Edge(source=u, target=v)
        model.blockSignals(False)
        return model

    @staticmethod
    def dag_example() -> GraphModel:
        """DAG教学示例（课程先修关系）"""
        model = GraphModel(directed=True)
        model.name = "DAG 示例图"
        model.blockSignals(True)
        from src.core.graph_elements import Vertex, Edge
        vdata = [
            ('数分', 50, 100), ('高代', 250, 50), ('离散', 150, 200),
            ('概率', 350, 150), ('抽代', 400, 300), ('拓扑', 500, 100),
            ('优化', 550, 250), ('论文', 650, 200)
        ]
        for vid, x, y in vdata:
            model._vertices[vid] = Vertex(id=vid, label=vid, x=x, y=y)
        edata = [('数分','概率'),('数分','优化'),('高代','抽代'),('高代','概率'),
                 ('离散','优化'),('离散','拓扑'),('概率','论文'),
                 ('抽代','论文'),('拓扑','论文'),('优化','论文')]
        for u, v in edata:
            model._edges[(u, v)] = Edge(source=u, target=v, directed=True)
        model.blockSignals(False)
        return model

    @staticmethod
    def bipartite_example() -> GraphModel:
        """二分图匹配示例"""
        model = GraphModel()
        model.name = "二分图匹配 示例图"
        model.blockSignals(True)
        from src.core.graph_elements import Vertex, Edge
        left = ['A','B','C','D']
        right = ['1','2','3','4']
        for i, v in enumerate(left):
            model._vertices[v] = Vertex(id=v, label=v, x=150, y=100 + i * 100)
        for i, v in enumerate(right):
            model._vertices[v] = Vertex(id=v, label=v, x=500, y=100 + i * 100)
        e_pairs = [('A','1'),('A','2'),('B','2'),('B','3'),('C','2'),('C','3'),
                   ('C','4'),('D','3'),('D','4')]
        for u, v in e_pairs:
            model._edges[(u, v)] = Edge(source=u, target=v)
        model.blockSignals(False)
        return model

    # ================== 模板列表 ==================

    def get_all_templates(self) -> List[Dict[str, Any]]:
        return [
            {'id': 'complete', 'name': '完全图 K_n', 'category': '基本图族',
             'description': '每对顶点之间都有一条边', 'factory': self.complete_graph,
             'params': {'n': (int, 5, '顶点数')}},
            {'id': 'cycle', 'name': '环图 C_n', 'category': '基本图族',
             'description': 'n个顶点组成的单环', 'factory': self.cycle_graph,
             'params': {'n': (int, 6, '顶点数')}},
            {'id': 'path', 'name': '路径图 P_n', 'category': '基本图族',
             'description': 'n个顶点排成一条线', 'factory': self.path_graph,
             'params': {'n': (int, 5, '顶点数')}},
            {'id': 'wheel', 'name': '轮图 W_n', 'category': '基本图族',
             'description': '环+中心顶点', 'factory': self.wheel_graph,
             'params': {'n': (int, 6, '顶点数')}},
            {'id': 'bipartite', 'name': '完全二分图 K_{m,n}', 'category': '基本图族',
             'description': '两部之间所有可能的边', 'factory': self.complete_bipartite,
             'params': {'m': (int, 3, '左部顶点数'), 'n': (int, 3, '右部顶点数')}},
            {'id': 'peterson', 'name': 'Peterson 图', 'category': '特殊图',
             'description': '10顶点3-正则图，经典反例来源', 'factory': self.peterson_graph,
             'params': {}},
            {'id': 'grid', 'name': '网格图', 'category': '基本图族',
             'description': '矩形网格', 'factory': self.grid_graph,
             'params': {'rows': (int, 3, '行数'), 'cols': (int, 4, '列数')}},
            {'id': 'star', 'name': '星图', 'category': '基本图族',
             'description': '一个中心连向n个叶节点', 'factory': self.star_graph,
             'params': {'n': (int, 5, '叶节点数')}},
            {'id': 'dijkstra', 'name': 'Dijkstra 示例图', 'category': '教学示例',
             'description': '加权最短路径教学用图', 'factory': self.dijkstra_example_graph,
             'params': {}},
            {'id': 'mst', 'name': 'MST 示例图', 'category': '教学示例',
             'description': '最小生成树教学用图', 'factory': self.mst_example_graph,
             'params': {}},
            {'id': 'flow', 'name': '网络流 示例图', 'category': '教学示例',
             'description': '最大流教学用图(有向加权)', 'factory': self.flow_network_example,
             'params': {}},
            {'id': 'coloring', 'name': '图着色 示例图', 'category': '教学示例',
             'description': '贪心着色教学用图', 'factory': self.coloring_example_graph,
             'params': {}},
            {'id': 'dag', 'name': 'DAG 示例图', 'category': '教学示例',
             'description': '拓扑排序/关键路径教学用图', 'factory': self.dag_example,
             'params': {}},
            {'id': 'bip_match', 'name': '二分图匹配 示例图', 'category': '教学示例',
             'description': '匈牙利算法教学用图', 'factory': self.bipartite_example,
             'params': {}},
        ]
