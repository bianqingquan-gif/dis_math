"""主窗口 —— GraphLab Edu 图论教学平台"""
from typing import Optional
import os
import json
from collections import OrderedDict

from PyQt6.QtWidgets import (
    QMainWindow, QDockWidget, QStackedWidget, QSplitter,
    QToolBar, QStatusBar, QLabel, QMenuBar, QMenu,
    QMessageBox, QFileDialog, QDialog, QVBoxLayout,
    QDialogButtonBox, QFormLayout, QComboBox, QCheckBox,
    QScrollArea, QFrame, QWidget, QSizePolicy,
    QPushButton, QHBoxLayout, QSpacerItem,
    QTreeWidget, QTreeWidgetItem, QApplication, QInputDialog,
    QTabWidget, QTextBrowser
)
from PyQt6.QtCore import Qt, QSize, QPointF, QRectF, QTimer, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QAction, QActionGroup, QKeySequence, QIcon, QFont, QPixmap, QPainter, QColor, QImage

from src.core.graph_model import GraphModel
from src.core.step_recorder import StepRecorder, AlgorithmResult
from src.core.algorithm_engine import AlgorithmEngine
from src.core.graph_property import GraphProperty
from src.ui.graph_canvas import GraphCanvas
from src.ui.matrix_editor import MatrixEditor
from src.ui.auto_layout import LayoutEngine
from src.ui.data_io import DataIO
from src.ui.template_library import TemplateLibrary
from src.ui.welcome_carousel import WelcomeCarousel
from src.animation.animation_engine import AnimationEngine, PlaybackController
from src.animation.tutorial_manager import TutorialManager, TutorialMode
from src.animation.quiz_system import QuizSystem
from src.utils.constants import (
    EditMode, LayoutType, MatrixType, APP_NAME, APP_VERSION,
    SPEED_MULTIPLIERS
)
from src.utils.config import AppConfig
from src.utils.paths import resource_path


class AlgorithmConfigDialog(QDialog):
    """算法参数配置对话框"""

    def __init__(self, algo_info: dict, graph_model: GraphModel, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"配置参数 - {algo_info.get('name', '')}")
        self._params = {}

        layout = QVBoxLayout(self)
        form = QFormLayout()

        if algo_info.get('requires_source'):
            combo = QComboBox()
            for v in graph_model.get_all_vertices():
                combo.addItem(v.label, v.id)
            form.addRow("源点:", combo)
            self._source_combo = combo
        else:
            self._source_combo = None

        if algo_info.get('requires_target'):
            combo = QComboBox()
            for v in graph_model.get_all_vertices():
                combo.addItem(v.label, v.id)
            form.addRow("汇点:", combo)
            self._target_combo = combo
        else:
            self._target_combo = None

        cb_auto = QCheckBox("自动播放动画")
        cb_auto.setChecked(True)
        form.addRow(cb_auto)
        self._auto_play = cb_auto

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_params(self) -> dict:
        params = {}
        if self._source_combo:
            params['source'] = self._source_combo.currentData()
        if self._target_combo:
            params['target'] = self._target_combo.currentData()
        params['auto_play'] = self._auto_play.isChecked()
        return params


class AlgorithmPanel(QWidget):
    """算法选择面板"""

    algorithm_selected = pyqtSignal(str, dict)

    def __init__(self, engine: AlgorithmEngine, parent=None):
        super().__init__(parent)
        self._engine = engine
        self.setMinimumWidth(240)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 8, 6, 8)

        # 标题
        title = QLabel("📐 图论算法")
        title.setStyleSheet("font-size:14px;font-weight:bold;color:#1A5BA8;padding:4px;")
        layout.addWidget(title)

        # 搜索框
        from PyQt6.QtWidgets import QLineEdit
        self._search = QLineEdit()
        self._search.setPlaceholderText("🔍 搜索算法...")
        self._search.textChanged.connect(self._filter)
        layout.addWidget(self._search)

        self._tree = QTreeWidget()
        self._tree.setHeaderHidden(True)
        self._tree.setIndentation(16)
        self._tree.setAnimated(True)
        self._tree.itemDoubleClicked.connect(self._on_item_double_clicked)
        layout.addWidget(self._tree)

        self._all_items = []  # 存储所有项用于搜索过滤
        self._populate()

    def _populate(self):
        self._tree.clear()
        self._all_items = []
        categories = self._engine.get_algorithms_by_category()

        # 分类图标映射
        cat_icons = {
            "遍历": "🔍", "最短路径": "🛣️", "最小生成树": "🌲",
            "拓扑排序": "📊", "欧拉与哈密顿": "🔄", "图着色": "🎨",
            "匹配理论": "🤝", "网络流": "🌊", "连通性": "🔗",
            "谱方法": "📈",
        }

        for category, algos in categories.items():
            icon = cat_icons.get(category, "📌")
            cat_item = QTreeWidgetItem(self._tree, [f"{icon}  {category}"])
            cat_item.setFlags(cat_item.flags() | Qt.ItemFlag.ItemIsEnabled)
            font = QFont()
            font.setBold(True)
            font.setPointSize(11)
            cat_item.setFont(0, font)
            cat_item.setForeground(0, QColor("#1A5BA8"))
            cat_item.setExpanded(True)

            for algo in algos:
                item = QTreeWidgetItem(cat_item)
                item.setText(0, f"  {algo['name']}")
                tooltip = f"{algo['description']}\n复杂度: {algo['complexity']}"
                if algo.get('requires_source'):
                    tooltip += "\n需要: 源点"
                if algo.get('requires_target'):
                    tooltip += "\n需要: 汇点"
                item.setToolTip(0, tooltip)
                item.setData(0, Qt.ItemDataRole.UserRole, algo)
                self._all_items.append((item, category, algo['name']))

    def _filter(self, text: str):
        """搜索过滤"""
        for i in range(self._tree.topLevelItemCount()):
            cat = self._tree.topLevelItem(i)
            has_visible = False
            for j in range(cat.childCount()):
                child = cat.child(j)
                algo = child.data(0, Qt.ItemDataRole.UserRole)
                match = (not text or 
                        text.lower() in algo.get('name','').lower() or
                        text.lower() in algo.get('description','').lower() or
                        text.lower() in algo.get('category','').lower())
                child.setHidden(not match)
                if match:
                    has_visible = True
            cat.setHidden(not has_visible)

    def _on_item_double_clicked(self, item: QTreeWidgetItem, column: int):
        algo = item.data(0, Qt.ItemDataRole.UserRole)
        if algo:
            self.algorithm_selected.emit(algo['name_en'], {})


class PropertyPanel(QWidget):
    """图性质面板 — 卡片式布局"""

    def __init__(self, graph_model: GraphModel, parent=None):
        super().__init__(parent)
        self._model = graph_model
        self.setMinimumWidth(220)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 8, 6, 8)

        title = QLabel("📊 图性质")
        title.setStyleSheet("font-size:14px;font-weight:bold;color:#1A5BA8;padding:4px;")
        layout.addWidget(title)

        self._label = QLabel("在图上方绘制或\n从模板加载图")
        self._label.setWordWrap(True)
        self._label.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._label.setStyleSheet("""
            QLabel {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 8px;
                padding: 12px;
                font-size: 12.5px;
                line-height: 1.6;
            }
        """)

        scroll = QScrollArea()
        scroll.setWidget(self._label)
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; }")
        layout.addWidget(scroll, 1)

        btn = QPushButton("🔄 刷新性质")
        btn.clicked.connect(self.refresh)
        btn.setStyleSheet("""
            QPushButton {
                background-color: #1A5BA8; color: white;
                border: none; border-radius: 6px;
                padding: 8px; font-weight: bold;
            }
            QPushButton:hover { background-color: #2563EB; }
        """)
        layout.addWidget(btn)

    @pyqtSlot()
    def refresh(self):
        if not self._model or self._model.vertex_count() == 0:
            self._label.setText("<div style='color:#94A3B8;text-align:center;padding:20px;'>"
                               "📭<br>图为空<br><small>在画布上拖拽创建图</small></div>")
            return

        n = self._model.vertex_count()
        m = self._model.edge_count()
        is_connected = GraphProperty.is_connected(self._model)
        is_bip, (l, r) = GraphProperty.is_bipartite(self._model)
        is_tree = GraphProperty.is_tree(self._model)
        is_complete = GraphProperty.is_complete(self._model)
        regular = GraphProperty.is_regular(self._model)
        is_planar = GraphProperty.is_planar(self._model)
        has_euler, euler_reason = GraphProperty.has_eulerian_circuit(self._model)
        has_euler_trail, trail_reason = GraphProperty.has_eulerian_trail(self._model)
        deg_seq = GraphProperty.degree_sequence(self._model)

        check = '<span style="color:#059669;">✓</span>'
        cross = '<span style="color:#DC2626;">✗</span>'

        text = f"""<div style='font-size:12px;line-height:1.8;'>
<b style='color:#1A5BA8;'>📋 基本信息</b><br>
|V| = {n} &nbsp; |E| = {m}<br>
{self._model.directed and '有向图' or '无向图'}
{' · 加权' if self._model.weighted else ''}<br><br>
<b style='color:#1A5BA8;'>🔗 连通性</b><br>
连通: {check if is_connected else cross}<br><br>
<b style='color:#1A5BA8;'>📐 度</b><br>
Δ = {max(deg_seq) if deg_seq else 0} &nbsp; δ = {min(deg_seq) if deg_seq else 0}<br>
度序列: {str(deg_seq)[:40]}<br><br>
<b style='color:#1A5BA8;'>⭐ 特殊性质</b><br>
树: {check if is_tree else cross}
&nbsp; 完全图: {check if is_complete else cross}<br>
正则: {f'{regular}-正则' if regular else cross}<br>
二分图: {check if is_bip else cross}<br>
平面图: {check if is_planar else cross}<br><br>
<b style='color:#1A5BA8;'>🔄 欧拉</b><br>
欧拉回路: {check if has_euler else cross}<br>
欧拉迹: {check if has_euler_trail else cross}<br>
</div>"""
        self._label.setText(text)


