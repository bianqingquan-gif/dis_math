"""算法引擎 —— 统一算法注册与执行入口"""
from typing import Dict, Type, List, Optional
from PyQt6.QtCore import QObject, pyqtSignal, QThread

from src.core.graph_model import GraphModel
from src.core.step_recorder import StepRecorder, AlgorithmResult
from src.algorithms.base import AlgorithmBase
from src.algorithms.traversal import DFSTraversal, BFSTraversal, EdgeClassifier
from src.algorithms.shortest_path import (
    DijkstraAlgorithm, BellmanFordAlgorithm,
    FloydWarshallAlgorithm, SPFAAlgorithm
)
from src.algorithms.mst import PrimAlgorithm, KruskalAlgorithm
from src.algorithms.topological import (
    KahnTopoSort, DFSTopoSort, CriticalPathMethod
)
from src.algorithms.euler_hamilton import (
    HierholzerAlgorithm, FleuryAlgorithm, HamiltonianBacktrack
)
from src.algorithms.coloring import GreedyColoring, BacktrackColoring
from src.algorithms.matching import HungarianAlgorithm, GaleShapleyAlgorithm
from src.algorithms.network_flow import (
    FordFulkersonAlgorithm, EdmondsKarpAlgorithm, MinCutDemo
)
from src.algorithms.connectivity import (
    TarjanCutVertex, TarjanSCC, KosarajuSCC
)
from src.algorithms.spectral import AdjacencySpectrum, LaplacianSpectrum, PageRankDemo


class AlgorithmWorker(QThread):
    """算法执行工作线程 —— 防止阻塞UI"""
    finished = pyqtSignal(object)   # AlgorithmResult
    error = pyqtSignal(str)

    def __init__(self, algo_class: Type[AlgorithmBase], graph: GraphModel,
                 params: dict):
        super().__init__()
        self.algo_class = algo_class
        self.graph = graph
        self.params = params

    def run(self):
        try:
            recorder = StepRecorder()
            algo = self.algo_class(self.graph, recorder)
            result = algo.run(**self.params)
            self.finished.emit(result)
        except Exception as e:
            import traceback
            self.error.emit(f"{str(e)}\n{traceback.format_exc()}")


class AlgorithmEngine(QObject):
    """算法执行引擎 —— 对外统一接口"""

    algorithm_finished = pyqtSignal(AlgorithmResult)
    algorithm_error = pyqtSignal(str)

    # 算法注册表
    ALGORITHM_REGISTRY: Dict[str, Type[AlgorithmBase]] = {
        'dfs': DFSTraversal,
        'bfs': BFSTraversal,
        'edge_classify': EdgeClassifier,
        'dijkstra': DijkstraAlgorithm,
        'bellman_ford': BellmanFordAlgorithm,
        'floyd_warshall': FloydWarshallAlgorithm,
        'spfa': SPFAAlgorithm,
        'prim': PrimAlgorithm,
        'kruskal': KruskalAlgorithm,
        'kahn_topo': KahnTopoSort,
        'dfs_topo': DFSTopoSort,
        'critical_path': CriticalPathMethod,
        'hierholzer': HierholzerAlgorithm,
        'fleury': FleuryAlgorithm,
        'hamiltonian_backtrack': HamiltonianBacktrack,
        'greedy_coloring': GreedyColoring,
        'backtrack_coloring': BacktrackColoring,
        'hungarian': HungarianAlgorithm,
        'gale_shapley': GaleShapleyAlgorithm,
        'ford_fulkerson': FordFulkersonAlgorithm,
        'edmonds_karp': EdmondsKarpAlgorithm,
        'min_cut_demo': MinCutDemo,
        'tarjan_cut_vertex': TarjanCutVertex,
        'tarjan_scc': TarjanSCC,
        'kosaraju_scc': KosarajuSCC,
        'adjacency_spectrum': AdjacencySpectrum,
        'laplacian_spectrum': LaplacianSpectrum,
        'pagerank': PageRankDemo,
    }

    def __init__(self, graph: GraphModel):
        super().__init__()
        self.graph = graph
        self._worker: Optional[AlgorithmWorker] = None

    def get_algorithm_names(self) -> List[str]:
        return list(self.ALGORITHM_REGISTRY.keys())

    def get_algorithm_info(self, name_en: str) -> dict:
        cls = self.ALGORITHM_REGISTRY.get(name_en)
        if not cls:
            return {}
        return {
            "name": cls.name(),
            "name_en": cls.name_en(),
            "description": cls.description(),
            "complexity": cls.complexity(),
            "space_complexity": cls.space_complexity(),
            "category": cls.category(),
            "chapter": cls.chapter(),
            "requires_directed": cls.requires_directed(),
            "requires_weighted": cls.requires_weighted(),
            "requires_source": cls.requires_source(),
            "requires_target": cls.requires_target(),
            "theorem_references": cls.theorem_references(),
        }

    def get_algorithms_by_category(self) -> Dict[str, List[dict]]:
        """按分类组织算法列表"""
        categories: Dict[str, List[dict]] = {}
        for name_en, cls in self.ALGORITHM_REGISTRY.items():
            cat = cls.category()
            if cat not in categories:
                categories[cat] = []
            categories[cat].append({
                "name_en": name_en,
                "name": cls.name(),
                "description": cls.description(),
                "complexity": cls.complexity(),
                "requires_source": cls.requires_source(),
                "requires_target": cls.requires_target(),
            })
        return categories

    def run_async(self, algorithm_name: str, **params) -> None:
        """异步执行算法"""
        if algorithm_name not in self.ALGORITHM_REGISTRY:
            self.algorithm_error.emit(f"未知算法: {algorithm_name}")
            return

        if self._worker and self._worker.isRunning():
            self._worker.terminate()
            self._worker.wait()

        algo_class = self.ALGORITHM_REGISTRY[algorithm_name]
        self._worker = AlgorithmWorker(algo_class, self.graph, params)
        self._worker.finished.connect(self._on_algorithm_finished)
        self._worker.error.connect(self._on_algorithm_error)
        self._worker.start()

    def run_sync(self, algorithm_name: str, **params) -> AlgorithmResult:
        """同步执行算法（调试用）"""
        if algorithm_name not in self.ALGORITHM_REGISTRY:
            raise ValueError(f"未知算法: {algorithm_name}")

        algo_class = self.ALGORITHM_REGISTRY[algorithm_name]
        recorder = StepRecorder()
        algo = algo_class(self.graph, recorder)
        return algo.run(**params)

    def cancel(self) -> None:
        if self._worker and self._worker.isRunning():
            self._worker.terminate()
            self._worker.wait()

    def _on_algorithm_finished(self, result: AlgorithmResult):
        self.algorithm_finished.emit(result)

    def _on_algorithm_error(self, error_msg: str):
        self.algorithm_error.emit(error_msg)
