"""欢迎轮播图 —— 空画布时展示的交互式引导卡片"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QScrollArea, QSizePolicy, QGraphicsDropShadowEffect
)
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, pyqtProperty, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPixmap, QPainter, QPen, QBrush, QLinearGradient


class CarouselCard(QFrame):
    """单张轮播卡片"""

    clicked = None

    def __init__(self, title: str, subtitle: str, icon: str = "📐",
                 btn_text: str = "开始", callback=None):
        super().__init__()
        self.setObjectName("carouselCard")
        self.setFixedSize(300, 200)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._callback = callback

        # 阴影效果
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 30))
        shadow.setOffset(0, 4)
        self.setGraphicsEffect(shadow)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(10)

        # 图标
        icon_label = QLabel(icon)
        icon_label.setFont(QFont("Segoe UI Emoji", 36))
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon_label)

        # 标题
        title_label = QLabel(title)
        title_label.setFont(QFont("Microsoft YaHei", 13))
        title_label.setStyleSheet("color:#1A5BA8;font-weight:bold;")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setWordWrap(True)
        layout.addWidget(title_label)

        # 副标题
        sub_label = QLabel(subtitle)
        sub_label.setFont(QFont("Microsoft YaHei", 10))
        sub_label.setStyleSheet("color:#64748B;")
        sub_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub_label.setWordWrap(True)
        layout.addWidget(sub_label, 1)

        # 按钮
        btn = QPushButton(btn_text)
        btn.setObjectName("carouselBtn")
        btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #1A5BA8, stop:1 #2563EB);
                color: white; border: none; border-radius: 20px;
                padding: 10px 32px; font-size: 13px; font-weight: bold;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #2563EB, stop:1 #3B82F6);
            }
        """)
        if callback:
            btn.clicked.connect(callback)
        layout.addWidget(btn, alignment=Qt.AlignmentFlag.AlignCenter)

    def mousePressEvent(self, event):
        if self._callback:
            self._callback()
        super().mousePressEvent(event)


class WelcomeCarousel(QWidget):
    """轮播图容器 —— 多张卡片自动轮播"""

    build_graph_requested = pyqtSignal()
    template_requested = pyqtSignal()
    algorithm_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(320)
        self._cards = []
        self._current_index = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._next_slide)
        self._timer.setInterval(4000)
        self._paused = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 8)
        layout.setSpacing(16)

        # 标题
        header = QLabel("🧠 GraphLab Edu · 图论智能教学平台")
        header.setFont(QFont("Microsoft YaHei", 16))
        header.setStyleSheet("color:#1A5BA8;font-weight:bold;")
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(header)

        welcome = QLabel("曲阜师范大学 · 离散数学实验室  |  三种操作合一，无需切换模式")
        welcome.setFont(QFont("Microsoft YaHei", 11))
        welcome.setStyleSheet("color:#64748B;")
        welcome.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(welcome)

        # 卡片区（水平布局3张卡片）
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(20)
        cards_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addLayout(cards_layout)

        # ── 构建3张固定卡片 ──
        card1 = CarouselCard(
            "📐 构建图模型",
            "双击空白建顶点\n拖到顶点磁吸连边\nShift拖拽=自主连边",
            "📐", "开始建图",
            callback=self.build_graph_requested.emit
        )
        card2 = CarouselCard(
            "📋 模板快速加载",
            "Kₙ · Cₙ · Pₙ · Wₙ\nDijkstra示例 · MST示例\n14种教学模板一键加载",
            "📋", "从模板创建",
            callback=self.template_requested.emit
        )
        card3 = CarouselCard(
            "🚀 运行算法演示",
            "30+种图论算法\n逐步动画 + 高亮讲解\nPlay/Pause 全程可控",
            "🚀", "打开算法面板",
            callback=self.algorithm_requested.emit
        )

        cards_layout.addWidget(card1)
        cards_layout.addWidget(card2)
        cards_layout.addWidget(card3)
        self._cards = [card1, card2, card3]

        # 指示器圆点
        dots_layout = QHBoxLayout()
        dots_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        dots_layout.setSpacing(10)
        self._dots = []
        for i in range(3):
            dot = QLabel("●")
            dot.setFont(QFont("Arial", 10))
            dot.setStyleSheet(
                "color:#1A5BA8;font-size:14px;" if i == 0
                else "color:#CBD5E1;font-size:14px;"
            )
            dots_layout.addWidget(dot)
            self._dots.append(dot)
        layout.addLayout(dots_layout)

        # 快捷键提示条
        tips = QLabel("⌨ 快捷键: V=智能 · Shift拖拽=自主连边 · Ctrl+F1=完整教程 · Space=播放 · F5=重跑")
        tips.setFont(QFont("Microsoft YaHei", 10))
        tips.setStyleSheet("color:#94A3B8;background-color:#F8FAFC;"
                          "border-radius:10px;padding:8px 16px;")
        tips.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(tips)

        self._timer.start()

    def _next_slide(self):
        """自动切换到下一张卡片（高亮）"""
        self._current_index = (self._current_index + 1) % 3
        for i, dot in enumerate(self._dots):
            dot.setStyleSheet(
                "color:#1A5BA8;font-size:14px;" if i == self._current_index
                else "color:#CBD5E1;font-size:14px;"
            )
        # 高亮当前卡片
        for i, card in enumerate(self._cards):
            if i == self._current_index:
                card.setStyleSheet(
                    "#carouselCard { background-color:#FFFFFF;"
                    "border:2px solid #1A5BA8;border-radius:16px; }"
                )
            else:
                card.setStyleSheet(
                    "#carouselCard { background-color:#FFFFFF;"
                    "border:2px solid #E2E8F0;border-radius:16px; }"
                )

    def pause(self):
        self._timer.stop()

    def resume(self):
        self._timer.start()

# ── 样式 ──
CARD_QSS = """
#carouselCard {
    background-color: #FFFFFF;
    border: 2px solid #E2E8F0;
    border-radius: 16px;
}
#carouselCard:hover {
    border-color: #1A5BA8;
}
"""