class MainWindow(QMainWindow):
    """GraphLab Edu 主窗口 — 曲阜师范大学 · 离散数学图论教学平台"""

    # 校徽路径（用户可替换为实际校徽图片）
    LOGO_PATH = resource_path("icons", "school_logo.png")
    APP_ICON_PATH = resource_path("icons", "app_icon.ico")

    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION} — 曲阜师范大学")
        self.setMinimumSize(1400, 900)
        if os.path.exists(self.APP_ICON_PATH):
            self.setWindowIcon(QIcon(self.APP_ICON_PATH))

        self._config = AppConfig()

        # ── 编辑模式快捷键映射 ──
        self._mode_shortcuts = {
            EditMode.SMART: "V",
            EditMode.DELETE: "D",
            EditMode.PAN: "H",
        }

        # ===== 核心模块 =====
        self.graph_model = GraphModel()
        self.algorithm_engine = AlgorithmEngine(self.graph_model)
        self.graph_canvas = GraphCanvas(self.graph_model)
        self.matrix_editor = MatrixEditor(self.graph_model)
        self.layout_engine = LayoutEngine(self.graph_model)
        self.animation_engine = AnimationEngine(self.graph_canvas, self.matrix_editor)
        self.playback_controller = PlaybackController(self.animation_engine)
        self.template_library = TemplateLibrary()
        self.tutorial_manager = TutorialManager(
            self.graph_model, self.graph_canvas,
            self.algorithm_engine, self.animation_engine
        )
        self.quiz_system = QuizSystem()

        # ===== UI 面板 =====
        self.algorithm_panel = AlgorithmPanel(self.algorithm_engine)
        self.property_panel = PropertyPanel(self.graph_model)

        # ── 轮播欢迎页 ──
        self._welcome_carousel = WelcomeCarousel()
        self._welcome_carousel.build_graph_requested.connect(self._start_build_graph)
        self._welcome_carousel.template_requested.connect(self._show_template_menu)
        self._welcome_carousel.algorithm_requested.connect(self._focus_algorithm_panel)

        # ===== 构建UI =====
        self._setup_central_widget()
        self._setup_brand_bar()
        self._setup_menu_bar()
        self._setup_toolbar()
        self._setup_dock_panels()
        self._setup_status_bar()
        self._connect_signals()

        # ===== 恢复窗口状态 =====
        geometry = self._config.restore_window_geometry()
        if geometry:
            self.restoreGeometry(geometry)
        state = self._config.restore_window_state()
        if state:
            self.restoreState(state)

        self._on_graph_changed()

    def _setup_menu_bar(self):
        menubar = self.menuBar()

        # 文件菜单
        file_menu = menubar.addMenu("文件(&F)")

        act_new = QAction("新建(&N)", self)
        act_new.setShortcut(QKeySequence.StandardKey.New)
        act_new.triggered.connect(self._file_new)
        file_menu.addAction(act_new)

        act_open = QAction("打开(&O)...", self)
        act_open.setShortcut(QKeySequence.StandardKey.Open)
        act_open.triggered.connect(self._file_open)
        file_menu.addAction(act_open)

        act_save = QAction("保存(&S)", self)
        act_save.setShortcut(QKeySequence.StandardKey.Save)
        act_save.triggered.connect(self._file_save)
        file_menu.addAction(act_save)

        file_menu.addSeparator()

        act_export = QAction("导出图像...", self)
        act_export.triggered.connect(self._file_export_image)
        file_menu.addAction(act_export)

        file_menu.addSeparator()

        act_quit = QAction("退出(&X)", self)
        act_quit.setShortcut(QKeySequence.StandardKey.Quit)
        act_quit.triggered.connect(self.close)
        file_menu.addAction(act_quit)

        # 编辑菜单
        edit_menu = menubar.addMenu("编辑(&E)")

        act_undo = QAction("撤销(&U)", self)
        act_undo.setShortcut(QKeySequence.StandardKey.Undo)
        act_undo.triggered.connect(self.graph_model.undo)
        edit_menu.addAction(act_undo)

        act_redo = QAction("重做(&R)", self)
        act_redo.setShortcut(QKeySequence(Qt.Modifier.CTRL | Qt.Key.Key_Y))
        act_redo.triggered.connect(self.graph_model.redo)
        edit_menu.addAction(act_redo)

        edit_menu.addSeparator()

        act_delete = QAction("删除选中(&D)", self)
        act_delete.setShortcut(QKeySequence.StandardKey.Delete)
        act_delete.triggered.connect(self._edit_delete_selected)
        edit_menu.addAction(act_delete)

        edit_menu.addSeparator()

        # 编辑模式子菜单（带快捷键提示）
        mode_menu = edit_menu.addMenu("编辑模式")
        self._mode_actions = {}
        mode_shortcuts = {
            EditMode.SMART: "V",
            EditMode.DELETE: "D",
            EditMode.PAN: "H",
        }
        for mode in EditMode:
            sc = mode_shortcuts.get(mode, "")
            act = QAction(f"{mode.value}  [{sc}]", self)
            act.setCheckable(True)
            act.setData(mode)
            act.triggered.connect(lambda checked, m=mode: self._set_edit_mode(m))
            mode_menu.addAction(act)
            self._mode_actions[mode] = act
        self._mode_actions[EditMode.SMART].setChecked(True)

        # 视图菜单
        view_menu = menubar.addMenu("视图(&V)")

        act_zoom_in = QAction("放大", self)
        act_zoom_in.setShortcut(QKeySequence.StandardKey.ZoomIn)
        act_zoom_in.triggered.connect(lambda: self.graph_canvas.zoom_in())
        view_menu.addAction(act_zoom_in)

        act_zoom_out = QAction("缩小", self)
        act_zoom_out.setShortcut(QKeySequence.StandardKey.ZoomOut)
        act_zoom_out.triggered.connect(lambda: self.graph_canvas.zoom_out())
        view_menu.addAction(act_zoom_out)

        act_zoom_fit = QAction("适应窗口", self)
        act_zoom_fit.triggered.connect(self.graph_canvas.zoom_to_fit)
        view_menu.addAction(act_zoom_fit)

        view_menu.addSeparator()

        act_grid = QAction("显示网格", self)
        act_grid.setCheckable(True)
        act_grid.setChecked(True)
        act_grid.triggered.connect(
            lambda checked: self.graph_canvas.set_show_grid(checked))
        view_menu.addAction(act_grid)

        view_menu.addSeparator()

        theme_menu = view_menu.addMenu("🎨 配色皮肤")
        self._theme_action_group = QActionGroup(self)
        self._theme_action_group.setExclusive(True)
        self._theme_actions = {}
        theme_icons = {
            "warm": "🌞",
            "rose": "🌸",
            "light": "🔵",
            "dark": "🌙",
        }
        current_theme = self._config.get("theme", "warm")
        for theme_key, theme_name in AppConfig.THEME_OPTIONS.items():
            act = QAction(f"{theme_icons.get(theme_key, '🎨')} {theme_name}", self)
            act.setCheckable(True)
            act.setChecked(theme_key == current_theme)
            act.triggered.connect(lambda checked, key=theme_key: self._set_theme(key))
            self._theme_action_group.addAction(act)
            theme_menu.addAction(act)
            self._theme_actions[theme_key] = act

        # 图菜单
        graph_menu = menubar.addMenu("图(&G)")

        template_menu = graph_menu.addMenu("从模板创建")
        for tmpl in self.template_library.get_all_templates():
            act = QAction(tmpl['name'], self)
            act.triggered.connect(lambda checked, t=tmpl: self._load_template(t))
            template_menu.addAction(act)

        layout_menu = graph_menu.addMenu("自动布局")
        for ltype in [LayoutType.FORCE_DIRECTED, LayoutType.CIRCULAR,
                      LayoutType.HIERARCHICAL, LayoutType.GRID,
                      LayoutType.BIPARTITE]:
            act = QAction(ltype.value, self)
            act.triggered.connect(lambda checked, lt=ltype: self._apply_layout(lt))
            layout_menu.addAction(act)

        graph_menu.addSeparator()

        act_clear = QAction("清空图", self)
        act_clear.triggered.connect(self.graph_model.clear)
        graph_menu.addAction(act_clear)

        # 算法菜单
        algo_menu = menubar.addMenu("算法(&A)")

        self._act_run_last = QAction("▶ 运行上次算法", self)
        self._act_run_last.setShortcut(QKeySequence(Qt.Key.Key_F5))
        self._act_run_last.triggered.connect(self._run_last_algorithm)
        self._act_run_last.setEnabled(False)
        algo_menu.addAction(self._act_run_last)

        act_stop_algo = QAction("停止算法", self)
        act_stop_algo.setShortcut(QKeySequence(Qt.Key.Key_Escape))
        act_stop_algo.triggered.connect(lambda: self.animation_engine.stop())
        algo_menu.addAction(act_stop_algo)

        # 教学菜单
        teach_menu = menubar.addMenu("教学(&T)")

        tutorial_menu = teach_menu.addMenu("教学演示")
        for tinfo in self.tutorial_manager.get_available_tutorials():
            act = QAction(f"{tinfo.title} ({tinfo.duration_minutes}分钟)", self)
            act.triggered.connect(
                lambda checked, tid=tinfo.id: self._start_tutorial(tid))
            tutorial_menu.addAction(act)

        quiz_menu = teach_menu.addMenu("练习题")
        for qinfo in self.quiz_system.get_all_quizzes():
            act = QAction(f"{qinfo.title} ({qinfo.question_count}题)", self)
            act.triggered.connect(
                lambda checked, qid=qinfo.id: self._start_quiz(qid))
            quiz_menu.addAction(act)

        # 帮助菜单
        help_menu = menubar.addMenu("帮助(&H)")

        act_shortcuts = QAction("⌨ 快捷键速查表", self)
        act_shortcuts.setShortcut(QKeySequence(Qt.Key.Key_F1))
        act_shortcuts.triggered.connect(self._show_shortcut_reference)
        help_menu.addAction(act_shortcuts)

        act_full_guide = QAction("📚 完整使用教程", self)
        act_full_guide.setShortcut(QKeySequence(Qt.Modifier.CTRL | Qt.Key.Key_F1))
        act_full_guide.triggered.connect(self._show_full_user_guide)
        help_menu.addAction(act_full_guide)

        act_help = QAction("📖 图构造操作指南", self)
        act_help.setShortcut(QKeySequence(Qt.Modifier.SHIFT | Qt.Key.Key_F1))
        act_help.triggered.connect(self._show_construction_guide)
        help_menu.addAction(act_help)

        help_menu.addSeparator()

        act_about = QAction("关于", self)
        act_about.triggered.connect(self._show_about)
        help_menu.addAction(act_about)

    def _setup_toolbar(self):
        # ── 编辑模式工具栏 ──
        mode_toolbar = QToolBar("编辑模式", self)
        mode_toolbar.setObjectName("modeToolbar")
        mode_toolbar.setMovable(False)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, mode_toolbar)

        mode_toolbar.addWidget(QLabel(" 编辑 "))
        self._mode_btns = {}
        mode_labels = {
            EditMode.SMART: ("🧠 智能 [V]", "双击建点 · 拖顶点=移动 · 拖到另一顶点=建边"),
            EditMode.DELETE: ("🗑 删除 [D]", "点击顶点/边即删除"),
            EditMode.PAN: ("✋ 平移 [H]", "拖拽平移画布"),
        }
        for mode in EditMode:
            label, tooltip = mode_labels.get(mode, (mode.value, ""))
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setToolTip(tooltip)
            btn.setProperty("modeButton", True)
            btn.clicked.connect(lambda checked, m=mode: self._set_edit_mode(m))
            mode_toolbar.addWidget(btn)
            self._mode_btns[mode] = btn
        self._mode_btns[EditMode.SMART].setChecked(True)

        mode_toolbar.addSeparator()

        # ── 快速操作按钮 ──
        btn_run_algo = QPushButton("▶ 运行算法")
        btn_run_algo.setObjectName("btnPrimary")
        btn_run_algo.setToolTip("打开算法面板；选中具体算法后再次点击可运行")
        btn_run_algo.clicked.connect(self._run_selected_or_focus_algorithm)
        mode_toolbar.addWidget(btn_run_algo)

        mode_toolbar.addSeparator()

        # ── 布局快捷按钮 ──
        btn_fd = QPushButton("⚡ 力导向")
        btn_fd.clicked.connect(lambda: self._apply_layout(LayoutType.FORCE_DIRECTED))
        mode_toolbar.addWidget(btn_fd)
        btn_cc = QPushButton("○ 圆形")
        btn_cc.clicked.connect(lambda: self._apply_layout(LayoutType.CIRCULAR))
        mode_toolbar.addWidget(btn_cc)
        btn_hl = QPushButton("⇅ 分层")
        btn_hl.clicked.connect(lambda: self._apply_layout(LayoutType.HIERARCHICAL))
        mode_toolbar.addWidget(btn_hl)

        mode_toolbar.addSeparator()

        # ── 视图按钮 ──
        btn_zi = QPushButton("🔍+")
        btn_zi.setToolTip("放大")
        btn_zi.clicked.connect(lambda: self.graph_canvas.zoom_in())
        mode_toolbar.addWidget(btn_zi)
        btn_zo = QPushButton("🔍-")
        btn_zo.setToolTip("缩小")
        btn_zo.clicked.connect(lambda: self.graph_canvas.zoom_out())
        mode_toolbar.addWidget(btn_zo)
        btn_zf = QPushButton("⊞ 适应")
        btn_zf.setToolTip("适应窗口")
        btn_zf.clicked.connect(self.graph_canvas.zoom_to_fit)
        mode_toolbar.addWidget(btn_zf)

        mode_toolbar.addSeparator()

        btn_guide = QPushButton("📚 教程")
        btn_guide.setToolTip("打开完整使用教程 (Ctrl+F1)")
        btn_guide.clicked.connect(self._show_full_user_guide)
        mode_toolbar.addWidget(btn_guide)

    def _setup_brand_bar(self):
        """创建曲阜师范大学品牌标题栏（含校徽预留位）"""
        brand = QFrame()
        brand.setObjectName("brandBar")
        brand_layout = QHBoxLayout(brand)
        brand_layout.setContentsMargins(14, 4, 14, 4)
        brand_layout.setSpacing(14)

        # ── 校徽预留区域（50x50） ──
        logo_frame = QFrame()
        logo_frame.setObjectName("logoPlaceholder")
        logo_frame.setFixedSize(50, 50)
        logo_layout = QVBoxLayout(logo_frame)
        logo_layout.setContentsMargins(0, 0, 0, 0)
        logo_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._logo_image_label = QLabel()
        self._logo_image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._logo_image_label.setScaledContents(True)
        self._logo_image_label.setFixedSize(44, 44)

        logo_source = self.LOGO_PATH if os.path.exists(self.LOGO_PATH) else self.APP_ICON_PATH
        if os.path.exists(logo_source):
            pixmap = QPixmap(logo_source)
            self._logo_image_label.setPixmap(pixmap.scaled(
                44, 44, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))
        else:
            logo_placeholder_text = QLabel("校\n徽")
            logo_placeholder_text.setObjectName("logoLabel")
            logo_placeholder_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
            logo_layout.addWidget(logo_placeholder_text)

        logo_layout.addWidget(self._logo_image_label)
        brand_layout.addWidget(logo_frame)

        # ── 标题区 ──
        title_layout = QVBoxLayout()
        title_layout.setSpacing(1)
        title = QLabel("GraphLab Edu · 离散数学图论教学平台")
        title.setObjectName("brandTitle")
        title.setFont(QFont("Microsoft YaHei", 18))
        title.setStyleSheet("color:#FFFFFF;font-weight:bold;letter-spacing:1px;")
        title_layout.addWidget(title)
        subtitle = QLabel("基于图论知识体系的可视化交互教学系统  |  曲阜师范大学")
        subtitle.setObjectName("brandSubtitle")
        subtitle.setStyleSheet("color:rgba(255,255,255,0.8);font-size:11px;")
        title_layout.addWidget(subtitle)
        brand_layout.addLayout(title_layout, 1)

        # ── 右侧实时统计 + 实验室 ──
        right_layout = QVBoxLayout()
        right_layout.setSpacing(4)
        stats_frame = QFrame()
        stats_frame.setStyleSheet(
            "background:rgba(255,255,255,0.12);border-radius:8px;padding:4px 12px;"
        )
        slayout = QHBoxLayout(stats_frame)
        slayout.setContentsMargins(10, 2, 10, 2)
        slayout.setSpacing(16)
        self._brand_v_label = QLabel("● 0")
        self._brand_v_label.setStyleSheet("color:white;font-size:12px;font-weight:bold;")
        self._brand_e_label = QLabel("— 0")
        self._brand_e_label.setStyleSheet("color:white;font-size:12px;font-weight:bold;")
        slayout.addWidget(QLabel("顶点"))
        slayout.addWidget(self._brand_v_label)
        slayout.addWidget(QLabel("边"))
        slayout.addWidget(self._brand_e_label)
        for lbl in stats_frame.findChildren(QLabel):
            if lbl not in (self._brand_v_label, self._brand_e_label):
                lbl.setStyleSheet("color:rgba(255,255,255,0.7);font-size:10px;")
        right_layout.addWidget(stats_frame, alignment=Qt.AlignmentFlag.AlignRight)

        lab_label = QLabel("曲阜师范大学\n人工智能与程序设计实验室 © 2026")
        lab_label.setObjectName("brandLab")
        lab_label.setStyleSheet("color:rgba(255,255,255,0.7);font-size:10px;")
        lab_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lab_label.setWordWrap(True)
        right_layout.addWidget(lab_label)
        brand_layout.addLayout(right_layout)

        # 将 brand bar 作为主窗口的中央顶部部件
        # 使用一个容器 widget 把 brand + central_stack 包起来
        container = QWidget()
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(0)
        container_layout.addWidget(brand)
        container_layout.addWidget(self._central_stack, 1)
        self.setCentralWidget(container)

    def _setup_central_widget(self):
        self._central_stack = QStackedWidget()

        # 轮播欢迎页（空图时显示）
        self._central_stack.addWidget(self._welcome_carousel)

        # 工作区：画布 + 可折叠矩阵编辑器。避免同一个 QWidget 被加入多个父容器。
        self._workspace_splitter = QSplitter(Qt.Orientation.Horizontal)
        self._workspace_splitter.addWidget(self.graph_canvas)
        self._workspace_splitter.addWidget(self.matrix_editor)
        self._workspace_splitter.setSizes([950, 360])
        self.matrix_editor.setVisible(False)
        self._central_stack.addWidget(self._workspace_splitter)

        self._central_stack.setCurrentIndex(0)  # 默认显示轮播欢迎页

    def _setup_dock_panels(self):
        # 左侧：算法面板
        algo_dock = QDockWidget("算法", self)
        algo_dock.setObjectName("algorithmDock")
        algo_dock.setWidget(self.algorithm_panel)
        algo_dock.setFeatures(
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetFloatable |
            QDockWidget.DockWidgetFeature.DockWidgetClosable
        )
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, algo_dock)
        self._algorithm_dock = algo_dock

        # 右侧：图性质面板
        prop_dock = QDockWidget("图性质", self)
        prop_dock.setObjectName("propertyDock")
        prop_dock.setWidget(self.property_panel)
        prop_dock.setFeatures(
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetFloatable |
            QDockWidget.DockWidgetFeature.DockWidgetClosable
        )
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, prop_dock)
        self._property_dock = prop_dock

        # 底部：回放控制
        playback_dock = QDockWidget("动画控制", self)
        playback_dock.setObjectName("playbackDock")
        playback_dock.setWidget(self.playback_controller)
        playback_dock.setFeatures(
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetFloatable |
            QDockWidget.DockWidgetFeature.DockWidgetClosable
        )
        self.addDockWidget(
            Qt.DockWidgetArea.BottomDockWidgetArea, playback_dock)
        self._playback_dock = playback_dock

    def _setup_status_bar(self):
        self._status_label = QLabel("🟢 就绪 — 点击画布开始建图")
        self._status_label.setStyleSheet("font-weight:bold;")
        self._vertex_count_label = QLabel("● 顶点: 0")
        self._edge_count_label = QLabel("— 边: 0")
        self._mode_label = QLabel("模式: 智能模式")
        self._univ_label = QLabel("曲阜师范大学 · 人工智能与程序设计实验室")
        self._univ_label.setStyleSheet("color:#1A5BA8; font-weight:bold;")

        self.statusBar().addWidget(self._status_label, 1)
        self.statusBar().addPermanentWidget(self._vertex_count_label)
        self.statusBar().addPermanentWidget(self._edge_count_label)
        self.statusBar().addPermanentWidget(self._mode_label)
        self.statusBar().addPermanentWidget(self._univ_label)

    def _connect_signals(self):
        # 图模型改变 → 更新画布和性质面板
        self.graph_model.graph_changed.connect(self._on_graph_changed)
        self.graph_model.vertex_added.connect(self.graph_canvas.on_vertex_added)
        self.graph_model.vertex_removed.connect(self.graph_canvas.on_vertex_removed)
        self.graph_model.vertex_moved.connect(self.graph_canvas.on_vertex_moved)
        self.graph_model.vertex_label_changed.connect(self.graph_canvas.on_vertex_label_changed)
        self.graph_model.vertex_color_changed.connect(self.graph_canvas.on_vertex_color_changed)
        self.graph_model.edge_added.connect(self.graph_canvas.on_edge_added)
        self.graph_model.edge_removed.connect(self.graph_canvas.on_edge_removed)
        self.graph_model.edge_weight_changed.connect(self._on_edge_weight_changed)
        self.graph_model.edge_weight_changed.connect(self.graph_canvas.on_edge_weight_changed)
        self.graph_model.edge_color_changed.connect(self.graph_canvas.on_edge_color_changed)
        self.graph_model.graph_cleared.connect(self.graph_canvas.on_graph_cleared)

        # 画布交互 → 主窗口处理
        self.graph_canvas.vertex_double_clicked.connect(self._on_vertex_double_clicked)
        self.graph_canvas.edge_double_clicked.connect(self._on_edge_double_clicked)
        self.graph_canvas.vertex_right_clicked.connect(self._on_vertex_right_clicked)
        self.graph_canvas.edge_right_clicked.connect(self._on_edge_right_clicked)
        self.graph_canvas.canvas_right_clicked.connect(self._on_canvas_right_clicked)
        self.graph_canvas.vertex_drag_finished.connect(self._on_vertex_drag_finished)

        # 算法面板 → 执行算法
        self.algorithm_panel.algorithm_selected.connect(self._on_algorithm_selected)

        # 算法引擎 → 动画引擎
        self.algorithm_engine.algorithm_finished.connect(self._on_algorithm_finished)
        self.algorithm_engine.algorithm_error.connect(self._on_algorithm_error)

        # 回放控制器 → 动画引擎
        self.playback_controller.play_clicked.connect(self.animation_engine.play)
        self.playback_controller.pause_clicked.connect(self.animation_engine.pause)
        self.playback_controller.stop_clicked.connect(self.animation_engine.stop)
        self.playback_controller.step_forward_clicked.connect(
            self.animation_engine.step_forward)
        self.playback_controller.step_backward_clicked.connect(
            self.animation_engine.step_backward)
        self.playback_controller.goto_step_clicked.connect(
            self.animation_engine.goto_step)
        self.playback_controller.speed_changed.connect(
            self.animation_engine.set_speed)

    def keyPressEvent(self, event):
        """全局键盘快捷键处理"""
        key = event.key()
        mods = event.modifiers()
        ctrl = bool(mods & Qt.KeyboardModifier.ControlModifier)
        shift = bool(mods & Qt.KeyboardModifier.ShiftModifier)

        # ═══════ 编辑操作 ═══════
        # Ctrl+Z = 撤销
        if key == Qt.Key.Key_Z and ctrl and not shift:
            if self.graph_model.undo():
                self._status_label.setText("↩ 已撤销 (Ctrl+Z)")
            return
        # Ctrl+Y 或 Ctrl+Shift+Z = 重做
        if (key == Qt.Key.Key_Y and ctrl) or (key == Qt.Key.Key_Z and ctrl and shift):
            if self.graph_model.redo():
                self._status_label.setText("↪ 已重做 (Ctrl+Y)")
            return
        # Delete / Backspace = 删除选中
        if key == Qt.Key.Key_Delete or key == Qt.Key.Key_Backspace:
            sel_v = self.graph_model.get_selected_vertices()
            sel_e = self.graph_model.get_selected_edges()
            if sel_v or sel_e:
                for vid in list(sel_v):
                    self.graph_model.remove_vertex(vid)
                for u, v in list(sel_e):
                    self.graph_model.remove_edge(u, v)
                self._status_label.setText(f"已删除 {len(sel_v)} 顶点, {len(sel_e)} 边")
                return
        # Ctrl+A = 全选顶点
        if key == Qt.Key.Key_A and ctrl and not shift:
            self.graph_model.clear_selection()
            for v in self.graph_model.get_vertex_ids():
                self.graph_model.select_vertex(v)
            self._status_label.setText(f"已全选 {self.graph_model.vertex_count()} 个顶点")
            return
        # Ctrl+Shift+A = 全选边
        if key == Qt.Key.Key_A and ctrl and shift:
            self.graph_model.clear_selection()
            for e in self.graph_model.get_all_edges():
                self.graph_model.select_edge(e.source, e.target)
            self._status_label.setText(f"已全选 {self.graph_model.edge_count()} 条边")
            return
        # F2 = 重命名选中顶点
        if key == Qt.Key.Key_F2:
            sel = self.graph_model.get_selected_vertices()
            if len(sel) == 1:
                self._on_vertex_double_clicked(sel[0])
            return

        # ═══════ 编辑模式切换 (单键) ═══════
        if key == Qt.Key.Key_V and not ctrl:
            self._set_edit_mode(EditMode.SMART)
            self._status_label.setText("🧠 智能模式 (V) — 双击建点 · 拖拽连线")
            return
        if key == Qt.Key.Key_D and not ctrl:
            self._set_edit_mode(EditMode.DELETE)
            self._status_label.setText("🗑 删除模式 (D) — 点击删除")
            return
        if key == Qt.Key.Key_H and not ctrl:
            self._set_edit_mode(EditMode.PAN)
            self._status_label.setText("✋ 平移模式 (H) — 拖拽平移")
            return

        # ═══════ 视图操作 ═══════
        if key == Qt.Key.Key_G and ctrl and not shift:
            self.graph_canvas.set_show_grid(not self.graph_canvas._show_grid)
            self._status_label.setText("网格: " + ("显示" if self.graph_canvas._show_grid else "隐藏"))
            return
        if key == Qt.Key.Key_G and ctrl and shift:
            self.graph_canvas.set_snap_to_grid(not self.graph_canvas._snap_to_grid)
            self._status_label.setText("吸附: " + ("开" if self.graph_canvas._snap_to_grid else "关"))
            return
        if key == Qt.Key.Key_F11:
            if self.isFullScreen():
                self.showNormal()
                self._status_label.setText("已退出全屏")
            else:
                self.showFullScreen()
                self._status_label.setText("全屏模式 (F11 退出)")
            return
        if key == Qt.Key.Key_0 and ctrl:
            self.graph_canvas.zoom_to_fit()
            self._status_label.setText("视图: 适应窗口 (Ctrl+0)")
            return

        # ═══════ 面板切换 ═══════
        if key == Qt.Key.Key_L and ctrl:
            visible = not self._algorithm_dock.isVisible()
            self._show_dock(self._algorithm_dock, Qt.DockWidgetArea.LeftDockWidgetArea, visible=visible)
            self._status_label.setText("算法面板: " + ("显示" if visible else "隐藏"))
            return
        if key == Qt.Key.Key_P and ctrl:
            visible = not self._property_dock.isVisible()
            self._show_dock(self._property_dock, Qt.DockWidgetArea.RightDockWidgetArea, visible=visible)
            self._status_label.setText("性质面板: " + ("显示" if visible else "隐藏"))
            return
        if key == Qt.Key.Key_M and ctrl:
            self._central_stack.setCurrentIndex(1)
            visible = not self.matrix_editor.isVisible()
            self.matrix_editor.setVisible(visible)
            if visible:
                self.matrix_editor._refresh()
                self._workspace_splitter.setSizes([950, 360])
            self._status_label.setText("视图: " + ("矩阵+画布" if visible else "画布"))
            return

        # ═══════ 算法动画控制 ═══════
        if key == Qt.Key.Key_Space:
            if self.animation_engine.is_playing():
                self.animation_engine.pause()
                self._status_label.setText("⏸ 动画已暂停")
            elif self.animation_engine.is_paused():
                self.animation_engine.resume()
                self._status_label.setText("▶ 动画继续")
            else:
                self.animation_engine.play()
                self._status_label.setText("▶ 动画播放")
            return
        if key == Qt.Key.Key_Right:
            self.animation_engine.step_forward()
            return
        if key == Qt.Key.Key_Left:
            self.animation_engine.step_backward()
            return
        # 数字键调速: 1=0.5x 2=1x 3=2x 4=4x
        if key == Qt.Key.Key_1 and not ctrl:
            self.animation_engine.set_speed(0.5)
            self._status_label.setText("速度: 0.5x")
            return
        if key == Qt.Key.Key_2 and not ctrl:
            self.animation_engine.set_speed(1.0)
            self._status_label.setText("速度: 1.0x")
            return
        if key == Qt.Key.Key_3 and not ctrl:
            self.animation_engine.set_speed(2.0)
            self._status_label.setText("速度: 2.0x")
            return
        if key == Qt.Key.Key_4 and not ctrl:
            self.animation_engine.set_speed(4.0)
            self._status_label.setText("速度: 4.0x")
            return

        # ═══════ 布局快捷键 ═══════
        if key == Qt.Key.Key_F and ctrl and shift:
            self._apply_layout(LayoutType.FORCE_DIRECTED)
            self._status_label.setText("布局: 力导向 (Ctrl+Shift+F)")
            return
        if key == Qt.Key.Key_C and ctrl and shift:
            self._apply_layout(LayoutType.CIRCULAR)
            self._status_label.setText("布局: 圆形 (Ctrl+Shift+C)")
            return

        if key == Qt.Key.Key_Escape:
            pass

        super().keyPressEvent(event)

    # ========== 编辑模式 ==========

    # ========== 交互处理（双击改名、右键菜单、拖拽完成） ==========

    def _on_vertex_double_clicked(self, vertex_id: str):
        """双击顶点 → 弹窗改名"""
        v = self.graph_model.get_vertex(vertex_id)
        if not v:
            return
        new_label, ok = QInputDialog.getText(
            self, "重命名顶点", f"为顶点「{v.label}」输入新名称:",
            text=v.label
        )
        if ok and new_label.strip():
            self.graph_model.set_vertex_label(vertex_id, new_label.strip())
            self._status_label.setText(f"顶点已重命名: {new_label.strip()}")
            self.matrix_editor._refresh()

    def _on_edge_double_clicked(self, u: str, v: str):
        """双击边 → 弹窗修改权重"""
        edge = self.graph_model.get_edge(u, v)
        if not edge:
            return
        new_w, ok = QInputDialog.getDouble(
            self, "修改边权重",
            f"边 {self.graph_model.get_vertex(u).label}→"
            f"{self.graph_model.get_vertex(v).label} 的权重:",
            value=edge.weight, min=0.1, max=9999.0, decimals=1
        )
        if ok:
            self.graph_model.set_edge_weight(u, v, new_w)
            self._status_label.setText(f"权重更新: {new_w}")
            self.matrix_editor._refresh()

    def _on_vertex_right_clicked(self, vertex_id: str, pos: QPointF):
        """右键顶点 → 上下文菜单"""
        menu = QMenu(self)
        v = self.graph_model.get_vertex(vertex_id)

        act_rename = menu.addAction("✏️ 重命名")
        act_rename.triggered.connect(lambda: self._on_vertex_double_clicked(vertex_id))

        act_source = menu.addAction("🟢 设为算法源点")
        act_source.triggered.connect(lambda: self._mark_source(vertex_id))

        act_sink = menu.addAction("🔴 设为算法汇点")
        act_sink.triggered.connect(lambda: self._mark_sink(vertex_id))

        menu.addSeparator()

        act_color = menu.addAction("🎨 改变颜色")
        act_color.triggered.connect(lambda: self._change_vertex_color(vertex_id))

        menu.addSeparator()

        act_delete = menu.addAction("🗑 删除顶点")
        act_delete.triggered.connect(lambda: self.graph_model.remove_vertex(vertex_id))

        menu.exec(self.graph_canvas.mapToGlobal(self.graph_canvas.mapFromScene(pos)))

    def _on_edge_right_clicked(self, u: str, v: str, pos: QPointF):
        """右键边 → 上下文菜单"""
        menu = QMenu(self)
        edge = self.graph_model.get_edge(u, v)

        act_weight = menu.addAction("⚖️ 修改权重")
        act_weight.triggered.connect(lambda: self._on_edge_double_clicked(u, v))

        menu.addSeparator()

        act_delete = menu.addAction("🗑 删除边")
        act_delete.triggered.connect(lambda: self.graph_model.remove_edge(u, v))

        menu.exec(self.graph_canvas.mapToGlobal(self.graph_canvas.mapFromScene(pos)))

    def _on_canvas_right_clicked(self, pos: QPointF):
        """右键画布空白 → 上下文菜单"""
        menu = QMenu(self)

        act_add_v = menu.addAction("⬤ 在此处添加顶点")
        act_add_v.triggered.connect(lambda: self.graph_model.add_vertex(pos.x(), pos.y()))

        menu.addSeparator()

        act_undo = menu.addAction("↩ 撤销 (Ctrl+Z)")
        act_undo.setEnabled(self.graph_model.can_undo())
        act_undo.triggered.connect(self.graph_model.undo)

        act_redo = menu.addAction("↪ 重做 (Ctrl+Y)")
        act_redo.setEnabled(self.graph_model.can_redo())
        act_redo.triggered.connect(self.graph_model.redo)

        menu.addSeparator()

        layout_menu = menu.addMenu("自动布局")
        for lt in [LayoutType.FORCE_DIRECTED, LayoutType.CIRCULAR,
                    LayoutType.HIERARCHICAL, LayoutType.GRID]:
            act = layout_menu.addAction(lt.value)
            act.triggered.connect(lambda checked, l=lt: self._apply_layout(l))

        menu.addSeparator()

        act_clear = menu.addAction("🗑 清空图")
        act_clear.triggered.connect(self.graph_model.clear)

        menu.exec(self.graph_canvas.mapToGlobal(self.graph_canvas.mapFromScene(pos)))

    def _on_vertex_drag_finished(self, vid: str, x: float, y: float):
        """顶点拖拽完成"""
        v = self.graph_model.get_vertex(vid)
        if v:
            self._status_label.setText(f"已移动 {v.label} 到 ({x:.0f}, {y:.0f})")
        self.matrix_editor._refresh()

    def _on_edge_weight_changed(self, u: str, v: str, weight: float):
        """边权重变更 → 刷新矩阵"""
        self.matrix_editor._refresh()

    def _set_theme(self, theme: str):
        """切换多套配色皮肤。"""
        if theme not in AppConfig.THEME_OPTIONS:
            theme = "warm"
        self._config.set("theme", theme)
        for key, act in getattr(self, "_theme_actions", {}).items():
            act.setChecked(key == theme)
        QApplication.instance().setStyleSheet(self._config.get_stylesheet())
        self._status_label.setText(f"主题已切换: {AppConfig.THEME_OPTIONS.get(theme, theme)}")

    def _mark_source(self, vertex_id: str):
        self.graph_model.set_source_vertex(vertex_id)
        self.graph_canvas.clear_source_sink_marks()
        self.graph_canvas.mark_source_vertex(vertex_id)
        sink = self.graph_model.get_sink_vertex()
        if sink:
            self.graph_canvas.mark_sink_vertex(sink)
        v = self.graph_model.get_vertex(vertex_id)
        self._status_label.setText(f"🟢 算法源点: {v.label if v else vertex_id}")

    def _mark_sink(self, vertex_id: str):
        self.graph_model.set_sink_vertex(vertex_id)
        self.graph_canvas.clear_source_sink_marks()
        source = self.graph_model.get_source_vertex()
        if source:
            self.graph_canvas.mark_source_vertex(source)
        self.graph_canvas.mark_sink_vertex(vertex_id)
        v = self.graph_model.get_vertex(vertex_id)
        self._status_label.setText(f"🔴 算法汇点: {v.label if v else vertex_id}")

    def _change_vertex_color(self, vertex_id: str):
        from PyQt6.QtWidgets import QColorDialog
        color = QColorDialog.getColor(QColor("#1A5BA8"), self, "选择顶点颜色")
        if color.isValid():
            self.graph_model.set_vertex_color(vertex_id, color)

    def _set_edit_mode(self, mode: EditMode):
        self.graph_canvas.set_edit_mode(mode)
        self._mode_label.setText(f"模式: {mode.value}")

        # 更新工具按钮状态
        for m, btn in self._mode_btns.items():
            btn.setChecked(m == mode)
        for m, act in getattr(self, '_mode_actions', {}).items():
            act.setChecked(m == mode)

    # ========== 布局 ==========

    def _apply_layout(self, layout_type: LayoutType):
        positions = self.layout_engine.compute_layout(layout_type)
        for vid, (x, y) in positions.items():
            self.graph_model.set_vertex_position(vid, x, y)
        self._fit_graph_later()

    # ========== 算法执行 ==========

    def _on_algorithm_selected(self, algo_name_en: str, _):
        info = self.algorithm_engine.get_algorithm_info(algo_name_en)
        if not info:
            return

        dlg = AlgorithmConfigDialog(info, self.graph_model, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            params = dlg.get_params()
            auto_play = params.pop('auto_play', True)

            # 记住上次算法以供F5快捷重跑
            self._last_algo_name = algo_name_en
            self._last_algo_params = params
            self._act_run_last.setEnabled(True)

            self._status_label.setText(f"正在执行: {info['name']}...")
            self.graph_canvas.reset_highlights()

            self.algorithm_engine.run_async(algo_name_en, **params)

    def _run_last_algorithm(self):
        if hasattr(self, '_last_algo_name'):
            self.graph_canvas.reset_highlights()
            self.algorithm_engine.run_async(
                self._last_algo_name, **self._last_algo_params)

    def _on_algorithm_finished(self, result: AlgorithmResult):
        self._status_label.setText(
            f"算法完成: {result.algorithm_name} - {result.message}")
        self.property_panel.refresh()

        # 加载到动画引擎
        self.animation_engine.load_result(result)
        self.animation_engine.play()

    def _on_algorithm_error(self, error_msg: str):
        self._status_label.setText(f"算法错误")
        QMessageBox.warning(self, "算法错误", error_msg)

    # ========== 文件操作 ==========

    def _file_new(self):
        if self.graph_model.vertex_count() > 0 or self.graph_model.edge_count() > 0:
            reply = QMessageBox.question(
                self, "新建", "当前图未保存，确定新建？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
        self.graph_model.clear()
        self.graph_canvas.reset_highlights()
        self.matrix_editor._refresh()
        self._start_build_graph()
        self._status_label.setText("已新建空白图 — 双击画布添加顶点，拖拽顶点连边")

    def _file_open(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "打开图文件", "",
            "图文件 (*.json *.graphml *.gexf *.gml *.csv *.txt *.dot *.gv);;JSON文件 (*.json);;GraphML (*.graphml);;GEXF (*.gexf);;GML (*.gml);;CSV (*.csv);;文本矩阵 (*.txt);;所有文件 (*)"
        )
        if not path:
            return

        try:
            new_model = DataIO.import_from_file(path)
            self._replace_model(new_model)
            self._config.add_recent_file(path)
            self._status_label.setText(f"已打开: {os.path.basename(path)}")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"打开文件失败: {str(e)}")

    def _file_save(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "保存图文件", "graph.json",
            "JSON文件 (*.json);;GraphML (*.graphml);;CSV边列表 (*.csv);;所有文件 (*)"
        )
        if not path:
            return

        try:
            if os.path.splitext(path)[1] == "":
                path += ".json"
            DataIO.export_to_file(self.graph_model, path)
            self._config.add_recent_file(path)
            self._status_label.setText(f"已保存: {os.path.basename(path)}")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存文件失败: {str(e)}")

    def _file_export_image(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "导出图像", "graph.png",
            "PNG (*.png);;JPG (*.jpg);;所有文件 (*)"
        )
        if not path:
            return

        try:
            if os.path.splitext(path)[1] == "":
                path += ".png"
            bounds = self.graph_canvas.scene().itemsBoundingRect().adjusted(-80, -80, 80, 80)
            if bounds.isNull() or bounds.width() <= 0 or bounds.height() <= 0:
                bounds = self.graph_canvas.scene().sceneRect()
            image = QImage(max(1, int(bounds.width())), max(1, int(bounds.height())), QImage.Format.Format_ARGB32)
            image.fill(QColor("#FFFFFF"))
            painter = QPainter(image)
            self.graph_canvas.scene().render(painter, QRectF(image.rect()), bounds)
            painter.end()
            if not image.save(path):
                raise IOError("图像保存失败")
            self._status_label.setText(f"已导出: {os.path.basename(path)}")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"导出图像失败: {str(e)}")

    def _edit_delete_selected(self):
        for vid in list(self.graph_model.get_selected_vertices()):
            self.graph_model.remove_vertex(vid)
        for u, v in list(self.graph_model.get_selected_edges()):
            self.graph_model.remove_edge(u, v)
        self.matrix_editor._refresh()

    def _show_template_menu(self):
        """从轮播卡片跳转：弹出模板菜单"""
        menu = QMenu(self)
        for tmpl in self.template_library.get_all_templates():
            act = QAction(tmpl['name'], self)
            act.triggered.connect(lambda checked, t=tmpl: self._load_template(t))
            menu.addAction(act)
        anchor = self._welcome_carousel.mapToGlobal(self._welcome_carousel.rect().center())
        menu.exec(anchor)

    def _focus_algorithm_panel(self):
        """从轮播卡片跳转：聚焦算法面板"""
        self._central_stack.setCurrentIndex(1)
        self._show_dock(self._algorithm_dock, Qt.DockWidgetArea.LeftDockWidgetArea, visible=True)
        self.algorithm_panel.setFocus(Qt.FocusReason.ShortcutFocusReason)
        self._welcome_carousel.pause()
        self._status_label.setText("算法面板已打开：请双击算法名称开始演示")

    def _show_dock(self, dock: QDockWidget, area: Qt.DockWidgetArea, visible: bool = True):
        """可靠显示 Dock；即使用户关闭过，也能重新加入并显示。"""
        if dock.parent() is None:
            dock.setParent(self)
        if self.dockWidgetArea(dock) == Qt.DockWidgetArea.NoDockWidgetArea:
            self.addDockWidget(area, dock)
        dock.setVisible(visible)
        if visible:
            dock.show()
            dock.raise_()
            dock.activateWindow()

    def _run_selected_or_focus_algorithm(self):
        """工具栏按钮：有算法选中则运行，否则打开算法面板。"""
        item = self.algorithm_panel._tree.currentItem()
        algo = item.data(0, Qt.ItemDataRole.UserRole) if item else None
        if algo:
            self._on_algorithm_selected(algo['name_en'], {})
        else:
            self._focus_algorithm_panel()

    def _fit_graph_later(self):
        """等待 Qt 完成布局/图元重建后再适配视图。"""
        QTimer.singleShot(0, lambda: self.graph_canvas.fit_to_graph())
        QTimer.singleShot(80, lambda: self.graph_canvas.fit_to_graph())

    def _start_build_graph(self):
        """从主页进入建图工作区"""
        self._central_stack.setCurrentIndex(1)
        self.matrix_editor.setVisible(False)
        self._set_edit_mode(EditMode.SMART)
        self.graph_canvas.setFocus(Qt.FocusReason.MouseFocusReason)
        self._welcome_carousel.pause()
        self._status_label.setText("🧠 智能建图：双击空白建点，拖拽顶点到另一顶点连边")

    def _load_template(self, tmpl_info: dict):
        """加载图模板"""
        factory = tmpl_info.get('factory')
        params = tmpl_info.get('params', {})
        if factory:
            kwargs = {k: v[1] for k, v in params.items()}
            template = factory(**kwargs)
            self._replace_model(template)
            self._central_stack.setCurrentIndex(1)
            self.matrix_editor.setVisible(False)
            self._fit_graph_later()
            self._status_label.setText(f"已加载模板: {tmpl_info['name']}")

    def _replace_model(self, new_model: GraphModel):
        """替换当前图模型内容"""
        self.graph_model._push_undo()
        self.graph_model.blockSignals(True)
        self.graph_model.directed = new_model.directed
        self.graph_model.weighted = new_model.weighted
        self.graph_model.name = new_model.name
        self.graph_model._vertices = OrderedDict((v.id, v.copy()) for v in new_model.get_all_vertices())
        self.graph_model._edges = OrderedDict((e.key, e.copy()) for e in new_model.get_all_edges())
        self.graph_model._selected_vertices.clear()
        self.graph_model._selected_edges.clear()
        self.graph_model.set_source_vertex(None)
        self.graph_model.set_sink_vertex(None)
        self.graph_model.blockSignals(False)
        self.graph_canvas.on_graph_cleared()
        self.matrix_editor._refresh()
        self.graph_model.graph_changed.emit()
        self._fit_graph_later()

    def _start_tutorial(self, tutorial_id: str):
        """启动教学演示"""
        self.tutorial_manager.start_tutorial(tutorial_id, TutorialMode.AUTO)
        self._status_label.setText(f"正在演示: {tutorial_id}")

    def _start_quiz(self, quiz_id: str):
        """启动练习题"""
        self.quiz_system.load_quiz(quiz_id)
        self.quiz_system.start_quiz()

        # 在状态栏显示题目
        q = self.quiz_system.get_current_question()
        if q:
            # 弹出简单答题对话框
            from PyQt6.QtWidgets import QInputDialog
            answer, ok = QInputDialog.getItem(
                self, f"练习题 ({quiz_id})", q.question_text,
                q.options or ["正确", "错误"], 0, False)
            if ok:
                if q.type.value == "判断题":
                    result = self.quiz_system.submit_answer(
                        answer == "正确")
                else:
                    idx = q.options.index(answer) if q.options else 0
                    result = self.quiz_system.submit_answer(idx)
                if result:
                    self._status_label.setText(f"✓ 正确! {q.explanation}")
                else:
                    self._status_label.setText(f"✗ 错误。{q.explanation}")

    # ========== 状态更新 ==========

    @pyqtSlot()
    def _on_graph_changed(self):
        n = self.graph_model.vertex_count()
        m = self.graph_model.edge_count()
        self._vertex_count_label.setText(f"● 顶点: {n}")
        self._edge_count_label.setText(f"— 边: {m}")
        # 品牌栏实时统计
        self._brand_v_label.setText(f"● {n}")
        self._brand_e_label.setText(f"— {m}")
        self.property_panel.refresh()

        # 空图显示轮播欢迎页，有图切换到画布
        if n == 0 and m == 0:
            if self._central_stack.currentIndex() != 1:
                self._central_stack.setCurrentIndex(0)
                self._welcome_carousel.resume()
        else:
            self._central_stack.setCurrentIndex(1)
            self._welcome_carousel.pause()

    def _show_full_user_guide(self):
                """显示覆盖全功能的内置使用教程。"""
                dlg = QDialog(self)
                dlg.setWindowTitle("GraphLab Edu 完整使用教程")
                dlg.resize(980, 720)

                layout = QVBoxLayout(dlg)
                title = QLabel("📚 GraphLab Edu · 完整使用教程")
                title.setStyleSheet("font-size:20px;font-weight:bold;color:#C2410C;padding:8px;")
                layout.addWidget(title)

                tabs = QTabWidget()
                layout.addWidget(tabs, 1)

                def add_tab(name: str, html: str):
                        browser = QTextBrowser()
                        browser.setOpenExternalLinks(True)
                        browser.setHtml(html)
                        tabs.addTab(browser, name)

                add_tab("快速开始", """
                <h2>一、快速开始</h2>
                <ol>
                    <li>点击主页 <b>开始建图</b> 或按 <b>Ctrl+N</b> 新建空白图。</li>
                    <li><b>双击空白画布</b> 创建顶点。</li>
                    <li><b>普通拖拽顶点</b> 移动位置；拖到另一顶点附近会磁吸连边。</li>
                    <li><b>按住 Shift 拖拽顶点</b> 可强制自主连边：源点不移动，只拖出预览线，释放到目标点即创建边。</li>
                    <li>右键画布、顶点、边可打开对应快捷菜单。</li>
                </ol>
                <p><b>推荐流程：</b>模板建图 → 调整布局 → 设源点/汇点 → 运行算法 → 动画回放。</p>
                """)

                add_tab("建图与编辑", """
                <h2>二、建图与编辑</h2>
                <table border='1' cellspacing='0' cellpadding='8'>
                    <tr><th>操作</th><th>功能</th></tr>
                    <tr><td>双击空白</td><td>新增顶点</td></tr>
                    <tr><td>拖拽顶点到空白</td><td>移动顶点，关联边实时跟随</td></tr>
                    <tr><td>拖拽顶点到另一顶点</td><td>磁吸创建边</td></tr>
                    <tr><td>Shift + 拖拽顶点</td><td>自主连边，拖出预览线且源点不移动</td></tr>
                    <tr><td>双击顶点/边</td><td>重命名顶点 / 修改边权重</td></tr>
                    <tr><td>右键顶点/边/空白</td><td>编辑属性、删除、布局、新建等</td></tr>
                    <tr><td>V / D / H</td><td>智能 / 删除 / 平移模式</td></tr>
                    <tr><td>Ctrl+M</td><td>打开矩阵编辑器，使用邻接矩阵或权值矩阵构图</td></tr>
                </table>
                """)

                add_tab("模板与文件", """
                <h2>三、模板、文件与导出</h2>
                <ul>
                    <li><b>图 → 从模板创建：</b>完全图、环图、路径图、轮图、二分图、Peterson 图、网格图、Dijkstra、MST、网络流、DAG 等。</li>
                    <li>模板加载后自动进入工作区并居中缩放，保证整张图可见。</li>
                    <li><b>文件 → 打开：</b>支持 JSON、GraphML、GEXF、GML、CSV、TXT、DOT/GV。</li>
                    <li><b>文件 → 保存：</b>保存顶点坐标、权重、方向、标签等。</li>
                    <li><b>导出图像：</b>导出 PNG/JPG，适合课件和报告。</li>
                </ul>
                """)

                add_tab("算法动画", """
                <h2>四、算法与动态演示</h2>
                <ol>
                    <li>构建或加载图。</li>
                    <li>右键顶点可设为算法源点/汇点。</li>
                    <li>打开算法面板，双击算法名称运行。</li>
                    <li>算法完成后自动加载到底部动画控制条并播放。</li>
                    <li>支持播放/暂停、前进、后退、进度条跳转和速度调节。</li>
                </ol>
                <h3>最短路径颜色含义</h3>
                <ul>
                    <li><b>Dijkstra：</b>橙色为当前确定顶点，黄色为正在松弛，绿色为最终最短路径树。</li>
                    <li><b>Bellman-Ford：</b>按轮次展示松弛，最后检测负权环并高亮最短路径树。</li>
                    <li><b>Floyd-Warshall：</b>展示中间顶点 k 和距离矩阵更新。</li>
                    <li><b>SPFA：</b>展示队列出入与松弛过程。</li>
                </ul>
                <p>快捷键：Space 播放/暂停，←/→ 单步，F5 重跑上次算法，Esc 停止。</p>
                """)

                add_tab("面板与主题", """
                <h2>五、面板、主题与界面</h2>
                <ul>
                    <li><b>Ctrl+L：</b>算法面板。</li>
                    <li><b>Ctrl+P：</b>性质面板，展示连通性、树、完全图、二分图、欧拉性等。</li>
                    <li><b>Ctrl+M：</b>矩阵面板。</li>
                    <li><b>视图 → 配色皮肤：</b>暖阳橙、樱粉暖、曲园蓝、深色蓝。默认推荐暖阳橙。</li>
                    <li><b>Ctrl+0：</b>适应窗口，让整张图居中显示。</li>
                </ul>
                """)

                add_tab("常见问题", """
                <h2>六、常见问题</h2>
                <p><b>拖顶点是在移动还是连边？</b><br>普通拖拽到空白是移动；拖到目标点附近磁吸连边；按住 Shift 可强制连边。</p>
                <p><b>算法提示需要源点？</b><br>右键顶点选择“设为算法源点”。</p>
                <p><b>模板太大看不见？</b><br>点击“⊞ 适应”或按 Ctrl+0。</p>
                <p><b>动画颜色怎么看？</b><br>绿色通常代表最终/确定，黄色代表候选/松弛，橙色代表当前重点，红色代表错误或负环。</p>
                """)

                buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
                buttons.rejected.connect(dlg.reject)
                layout.addWidget(buttons)
                dlg.exec()

    def _show_shortcut_reference(self):
        """显示快捷键速查表"""
        text = (
            "<h2 style='color:#1A5BA8;'>⌨ 快捷键速查表</h2>"
            "<hr>"
            "<h3 style='color:#1A5BA8;'>编辑模式切换（极简3模式）</h3>"
            "<table style='width:100%;border-collapse:collapse;'>"
            "<tr><td style='width:25%;'><b>V</b></td><td style='width:25%;'>🧠 智能模式</td>"
            "<td style='width:25%;'><b>D</b></td><td>🗑 删除模式</td></tr>"
            "<tr><td><b>H</b></td><td>✋ 平移模式</td><td></td><td></td></tr>"
            "</table>"
            "<h3 style='color:#1A5BA8;'>编辑操作</h3>"
            "<table style='width:100%;border-collapse:collapse;'>"
            "<tr><td style='width:25%;'><b>Ctrl+Z</b></td><td style='width:25%;'>撤销</td>"
            "<td style='width:25%;'><b>Ctrl+Y</b></td><td>重做</td></tr>"
            "<tr><td><b>Ctrl+Shift+Z</b></td><td>重做(备选)</td>"
            "<td><b>Delete</b></td><td>删除选中</td></tr>"
            "<tr><td><b>Ctrl+A</b></td><td>全选顶点</td>"
            "<td><b>Ctrl+Shift+A</b></td><td>全选边</td></tr>"
            "<tr><td><b>F2</b></td><td>重命名选中顶点</td><td></td><td></td></tr>"
            "</table>"
            "<h3 style='color:#1A5BA8;'>视图与面板</h3>"
            "<table style='width:100%;border-collapse:collapse;'>"
            "<tr><td style='width:25%;'><b>Ctrl+G</b></td><td style='width:25%;'>切换网格</td>"
            "<td style='width:25%;'><b>Ctrl+Shift+G</b></td><td>切换吸附</td></tr>"
            "<tr><td><b>Ctrl+L</b></td><td>算法面板</td>"
            "<td><b>Ctrl+P</b></td><td>性质面板</td></tr>"
            "<tr><td><b>Ctrl+M</b></td><td>矩阵/画布切换</td>"
            "<td><b>Ctrl+0</b></td><td>适应窗口</td></tr>"
            "<tr><td><b>F11</b></td><td>全屏切换</td>"
            "<td><b>Ctrl+滚轮</b></td><td>缩放</td></tr>"
            "</table>"
            "<h3 style='color:#1A5BA8;'>算法动画控制</h3>"
            "<table style='width:100%;border-collapse:collapse;'>"
            "<tr><td style='width:25%;'><b>F5</b></td><td style='width:25%;'>运行上次算法</td>"
            "<td style='width:25%;'><b>Esc</b></td><td>停止算法</td></tr>"
            "<tr><td><b>Space</b></td><td>播放/暂停</td>"
            "<td><b>← →</b></td><td>上/下一步</td></tr>"
            "<tr><td><b>1</b></td><td>0.5x 速度</td><td><b>2</b></td><td>1.0x 速度</td></tr>"
            "<tr><td><b>3</b></td><td>2.0x 速度</td><td><b>4</b></td><td>4.0x 速度</td></tr>"
            "</table>"
            "<h3 style='color:#1A5BA8;'>布局</h3>"
            "<table style='width:100%;border-collapse:collapse;'>"
            "<tr><td style='width:25%;'><b>Ctrl+Shift+F</b></td><td style='width:25%;'>力导向布局</td>"
            "<td style='width:25%;'><b>Ctrl+Shift+C</b></td><td>圆形布局</td></tr>"
            "</table>"
            "<h3 style='color:#1A5BA8;'>文件操作</h3>"
            "<table style='width:100%;border-collapse:collapse;'>"
            "<tr><td style='width:25%;'><b>Ctrl+N</b></td><td style='width:25%;'>新建</td>"
            "<td style='width:25%;'><b>Ctrl+O</b></td><td>打开</td></tr>"
            "<tr><td><b>Ctrl+S</b></td><td>保存</td>"
            "<td><b>Ctrl+Q</b></td><td>退出</td></tr>"
            "</table>"
            "<h3 style='color:#1A5BA8;'>帮助</h3>"
            "<table style='width:100%;border-collapse:collapse;'>"
            "<tr><td style='width:25%;'><b>F1</b></td><td style='width:25%;'>快捷键速查</td>"
            "<td style='width:25%;'><b>Shift+F1</b></td><td>操作指南</td></tr>"
            "</table>"
        )
        QMessageBox.information(self, "⌨ 快捷键速查表 (F1)", text)

    def _show_construction_guide(self):
        """显示图构造操作指南（内嵌帮助）"""
        guide_text = (
            "<h2 style='color:#1A5BA8;'>📖 GraphLab Edu · 图构造操作指南</h2>"
            "<p><i>曲阜师范大学 · 离散数学实验室</i></p>"
            "<hr>"
            "<h3 style='color:#1A5BA8;'>🖱️ 一、拖拽交互构造图</h3>"
            "<table style='width:100%;border-collapse:collapse;'>"
            "<tr><td style='width:50%;padding:4px;'><b>双击空白画布</b></td>"
            "<td>创建新顶点（默认标签自动递增 A-B-C...）</td></tr>"
            "<tr><td><b>拖拽顶点</b></td>"
            "<td>移动顶点到任意位置，关联边自动跟随</td></tr>"
            "<tr><td><b>拖拽顶点 → 另一顶点</b></td>"
            "<td>创建边（默认跟随当前图的有向/无向属性）</td></tr>"
            "<tr><td><b>Ctrl + 点击</b></td><td>多选顶点/边</td></tr>"
            "<tr><td><b>Delete 键</b></td><td>删除选中元素</td></tr>"
            "</table>"
            "<h3 style='color:#1A5BA8;'>✏️ 二、编辑元素属性</h3>"
            "<table style='width:100%;border-collapse:collapse;'>"
            "<tr><td style='width:50%;padding:4px;'><b>双击顶点</b></td>"
            "<td>弹窗修改顶点名称</td></tr>"
            "<tr><td><b>双击边</b></td>"
            "<td>弹窗修改边的权重（支持小数）</td></tr>"
            "<tr><td><b>右键顶点</b></td>"
            "<td>改名 / 设为源点汇点 / 改变颜色 / 删除</td></tr>"
            "<tr><td><b>右键边</b></td>"
            "<td>修改权重 / 删除</td></tr>"
            "<tr><td><b>右键空白</b></td>"
            "<td>添加顶点 / 撤销 / 重做 / 自动布局 / 清空</td></tr>"
            "</table>"
            "<h3 style='color:#1A5BA8;'>🧩 三、矩阵编辑器构造</h3>"
            "<table style='width:100%;border-collapse:collapse;'>"
            "<tr><td style='width:50%;padding:4px;'><b>矩阵面板输入</b></td>"
            "<td>直接在表格中输入 0/1（邻接矩阵）或权值</td></tr>"
            "<tr><td><b>点击「应用到图」</b></td>"
            "<td>将矩阵内容同步到画布</td></tr>"
            "<tr><td><b>切换矩阵类型</b></td>"
            "<td>下拉选择：邻接/权值/拉普拉斯矩阵</td></tr>"
            "</table>"
            "<h3 style='color:#1A5BA8;'>📋 四、从模板快速创建</h3>"
            "<table style='width:100%;border-collapse:collapse;'>"
            "<tr><td><b>菜单: 图 → 从模板创建</b></td>"
            "<td>选择 K_n / C_n / P_n / W_n / 二分图 / Peterson / 网格等</td></tr>"
            "</table>"
            "<h3 style='color:#1A5BA8;'>📂 五、文件导入</h3>"
            "<table style='width:100%;border-collapse:collapse;'>"
            "<tr><td><b>菜单: 文件 → 打开</b></td>"
            "<td>支持 JSON / GraphML / CSV邻接矩阵 / CSV边列表 格式</td></tr>"
            "</table>"
            "<h3 style='color:#1A5BA8;'>⌨ 六、快捷键速查</h3>"
            "<table style='width:100%;border-collapse:collapse;'>"
            "<tr><td style='width:33%;'><b>Ctrl+Z</b></td>"
            "<td style='width:33%;'>撤销</td><td><b>Ctrl+Y</b></td><td>重做</td></tr>"
            "<tr><td><b>F5</b></td><td>重新运行上次算法</td>"
            "<td><b>Space</b></td><td>播放/暂停动画</td></tr>"
            "<tr><td><b>← / →</b></td><td>上一步/下一步</td>"
            "<td><b>Esc</b></td><td>停止算法</td></tr>"
            "<tr><td><b>Delete</b></td><td>删除选中</td>"
            "<td><b>Ctrl+滚轮</b></td><td>缩放画布</td></tr>"
            "</table>"
            "<h2 style='color:#1A5BA8;'>🧠 统一智能模式 — 三种操作合一</h2>"
            "<p>默认即智能模式，无需频繁切换：</p>"
            "<table style='width:100%;border-collapse:collapse;'>"
            "<tr><td style='width:35%;padding:4px;'><b>双击空白</b></td>"
            "<td>创建新顶点（标签 A→B→C...）</td></tr>"
            "<tr><td><b>拖拽顶点到空白</b></td>"
            "<td>移动顶点位置，关联边实时跟随</td></tr>"
            "<tr><td><b>拖拽顶点到另一顶点</b></td>"
            "<td>创建边（磁吸提示 + 目标脉冲高亮）</td></tr>"
            "<tr><td><b>单击顶点/边</b></td><td>选中（Ctrl+单击多选）</td></tr>"
            "<tr><td><b>Delete</b></td><td>删除选中元素</td></tr>"
            "</table>"
            "<h3 style='color:#1A5BA8;'>🗑 删除模式 / ✋ 平移模式</h3>"
            "<table style='width:100%;border-collapse:collapse;'>"
            "<tr><td style='width:35%;'><b>按 D 切换删除</b></td>"
            "<td>点击任意顶点/边直接删除</td></tr>"
            "<tr><td><b>按 H 切换平移</b></td>"
            "<td>拖拽平移整个画布视图</td></tr>"
            "<tr><td><b>按 V 回到智能模式</b></td>"
            "<td>默认模式，覆盖所有常用操作</td></tr>"
            "</table>"
        )
        QMessageBox.information(self, "图构造操作指南（F1快捷键）", guide_text)

    def _show_about(self):
        QMessageBox.about(
            self, f"关于 {APP_NAME}",
            f"<h2 style='color:#1A5BA8;'>{APP_NAME} v{APP_VERSION}</h2>"
            f"<p><b>离散数学图论教学平台</b></p>"
            f"<p>基于 PyQt6 + NetworkX 构建</p>"
            f"<p>覆盖 30+ 种图论算法的交互式教学工具</p>"
            f"<hr>"
            f"<p style='color:#64748B;'><b>曲阜师范大学 · 人工智能与程序设计实验室</b></p>"
            f"<p style='color:#64748B;'>版权所有 © 2026 Qufu Normal University</p>"
            f"<p style='color:#64748B;'>人工智能与程序设计实验室 · 图论教学研究组</p>"
        )

    def closeEvent(self, event):
        self._config.save_window_state(
            self.saveGeometry(), self.saveState()
        )
        super().closeEvent(event)
