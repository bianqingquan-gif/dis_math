"""教学演示管理器 —— 自动演示脚本与讲解播放"""
import json
import os
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, field
from enum import Enum

from PyQt6.QtCore import QObject, pyqtSignal, QTimer

from src.core.graph_model import GraphModel
from src.core.algorithm_engine import AlgorithmEngine
from src.ui.graph_canvas import GraphCanvas
from src.ui.template_library import TemplateLibrary
from src.animation.animation_engine import AnimationEngine


class TutorialMode(Enum):
    AUTO = "自动演示"
    INTERACTIVE = "交互演示"
    EXPLORE = "自由探索"


@dataclass
class TutorialInfo:
    id: str
    title: str
    description: str
    chapter: int
    duration_minutes: int
    difficulty: str
    has_quiz: bool = False


class TutorialManager(QObject):
    """教学演示管理器"""

    tutorial_started = pyqtSignal(str)
    tutorial_step = pyqtSignal(int, str)
    tutorial_finished = pyqtSignal()

    def __init__(self,
                 graph_model: GraphModel,
                 graph_canvas: GraphCanvas,
                 algorithm_engine: AlgorithmEngine,
                 animation_engine: AnimationEngine,
                 parent=None):
        super().__init__(parent)
        self.graph_model = graph_model
        self.canvas = graph_canvas
        self.algo_engine = algorithm_engine
        self.anim_engine = animation_engine
        self._template_lib = TemplateLibrary()

        self._current_tutorial: Optional[Dict] = None
        self._current_phase: int = 0
        self._current_mode: TutorialMode = TutorialMode.AUTO

    def _next_phase(self):
        """自动演示模式：推进到下一阶段"""
        pass

    def get_available_tutorials(self) -> List[TutorialInfo]:
        """获取所有可用教学演示"""
        tutorials = [
            TutorialInfo("dijkstra_intro", "Dijkstra 最短路径算法详解",
                        "逐步演示Dijkstra算法的工作原理", 5, 8, "中级", True),
            TutorialInfo("prim_intro", "Prim 最小生成树算法",
                        "演示Prim算法的割扩展过程", 6, 7, "中级"),
            TutorialInfo("kruskal_intro", "Kruskal 最小生成树算法",
                        "演示Kruskal排序+并查集过程", 6, 7, "中级"),
            TutorialInfo("dfs_intro", "DFS 深度优先搜索",
                        "深入理解DFS的回溯机制", 4, 6, "入门"),
            TutorialInfo("bfs_intro", "BFS 广度优先搜索",
                        "理解BFS的层级展开和最短路径性质", 4, 6, "入门"),
            TutorialInfo("topo_intro", "拓扑排序",
                        "Kahn入度表法演示课程先修关系", 7, 6, "入门"),
            TutorialInfo("coloring_intro", "图着色与四色定理",
                        "贪心着色算法演示", 9, 8, "中级"),
            TutorialInfo("matching_intro", "匈牙利算法与二分图匹配",
                        "增广路径搜索与匹配翻转", 10, 10, "中级"),
            TutorialInfo("maxflow_intro", "最大流与最小割",
                        "Ford-Fulkerson增广路径方法", 11, 10, "高级"),
            TutorialInfo("euler_intro", "欧拉回路与中国邮递员",
                        "Hierholzer算法演示", 8, 8, "中级"),
            TutorialInfo("scc_intro", "强连通分量",
                        "Tarjan SCC算法单次DFS求解", 2, 8, "高级"),
            TutorialInfo("pagerank_intro", "PageRank 网页排名",
                        "迭代计算网页重要性", 13, 8, "中级"),
        ]
        return tutorials

    def load_tutorial_by_id(self, tutorial_id: str) -> Optional[Dict]:
        """加载指定教程脚本"""
        tutorials_dir = os.path.join(os.path.dirname(__file__),
                                     "..", "..", "resources", "tutorials")
        path = os.path.join(tutorials_dir, f"{tutorial_id}.json")
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return None

    def start_tutorial(self, tutorial_id: str,
                      mode: TutorialMode = TutorialMode.AUTO) -> None:
        """开始教学演示"""
        self._current_mode = mode
        self._current_phase = 0

        # 根据tutorial_id加载对应教程
        # 这里使用内置逻辑
        handlers = {
            'dijkstra_intro': self._tutorial_dijkstra,
            'prim_intro': self._tutorial_prim,
            'kruskal_intro': self._tutorial_kruskal,
            'dfs_intro': self._tutorial_dfs,
            'bfs_intro': self._tutorial_bfs,
            'topo_intro': self._tutorial_topo,
            'coloring_intro': self._tutorial_coloring,
            'matching_intro': self._tutorial_matching,
            'maxflow_intro': self._tutorial_maxflow,
            'euler_intro': self._tutorial_euler,
            'scc_intro': self._tutorial_scc,
            'pagerank_intro': self._tutorial_pagerank,
        }

        handler = handlers.get(tutorial_id)
        if handler:
            self.tutorial_started.emit(tutorial_id)
            handler()

    def _tutorial_dijkstra(self):
        """Dijkstra算法教学演示"""
        # 加载示例图
        template = self._template_lib.dijkstra_example_graph()
        self._load_template_to_model(template)
        self.tutorial_step.emit(0, "加载Dijkstra教学的加权示例图。\n源点 s，汇点 t，黄色标注为当前处理顶点。")
        QTimer.singleShot(2000, lambda: self._run_algo_tutorial('dijkstra', source='s'))

    def _tutorial_prim(self):
        template = self._template_lib.mst_example_graph()
        self._load_template_to_model(template)
        self.tutorial_step.emit(0, "Prim算法演示：每次选择与树相连的最小权边。")
        QTimer.singleShot(2000, lambda: self._run_algo_tutorial('prim'))

    def _tutorial_kruskal(self):
        template = self._template_lib.mst_example_graph()
        self._load_template_to_model(template)
        self.tutorial_step.emit(0, "Kruskal算法演示：边按权重排序，贪心选取不成环的边。")
        QTimer.singleShot(2000, lambda: self._run_algo_tutorial('kruskal'))

    def _tutorial_dfs(self):
        template = self._template_lib.cycle_graph(8)
        self._load_template_to_model(template)
        self.tutorial_step.emit(0, "DFS深度优先搜索：沿一条路径走到底，无法前进时回溯。")
        QTimer.singleShot(2000, lambda: self._run_algo_tutorial('dfs'))

    def _tutorial_bfs(self):
        template = self._template_lib.star_graph(8)
        self._load_template_to_model(template)
        self.tutorial_step.emit(0, "BFS广度优先搜索：按层展开，先访问距离起点近的顶点。")
        QTimer.singleShot(2000, lambda: self._run_algo_tutorial('bfs'))

    def _tutorial_topo(self):
        template = self._template_lib.dag_example()
        self._load_template_to_model(template)
        self.tutorial_step.emit(0, "拓扑排序：Kahn入度表法。模拟课程先修关系排序。")
        QTimer.singleShot(2000, lambda: self._run_algo_tutorial('kahn_topo'))

    def _tutorial_coloring(self):
        template = self._template_lib.coloring_example_graph()
        self._load_template_to_model(template)
        self.tutorial_step.emit(0, "图着色：Welsh-Powell贪心算法。按度数降序逐顶点着色。")
        QTimer.singleShot(2000, lambda: self._run_algo_tutorial('greedy_coloring'))

    def _tutorial_matching(self):
        template = self._template_lib.bipartite_example()
        self._load_template_to_model(template)
        self.tutorial_step.emit(0, "匈牙利算法：寻找二分图最大匹配。通过增广路径翻转实现。")
        QTimer.singleShot(2000, lambda: self._run_algo_tutorial('hungarian'))

    def _tutorial_maxflow(self):
        template = self._template_lib.flow_network_example()
        self._load_template_to_model(template)
        self.tutorial_step.emit(0, "最大流算法：Ford-Fulkerson增广路径方法。\n源点 s，汇点 t，容量标注在边上。")
        QTimer.singleShot(2000, lambda: self._run_algo_tutorial('ford_fulkerson', source='s', sink='t'))

    def _tutorial_euler(self):
        template = self._template_lib.cycle_graph(6)
        model = self._load_template_to_model(template)
        # 添加对角线使所有顶点度数为偶数
        model.add_edge('A', 'D')
        model.add_edge('B', 'E')
        model.add_edge('C', 'F')
        self.tutorial_step.emit(0, "欧拉回路：Hierholzer算法。所有顶点度数为偶数时存在欧拉回路。")
        QTimer.singleShot(2000, lambda: self._run_algo_tutorial('hierholzer'))

    def _tutorial_scc(self):
        # 创建有向图示例
        model = GraphModel(directed=True)
        model.blockSignals(True)
        from src.core.graph_elements import Vertex, Edge
        vdata = [('A',100,100),('B',300,50),('C',500,100),('D',500,300),
                 ('E',300,350),('F',100,300)]
        for vid, x, y in vdata:
            model._vertices[vid] = Vertex(id=vid, label=vid, x=x, y=y)
        edata = [('A','B'),('B','C'),('C','B'),('B','D'),('D','E'),
                 ('E','F'),('F','A'),('E','D')]
        for u, v in edata:
            model._edges[(u,v)] = Edge(source=u, target=v, directed=True)
        model.blockSignals(False)
        model.graph_changed.emit()
        self.graph_model.blockSignals(True)
        self.graph_model._vertices = dict(model._vertices)
        self.graph_model._edges = dict(model._edges)
        self.graph_model.directed = True
        self.graph_model.blockSignals(False)
        self.graph_model.graph_changed.emit()
        self.tutorial_step.emit(0, "Tarjan SCC：单次DFS求解所有强连通分量。")
        QTimer.singleShot(2000, lambda: self._run_algo_tutorial('tarjan_scc'))

    def _tutorial_pagerank(self):
        model = GraphModel(directed=True)
        model.blockSignals(True)
        from src.core.graph_elements import Vertex, Edge
        vdata = [('A',100,300),('B',300,100),('C',500,100),('D',300,500),
                 ('E',500,300),('F',500,500)]
        for vid, x, y in vdata:
            model._vertices[vid] = Vertex(id=vid, label=vid, x=x, y=y)
        edata = [('A','B'),('A','C'),('B','C'),('B','D'),('C','E'),
                 ('D','E'),('D','F'),('E','F'),('F','A')]
        for u, v in edata:
            model._edges[(u,v)] = Edge(source=u, target=v, directed=True)
        model.blockSignals(False)
        model.graph_changed.emit()
        self._load_template_to_model(model)
        self.tutorial_step.emit(0, "PageRank：模拟网页链接关系，迭代计算重要性排名。")
        QTimer.singleShot(2000, lambda: self._run_algo_tutorial('pagerank'))

    def _load_template_to_model(self, template: GraphModel):
        """将模板图加载到当前模型（保留信号）"""
        self.graph_model.clear()
        self.graph_model.directed = template.directed
        self.graph_model.weighted = template.weighted
        self.graph_model.name = template.name
        self.graph_model.blockSignals(True)
        for v in template.get_all_vertices():
            self.graph_model._vertices[v.id] = v
        for e in template.get_all_edges():
            self.graph_model._edges[e.key] = e
        self.graph_model.blockSignals(False)
        self.graph_model.graph_changed.emit()
        return template

    def _run_algo_tutorial(self, algo_name: str, **params):
        """运行算法并自动播放"""
        self.algo_engine.run_async(algo_name, **params)

    def next_step(self):
        """交互模式：手动前进"""
        self.anim_engine.step_forward()

    def stop(self):
        self.anim_engine.stop()
        self.tutorial_finished.emit()

    def skip_to_result(self):
        """跳到最终结果"""
        total = self.anim_engine.get_total_steps()
        if total > 0:
            self.anim_engine.goto_step(total - 1)
