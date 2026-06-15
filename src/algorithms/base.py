"""算法基类 —— 所有算法的抽象基类"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from PyQt6.QtGui import QColor

from src.core.graph_model import GraphModel
from src.core.step_recorder import StepRecorder, AlgorithmStep, AlgorithmResult
from src.utils.constants import VERTEX_DEFAULT_FILL, EDGE_DEFAULT_COLOR


class AlgorithmBase(ABC):
    """所有图论算法的抽象基类

    子类只需实现 run() 方法，通过 self.record_step() 记录步骤。
    """

    def __init__(self, graph: GraphModel, step_recorder: StepRecorder):
        self.graph = graph
        self.recorder = step_recorder
        self._step_count = 0

    @abstractmethod
    def run(self, **params) -> AlgorithmResult:
        """执行算法，返回结果"""
        pass

    def record_step(self, description: str, **kwargs) -> None:
        """记录一个算法步骤"""
        self._step_count += 1
        step = AlgorithmStep(
            step_index=self._step_count,
            description=description,
            **kwargs
        )
        self.recorder.record(step)

    def reset_colors(self) -> None:
        """重置图中所有元素的颜色为默认"""
        self.graph.reset_all_colors()

    def make_result(self, success: bool, message: str = "",
                    result_data: dict = None) -> AlgorithmResult:
        """构建算法结果"""
        return AlgorithmResult(
            algorithm_name=self.name(),
            success=success,
            message=message,
            steps=self.recorder.get_all_steps(),
            result_data=result_data or {},
            complexity=self.complexity(),
            space_complexity=self.space_complexity(),
            theorem_references=self.theorem_references(),
        )

    # ========== 静态元数据（子类需重写） ==========

    @staticmethod
    @abstractmethod
    def name() -> str:
        """中文名称"""
        pass

    @staticmethod
    @abstractmethod
    def name_en() -> str:
        """英文标识"""
        pass

    @staticmethod
    @abstractmethod
    def description() -> str:
        """算法描述"""
        pass

    @staticmethod
    @abstractmethod
    def complexity() -> str:
        """时间复杂度"""
        pass

    @staticmethod
    def space_complexity() -> str:
        return "O(V)"

    @staticmethod
    @abstractmethod
    def category() -> str:
        """算法分类"""
        pass

    @staticmethod
    def chapter() -> int:
        """对应知识文档章节"""
        return 1

    @staticmethod
    def requires_directed() -> bool:
        return False

    @staticmethod
    def requires_weighted() -> bool:
        return False

    @staticmethod
    def requires_source() -> bool:
        return False

    @staticmethod
    def requires_target() -> bool:
        return False

    @staticmethod
    def theorem_references() -> List[str]:
        return []
