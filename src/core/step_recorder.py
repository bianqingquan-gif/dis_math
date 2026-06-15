"""步骤记录器 —— 记录算法执行的每一步"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Any, Optional

from PyQt6.QtCore import QObject, pyqtSignal


@dataclass
class AlgorithmStep:
    """算法执行的单步描述"""
    step_index: int
    description: str
    description_detail: str = ""

    # 视觉高亮
    highlighted_vertices: List[str] = field(default_factory=list)
    highlighted_edges: List[Tuple[str, str]] = field(default_factory=list)

    # 颜色映射
    vertex_colors: Dict[str, str] = field(default_factory=dict)
    edge_colors: Dict[str, str] = field(default_factory=dict)
    vertex_halo: List[str] = field(default_factory=list)

    # 标签覆盖
    vertex_labels_extra: Dict[str, str] = field(default_factory=dict)
    edge_labels_extra: Dict[str, str] = field(default_factory=dict)

    # 边样式覆盖
    edge_styles: Dict[str, int] = field(default_factory=dict)

    # 算法内部状态快照
    data_snapshot: Dict[str, Any] = field(default_factory=dict)

    # 关联定理
    theorem_ref: str = ""

    # 动画参数
    duration_ms: int = 800
    pause_after: bool = False

    def to_dict(self) -> dict:
        return {
            "step_index": self.step_index,
            "description": self.description,
            "description_detail": self.description_detail,
            "highlighted_vertices": self.highlighted_vertices,
            "highlighted_edges": [list(e) for e in self.highlighted_edges],
            "vertex_colors": self.vertex_colors,
            "edge_colors": self.edge_colors,
            "vertex_halo": self.vertex_halo,
            "vertex_labels_extra": self.vertex_labels_extra,
            "edge_labels_extra": self.edge_labels_extra,
            "edge_styles": self.edge_styles,
            "data_snapshot": self.data_snapshot,
            "theorem_ref": self.theorem_ref,
            "duration_ms": self.duration_ms,
            "pause_after": self.pause_after,
        }


@dataclass
class AlgorithmResult:
    """算法执行完整结果"""
    algorithm_name: str
    success: bool
    message: str = ""
    steps: List[AlgorithmStep] = field(default_factory=list)
    result_data: Dict[str, Any] = field(default_factory=dict)
    complexity: str = ""
    space_complexity: str = ""
    theorem_references: List[str] = field(default_factory=list)
    execution_time_ms: float = 0.0


class StepRecorder(QObject):
    """算法步骤记录器"""

    step_added = pyqtSignal(int)
    current_changed = pyqtSignal(int)
    recording_started = pyqtSignal(str)
    recording_finished = pyqtSignal()

    def __init__(self):
        super().__init__()
        self._steps: List[AlgorithmStep] = []
        self._current_idx: int = -1
        self._is_recording: bool = False
        self._algorithm_name: str = ""

    def start_recording(self, algorithm_name: str) -> None:
        self._steps.clear()
        self._current_idx = -1
        self._is_recording = True
        self._algorithm_name = algorithm_name
        self.recording_started.emit(algorithm_name)

    def record(self, step: AlgorithmStep) -> None:
        if not self._is_recording:
            return
        self._steps.append(step)
        self.step_added.emit(len(self._steps) - 1)

    def finish_recording(self) -> List[AlgorithmStep]:
        self._is_recording = False
        self.recording_finished.emit()
        return self._steps

    def step_count(self) -> int:
        return len(self._steps)

    def get_current_step(self) -> Optional[AlgorithmStep]:
        if 0 <= self._current_idx < len(self._steps):
            return self._steps[self._current_idx]
        return None

    def goto_step(self, index: int) -> Optional[AlgorithmStep]:
        if 0 <= index < len(self._steps):
            self._current_idx = index
            self.current_changed.emit(index)
            return self._steps[index]
        return None

    def next_step(self) -> Optional[AlgorithmStep]:
        if self._current_idx + 1 < len(self._steps):
            self._current_idx += 1
            self.current_changed.emit(self._current_idx)
            return self._steps[self._current_idx]
        return None

    def prev_step(self) -> Optional[AlgorithmStep]:
        if self._current_idx - 1 >= 0:
            self._current_idx -= 1
            self.current_changed.emit(self._current_idx)
            return self._steps[self._current_idx]
        return None

    def reset(self) -> None:
        self._current_idx = -1
        self.current_changed.emit(-1)

    def get_all_steps(self) -> List[AlgorithmStep]:
        return list(self._steps)

    def export_all_steps(self) -> List[dict]:
        return [s.to_dict() for s in self._steps]
