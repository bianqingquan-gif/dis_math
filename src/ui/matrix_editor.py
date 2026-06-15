"""矩阵编辑器"""
from typing import List, Optional
import math
import numpy as np

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget,
    QTableWidgetItem, QPushButton, QComboBox, QLabel,
    QHeaderView, QToolBar, QMessageBox, QTabWidget, QAbstractItemView
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont

from src.core.graph_model import GraphModel
from src.utils.constants import MatrixType


class MatrixEditor(QWidget):
    """矩阵编辑器面板"""

    matrix_changed = pyqtSignal(np.ndarray)
    vertex_added = pyqtSignal(str)
    vertex_removed = pyqtSignal(str)

    def __init__(self, graph_model: GraphModel, parent=None):
        super().__init__(parent)
        self._model = graph_model
        self._current_type = MatrixType.ADJACENCY
        self._updating = False  # 防止循环更新

        self._setup_ui()
        if graph_model:
            graph_model.graph_changed.connect(self._on_graph_changed)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        # 标题
        title = QLabel("📐 矩阵编辑器")
        title.setStyleSheet("font-size:14px;font-weight:bold;color:#1A5BA8;padding:4px;")
        layout.addWidget(title)

        # 同步指示器
        sync_layout = QHBoxLayout()
        self._sync_label = QLabel("🔄 与画布同步中")
        self._sync_label.setStyleSheet("color:#64748B;font-size:11px;")
        sync_layout.addWidget(self._sync_label)
        sync_layout.addStretch()
        layout.addLayout(sync_layout)

        # 类型选择
        type_layout = QHBoxLayout()
        type_layout.addWidget(QLabel("类型:"))
        self._type_combo = QComboBox()
        for mtype in MatrixType:
            self._type_combo.addItem(mtype.value, mtype)
        self._type_combo.currentIndexChanged.connect(self._on_type_changed)
        type_layout.addWidget(self._type_combo)
        type_layout.addStretch()
        layout.addLayout(type_layout)

        # 工具栏
        toolbar = QHBoxLayout()
        btn_add = QPushButton("+ 添加顶点")
        btn_add.setToolTip("添加一行一列")
        btn_add.clicked.connect(self._add_vertex)
        btn_del = QPushButton("✕ 删除顶点")
        btn_del.setToolTip("删除当前选中的行/列")
        btn_del.clicked.connect(self._delete_vertex)
        btn_apply = QPushButton("✅ 应用到图")
        btn_apply.setObjectName("btnPrimary")
        btn_apply.setToolTip("将矩阵写入画布")
        btn_apply.clicked.connect(self._apply_to_graph)
        btn_refresh = QPushButton("🔄 刷新")
        btn_refresh.setToolTip("从画布重新读取")
        btn_refresh.clicked.connect(self._refresh)
        toolbar.addWidget(btn_add)
        toolbar.addWidget(btn_del)
        toolbar.addWidget(btn_apply)
        toolbar.addWidget(btn_refresh)
        toolbar.addStretch()
        layout.addLayout(toolbar)

        # 表格
        self._table = QTableWidget()
        self._table.setAlternatingRowColors(True)
        self._table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch)
        self._table.verticalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch)
        self._table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection)
        layout.addWidget(self._table)

        # 状态标签
        self._status_label = QLabel("顶点: 0  边: 0")
        layout.addWidget(self._status_label)

        self._refresh()

    def _on_type_changed(self, index):
        self._current_type = self._type_combo.currentData()
        self._refresh()

    def _on_graph_changed(self):
        if not self._updating:
            self._refresh()

    def _refresh(self):
        """从图模型重新计算并显示矩阵"""
        if not self._model or self._model.vertex_count() == 0:
            self._table.setRowCount(0)
            self._table.setColumnCount(0)
            self._status_label.setText("顶点: 0  边: 0")
            return

        vertices = self._model.get_vertex_ids()
        n = len(vertices)

        # 计算矩阵
        matrix = self._compute_matrix()
        if matrix is None:
            return

        self._table.setRowCount(n)
        self._table.setColumnCount(n)

        labels = [self._model.get_vertex(v).label for v in vertices]
        self._table.setHorizontalHeaderLabels(labels)
        self._table.setVerticalHeaderLabels(labels)

        self._updating = True
        for i in range(n):
            for j in range(n):
                val = matrix[i][j]
                if self._current_type == MatrixType.WEIGHT and val == float('inf'):
                    text = "∞"
                elif isinstance(val, float) and val == int(val):
                    text = str(int(val))
                elif isinstance(val, float):
                    text = f"{val:.1f}"
                else:
                    text = str(val)

                item = QTableWidgetItem(text)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

                # 对角线灰色
                if i == j:
                    item.setBackground(QColor("#F0F0F0"))

                self._table.setItem(i, j, item)

        self._updating = False
        self._status_label.setText(
            f"顶点: {n}  边: {self._model.edge_count()}  "
            f"类型: {self._current_type.value}")

    def _compute_matrix(self) -> Optional[np.ndarray]:
        """根据当前类型计算矩阵"""
        vertices = self._model.get_vertex_ids()
        n = len(vertices)
        idx = {v: i for i, v in enumerate(vertices)}

        if self._current_type == MatrixType.ADJACENCY:
            m = np.zeros((n, n))
            for e in self._model.get_all_edges():
                i, j = idx[e.source], idx[e.target]
                m[i][j] = 1
                if not e.directed:
                    m[j][i] = 1
            return m

        elif self._current_type == MatrixType.WEIGHT:
            m = np.full((n, n), float('inf'))
            for i in range(n):
                m[i][i] = 0
            for e in self._model.get_all_edges():
                i, j = idx[e.source], idx[e.target]
                m[i][j] = e.weight
                if not e.directed:
                    m[j][i] = e.weight
            return m

        elif self._current_type == MatrixType.LAPLACIAN:
            m = np.zeros((n, n))
            for i, v in enumerate(vertices):
                m[i][i] = self._model.get_degree(v)
            for e in self._model.get_all_edges():
                i, j = idx[e.source], idx[e.target]
                m[i][j] = -1
                if not e.directed:
                    m[j][i] = -1
            return m

        return np.zeros((n, n))

    def _add_vertex(self):
        if self._model:
            vid = self._model.add_vertex()
            self.vertex_added.emit(vid)
            self._refresh()

    def _delete_vertex(self):
        row = self._table.currentRow()
        if row < 0:
            QMessageBox.information(self, "提示", "请先选择要删除的顶点（点击行头）")
            return
        vertices = self._model.get_vertex_ids()
        if row < len(vertices):
            self.vertex_removed.emit(vertices[row])
            self._model.remove_vertex(vertices[row])
            self._refresh()

    def _apply_to_graph(self):
        """将矩阵内容应用到图模型"""
        if not self._model:
            return

        n = self._table.rowCount()
        if n == 0:
            return

        self._updating = True
        self._model.clear()

        vertices = self._model.get_vertex_ids()
        # 如果矩阵行数变化，重建
        current_n = len(vertices)

        # 先添加顶点
        new_vertices = []
        for i in range(n):
            label = self._table.verticalHeaderItem(i)
            label_text = label.text() if label else str(i)
            angle = 2 * math.pi * i / max(1, n)
            radius = max(160, 38 * n)
            x = 600 + radius * math.cos(angle)
            y = 420 + radius * math.sin(angle)
            vid = self._model.add_vertex(x=x, y=y, label=label_text)
            new_vertices.append(vid)

        # 再添加边
        for i in range(n):
            for j in range(n):
                item = self._table.item(i, j)
                if item and item.text() not in ("0", "", "∞"):
                    try:
                        val = float(item.text())
                    except ValueError:
                        val = 1.0
                    if val != 0:
                        self._model.add_edge(new_vertices[i], new_vertices[j],
                                           weight=val)

        self._updating = False
        self._refresh()

    def set_matrix_type(self, mtype: MatrixType):
        idx = self._type_combo.findData(mtype)
        if idx >= 0:
            self._type_combo.setCurrentIndex(idx)
