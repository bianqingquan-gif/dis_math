"""动画引擎 —— 算法步骤 → 视觉动画的转换与执行"""
from typing import List, Optional, Dict, Any
from dataclasses import dataclass

from PyQt6.QtCore import (
    QObject, QTimer, pyqtSignal, QEasingCurve, pyqtSlot, Qt
)
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QWidget

from src.core.step_recorder import AlgorithmStep, AlgorithmResult
from src.ui.graph_canvas import GraphCanvas
from src.ui.matrix_editor import MatrixEditor


@dataclass
class AnimationCommand:
    """单条动画指令"""
    type: str
    target: Any = None
    color: QColor = None
    duration_ms: int = 500
    text: str = ""


class StepToAnimationConverter:
    """AlgorithmStep → 动画指令序列"""

    def __init__(self, canvas: GraphCanvas):
        self.canvas = canvas

    def convert_step(self,
                     prev_step: Optional[AlgorithmStep],
                     current_step: AlgorithmStep
                     ) -> List[AnimationCommand]:
        commands = []

        # 重置
        if prev_step is None or current_step.step_index == 1:
            commands.append(AnimationCommand('reset_all'))

        # 顶点颜色
        for vid, color_str in current_step.vertex_colors.items():
            if prev_step is None or \
               prev_step.vertex_colors.get(vid) != color_str:
                commands.append(AnimationCommand(
                    'color_vertex', vid,
                    QColor(color_str), duration_ms=400
                ))

        # 边颜色
        for edge_key, color_str in current_step.edge_colors.items():
            if prev_step is None or \
               prev_step.edge_colors.get(edge_key) != color_str:
                parts = edge_key.split(',')
                if len(parts) == 2:
                    commands.append(AnimationCommand(
                        'color_edge', (parts[0], parts[1]),
                        QColor(color_str), duration_ms=400
                    ))

        # 高亮顶点
        for vid in current_step.highlighted_vertices:
            commands.append(AnimationCommand(
                'pulse_vertex', vid,
                duration_ms=current_step.duration_ms or 500
            ))

        # 高亮边
        for u, v in current_step.highlighted_edges:
            commands.append(AnimationCommand(
                'highlight_edge', (u, v),
                QColor("#FFD700"), duration_ms=500
            ))

        # 边样式覆盖
        for edge_key, style in current_step.edge_styles.items():
            parts = edge_key.split(',')
            if len(parts) == 2:
                commands.append(AnimationCommand(
                    'style_edge', (parts[0], parts[1], style)
                ))

        # 边标签
        for edge_key, label in current_step.edge_labels_extra.items():
            parts = edge_key.split(',')
            if len(parts) == 2:
                commands.append(AnimationCommand(
                    'label_edge', (parts[0], parts[1], label)
                ))

        # 额外标签
        for vid, label in current_step.vertex_labels_extra.items():
            commands.append(AnimationCommand(
                'label_vertex', (vid, label)
            ))

        # 常见算法快照自动转为顶点标签，增强 DFS/BFS/最短路演示可读性。
        snapshot = current_step.data_snapshot or {}
        if "dist" in snapshot and isinstance(snapshot["dist"], dict):
            for vid, value in snapshot["dist"].items():
                if vid not in current_step.vertex_labels_extra:
                    label = "∞" if value == float('inf') else str(value)
                    commands.append(AnimationCommand('label_vertex', (vid, label)))
        if "discovery_time" in snapshot and isinstance(snapshot["discovery_time"], dict):
            for vid, value in snapshot["discovery_time"].items():
                if vid not in current_step.vertex_labels_extra:
                    commands.append(AnimationCommand('label_vertex', (vid, f"d={value}")))

        if current_step.pause_after:
            commands.append(AnimationCommand('focus_step'))

        # 消息
        commands.append(AnimationCommand(
            'show_message',
            text=current_step.description,
            duration_ms=current_step.duration_ms or 800
        ))

        return commands


