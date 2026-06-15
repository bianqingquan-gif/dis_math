"""全局常量定义"""
from PyQt6.QtCore import QSettings

# ================== 应用信息 ==================
APP_NAME = "GraphLab Edu"
APP_VERSION = "1.0.0"
APP_ORG = "DiscreteMathLab"

# ================== 画布常量 ==================
CANVAS_DEFAULT_WIDTH = 5000
CANVAS_DEFAULT_HEIGHT = 5000
VERTEX_DEFAULT_RADIUS = 22
VERTEX_MIN_RADIUS = 10
VERTEX_MAX_RADIUS = 50
EDGE_DEFAULT_WIDTH = 1.5
EDGE_ARROW_SIZE = 10
EDGE_HIT_TOLERANCE = 8
SELF_LOOP_RADIUS = 30
SNAP_GRID_SIZE = 20

# ================== 动画常量 ==================
ANIMATION_DEFAULT_DURATION = 500
ANIMATION_MIN_DURATION = 100
ANIMATION_MAX_DURATION = 3000
SPEED_MULTIPLIERS = [0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0]
DEFAULT_SPEED_MULTIPLIER = 1.0
MAX_ANIMATION_STEPS = 1000

# ================== 图约束 ==================
MAX_VERTICES = 500
MAX_EDGES = 5000
MAX_HAMILTONIAN_VERTICES = 20
MAX_BACKTRACK_COLORING_VERTICES = 30
MAX_SPECTRAL_VERTICES = 200

# ================== 矩阵类型 ==================
from enum import Enum, auto

class MatrixType(Enum):
    ADJACENCY = "邻接矩阵"
    WEIGHT = "权值矩阵"
    INCIDENCE = "关联矩阵"
    LAPLACIAN = "拉普拉斯矩阵"
    NORMALIZED_LAP = "标准化拉普拉斯"
    DISTANCE = "距离矩阵"
    REACHABILITY = "可达性矩阵"

class EditMode(Enum):
    SMART = "智能模式"          # 统一模式：双击建点 / 拖顶点=移动 / 拖到另一顶点=建边
    DELETE = "删除模式"         # 点击顶点/边即删除
    PAN = "平移模式"            # 拖拽平移画布

class LayoutType(Enum):
    FORCE_DIRECTED = "力导向布局"
    CIRCULAR = "圆形布局"
    HIERARCHICAL = "分层布局"
    GRID = "网格布局"
    BIPARTITE = "二分图布局"
    TREE_RADIAL = "树形径向"
    SHELL = "同心圆布局"
    SPECTRAL = "谱布局"

class EdgeStyle(Enum):
    SOLID = 1
    DASHED = 2
    DOTTED = 3
    DASHDOT = 4

class VertexState(Enum):
    NORMAL = 0
    HOVERED = 1
    SELECTED = 2
    HIGHLIGHTED = 3
    PROCESSING = 4
    DISABLED = 5
    SOURCE = 6
    TARGET = 7
    CUT_VERTEX = 8
    MST_INCLUDED = 9

class EdgeState(Enum):
    NORMAL = 0
    HOVERED = 1
    SELECTED = 2
    HIGHLIGHTED = 3
    INACTIVE = 4
    TREE_EDGE = 5
    BACK_EDGE = 6
    FORWARD_EDGE = 7
    CROSS_EDGE = 8
    MST_EDGE = 9
    PATH_EDGE = 10
    MATCHED = 11
    UNMATCHED = 12
    CUT_EDGE = 13
    FLOW_EDGE = 14
    RESIDUAL_EDGE = 15
    AUGMENTING_PATH = 16

# ================== 颜色常量 ==================
from PyQt6.QtGui import QColor

# 顶点颜色
VERTEX_DEFAULT_FILL = QColor(26, 91, 168)          # #1A5BA8 曲园蓝
VERTEX_DEFAULT_BORDER = QColor(13, 59, 102)         # #0D3B66
VERTEX_HOVERED_FILL = QColor(107, 181, 255)       # #6BB5FF
VERTEX_SELECTED_BORDER = QColor(255, 107, 53)     # #FF6B35
VERTEX_VISITED_FILL = QColor(176, 196, 222)       # #B0C4DE
VERTEX_PROCESSING_FILL = QColor(255, 165, 0)      # #FFA500
VERTEX_SOURCE_FILL = QColor(0, 200, 83)           # #00C853
VERTEX_TARGET_FILL = QColor(255, 23, 68)          # #FF1744
VERTEX_CUT_FILL = QColor(220, 20, 60)             # #DC143C
VERTEX_MST_FILL = QColor(50, 205, 50)             # #32CD32

# 边颜色
EDGE_DEFAULT_COLOR = QColor(102, 102, 102)         # #666666
EDGE_TREE_COLOR = QColor(46, 125, 50)              # #2E7D32
EDGE_BACK_COLOR = QColor(198, 40, 40)              # #C62828
EDGE_FORWARD_COLOR = QColor(21, 101, 192)          # #1565C0
EDGE_CROSS_COLOR = QColor(230, 81, 0)              # #E65100
EDGE_MST_COLOR = QColor(0, 200, 83)                # #00C853
EDGE_PATH_COLOR = QColor(255, 214, 0)              # #FFD600
EDGE_MATCHED_COLOR = QColor(0, 200, 83)            # #00C853
EDGE_UNMATCHED_COLOR = QColor(189, 189, 189)       # #BDBDBD
EDGE_CUT_COLOR = QColor(255, 0, 0)                 # #FF0000
EDGE_FLOW_COLOR = QColor(33, 150, 243)             # #2196F3
EDGE_RESIDUAL_COLOR = QColor(255, 152, 0)          # #FF9800
EDGE_AUGMENT_PATH_COLOR = QColor(0, 188, 212)      # #00BCD4
EDGE_INACTIVE_COLOR = QColor(224, 224, 224)        # #E0E0E0

# 着色算法调色板（10色）
COLORING_PALETTE = [
    QColor(66, 133, 244),    # 蓝
    QColor(219, 68, 55),     # 红
    QColor(244, 180, 0),     # 黄
    QColor(15, 157, 88),     # 绿
    QColor(171, 71, 188),    # 紫
    QColor(255, 112, 67),    # 橙
    QColor(0, 172, 193),     # 青
    QColor(158, 157, 36),    # 橄榄
    QColor(121, 85, 72),     # 棕
    QColor(233, 30, 99),     # 粉
]

# 算法分类颜色
CATEGORY_COLORS = {
    "遍历": QColor(33, 150, 243),
    "最短路径": QColor(76, 175, 80),
    "最小生成树": QColor(255, 152, 0),
    "拓扑排序": QColor(156, 39, 176),
    "欧拉与哈密顿": QColor(0, 188, 212),
    "图着色": QColor(233, 30, 99),
    "匹配理论": QColor(255, 87, 34),
    "网络流": QColor(63, 81, 181),
    "连通性": QColor(121, 85, 72),
    "谱方法": QColor(96, 125, 139),
}

# 画布背景
CANVAS_BACKGROUND = QColor(250, 250, 250)
CANVAS_GRID_COLOR = QColor(224, 224, 224)
CANVAS_SELECTION_COLOR = QColor(255, 107, 53)