class AnimationEngine(QObject):
    """动画引擎核心"""

    animation_started = pyqtSignal(int)
    animation_step = pyqtSignal(int, str)
    animation_finished = pyqtSignal()
    animation_paused = pyqtSignal()
    animation_resumed = pyqtSignal()
    animation_error = pyqtSignal(str)

    def __init__(self, canvas: GraphCanvas,
                 matrix_editor: Optional[MatrixEditor] = None,
                 parent=None):
        super().__init__(parent)
        self.canvas = canvas
        self.matrix_editor = matrix_editor
        self._converter = StepToAnimationConverter(canvas)

        self._steps: List[AlgorithmStep] = []
        self._current_idx: int = -1
        self._total_steps: int = 0
        self._speed: float = 1.0
        self._is_playing: bool = False
        self._is_paused: bool = False
        self._timer: QTimer = QTimer(self)
        self._timer.timeout.connect(self._execute_next_step)

    def load_result(self, result: AlgorithmResult):
        """从算法结果加载步骤"""
        self._steps = result.steps
        self._total_steps = len(self._steps)
        self._current_idx = -1
        self._is_playing = False
        self._is_paused = False
        self._timer.stop()
        self.animation_started.emit(self._total_steps)

    def set_speed(self, multiplier: float):
        self._speed = multiplier

    def play(self):
        if self._total_steps == 0:
            return
        if self._is_paused:
            self.resume()
            return

        self._current_idx = 0
        self._is_playing = True
        self._is_paused = False
        self._execute_current_step()
        self._schedule_next()

    def pause(self):
        self._is_paused = True
        self._timer.stop()
        self.animation_paused.emit()

    def resume(self):
        if not self._is_paused:
            return
        self._is_paused = False
        self._schedule_next()
        self.animation_resumed.emit()

    def stop(self):
        self._is_playing = False
        self._is_paused = False
        self._timer.stop()
        self.canvas.reset_highlights()
        self.animation_finished.emit()

    def step_forward(self):
        if self._current_idx + 1 < self._total_steps:
            self._current_idx += 1
            self._execute_current_step()

    def step_backward(self):
        if self._current_idx > 0:
            self._current_idx -= 1
            # 回溯：从第 1 步累计重放到目标步，避免颜色/标签残留
            self._render_to_step(self._current_idx)
            self.animation_step.emit(
                self._current_idx,
                self._steps[self._current_idx].description
            )

    def goto_step(self, index: int):
        if 0 <= index < self._total_steps:
            self._current_idx = index
            self._render_to_step(index)
            self.animation_step.emit(index, self._steps[index].description)

    def get_current_step_index(self) -> int:
        return self._current_idx

    def get_total_steps(self) -> int:
        return self._total_steps

    def is_playing(self) -> bool:
        return self._is_playing and not self._is_paused

    def is_paused(self) -> bool:
        return self._is_paused

    def _schedule_next(self):
        if self._current_idx >= 0 and self._current_idx < self._total_steps:
            step = self._steps[self._current_idx]
            delay = int(step.duration_ms / self._speed)
            self._timer.start(max(delay, 100))
        else:
            self._timer.stop()

    def _execute_next_step(self):
        if self._is_paused:
            return
        self._current_idx += 1
        if self._current_idx >= self._total_steps:
            self._is_playing = False
            self._timer.stop()
            self.animation_finished.emit()
            return
        self._execute_current_step()
        self._schedule_next()

    def _execute_current_step(self):
        if self._current_idx < 0 or self._current_idx >= self._total_steps:
            return

        step = self._steps[self._current_idx]
        prev = self._steps[self._current_idx - 1] if self._current_idx > 0 else None

        commands = self._converter.convert_step(prev, step)
        self._dispatch_commands(commands)

        self.animation_step.emit(self._current_idx, step.description)

    def _render_to_step(self, index: int):
        """准确渲染到指定步骤，用于进度条跳转和单步回退。"""
        if index < 0 or index >= self._total_steps:
            return
        self.canvas.reset_highlights()
        prev = None
        for i in range(index + 1):
            step = self._steps[i]
            commands = self._converter.convert_step(prev, step)
            self._dispatch_commands(commands)
            prev = step

    def _dispatch_commands(self, commands: List[AnimationCommand]):
        for cmd in commands:
            try:
                if cmd.type == 'reset_all':
                    self.canvas.reset_highlights()
                elif cmd.type == 'color_vertex':
                    self.canvas.highlight_vertex(
                        cmd.target, cmd.color, cmd.duration_ms)
                elif cmd.type == 'color_edge':
                    self.canvas.highlight_edge(
                        cmd.target[0], cmd.target[1],
                        cmd.color, cmd.duration_ms)
                elif cmd.type == 'pulse_vertex':
                    self.canvas.pulse_vertex(cmd.target, cmd.duration_ms)
                elif cmd.type == 'highlight_edge':
                    self.canvas.highlight_edge(
                        cmd.target[0], cmd.target[1],
                        cmd.color or QColor("#FFD700"), cmd.duration_ms)
                elif cmd.type == 'label_vertex':
                    vid, label = cmd.target
                    self.canvas.set_vertex_extra_label(vid, label)
                elif cmd.type == 'label_edge':
                    u, v, label = cmd.target
                    self.canvas.set_edge_extra_label(u, v, label)
                elif cmd.type == 'style_edge':
                    u, v, style = cmd.target
                    self.canvas.set_edge_style(u, v, style)
                elif cmd.type == 'focus_step':
                    self.canvas.viewport().update()
                elif cmd.type == 'show_message':
                    pass  # 消息由 PlaybackController 显示
                elif cmd.type == 'clear_labels':
                    self.canvas.clear_extra_labels()
            except Exception as exc:
                self.animation_error.emit(f"动画命令执行失败: {cmd.type}: {exc}")


class PlaybackController(QWidget):
    """回放控制器"""

    play_clicked = pyqtSignal()
    pause_clicked = pyqtSignal()
    stop_clicked = pyqtSignal()
    step_forward_clicked = pyqtSignal()
    step_backward_clicked = pyqtSignal()
    goto_step_clicked = pyqtSignal(int)
    speed_changed = pyqtSignal(float)

    def __init__(self, animation_engine: AnimationEngine, parent=None):
        super().__init__(parent)
        self._engine = animation_engine
        self._total_steps = 0
        self._current_step = -1

        self._setup_ui()

        # 连接动画引擎信号
        animation_engine.animation_started.connect(self._on_started)
        animation_engine.animation_step.connect(self._on_step)
        animation_engine.animation_finished.connect(self._on_finished)
        animation_engine.animation_paused.connect(self._on_paused)
        animation_engine.animation_resumed.connect(self._on_resumed)

    def _setup_ui(self):
        from PyQt6.QtWidgets import (
            QHBoxLayout, QPushButton, QSlider, QLabel, QComboBox
        )
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(8)

        # 控制按钮样式
        btn_style = """
            QPushButton {
                background-color: #FFFFFF;
                border: 1.5px solid #D1D9E0;
                border-radius: 8px;
                padding: 6px 12px;
                font-size: 16px;
                min-width: 38px;
                min-height: 34px;
            }
            QPushButton:hover {
                background-color: #E8F0FE;
                border-color: #1A5BA8;
            }
        """

        self._btn_stop = QPushButton("⏹")
        self._btn_stop.setToolTip("停止 (Esc)")
        self._btn_stop.setStyleSheet(btn_style)
        self._btn_stop.clicked.connect(self.stop_clicked)
        layout.addWidget(self._btn_stop)

        self._btn_back = QPushButton("⏮")
        self._btn_back.setToolTip("上一步 (←)")
        self._btn_back.setStyleSheet(btn_style)
        self._btn_back.clicked.connect(self.step_backward_clicked)
        layout.addWidget(self._btn_back)

        self._btn_play = QPushButton("▶")
        self._btn_play.setToolTip("播放/暂停 (Space)")
        self._btn_play.setStyleSheet(btn_style.replace(
            "#FFFFFF", "#1A5BA8").replace("#D1D9E0", "#1A5BA8") +
            "color: white; font-size: 18px;"
        )
        self._btn_play.clicked.connect(self._on_play_pause)
        layout.addWidget(self._btn_play)

        self._btn_forward = QPushButton("⏭")
        self._btn_forward.setToolTip("下一步 (→)")
        self._btn_forward.setStyleSheet(btn_style)
        self._btn_forward.clicked.connect(self.step_forward_clicked)
        layout.addWidget(self._btn_forward)

        # 进度条
        self._progress = QSlider(Qt.Orientation.Horizontal)
        self._progress.setMinimum(0)
        self._progress.setMaximum(0)
        self._progress.sliderMoved.connect(self._on_slider_moved)
        layout.addWidget(self._progress, 1)

        # 步骤标签
        self._step_label = QLabel("0 / 0")
        self._step_label.setStyleSheet(
            "font-size:13px; font-weight:bold; color:#1A5BA8; "
            "padding: 0 4px; min-width: 64px;"
        )
        self._step_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._step_label)

        # 速度选择
        self._speed_combo = QComboBox()
        self._speed_combo.addItems(["0.25x", "0.5x", "1.0x", "1.5x", "2.0x", "3.0x", "4.0x"])
        self._speed_combo.setCurrentIndex(2)
        self._speed_combo.currentTextChanged.connect(self._on_speed_changed)
        self._speed_combo.setFixedWidth(72)
        layout.addWidget(self._speed_combo)

        # 步骤描述
        self._desc_label = QLabel("")
        self._desc_label.setWordWrap(True)
        self._desc_label.setStyleSheet(
            "color:#475569; font-size:12.5px; padding-left:8px;"
        )
        layout.addWidget(self._desc_label, 2)

    def _on_play_pause(self):
        if self._engine.is_playing():
            self.pause_clicked.emit()
        elif self._engine.is_paused():
            self.play_clicked.emit()  # resume
        else:
            self.play_clicked.emit()

    def _on_started(self, total: int):
        self._total_steps = total
        self._progress.setMaximum(total - 1 if total > 0 else 0)
        self._progress.setValue(0)
        self._btn_play.setText("⏸")
        self._update_label()

    def _on_step(self, index: int, description: str):
        self._current_step = index
        self._progress.setValue(index)
        self._desc_label.setText(description)
        self._update_label()

    def _on_finished(self):
        self._btn_play.setText("▶")
        self._progress.setValue(0)
        self._current_step = -1
        self._update_label()

    def _on_paused(self):
        self._btn_play.setText("▶")

    def _on_resumed(self):
        self._btn_play.setText("⏸")

    def _on_slider_moved(self, value: int):
        self.goto_step_clicked.emit(value)

    def _on_speed_changed(self, text: str):
        speed = float(text.replace('x', ''))
        self.speed_changed.emit(speed)

    def _update_label(self):
        self._step_label.setText(f"{max(0, self._current_step+1)} / {self._total_steps}")
