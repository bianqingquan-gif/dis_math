"""
GraphLab Edu - 离散数学图论教学平台
程序入口
"""
import sys
import os

# Windows 多版本兼容：优先使用软件 OpenGL，降低老显卡/远程桌面环境下 Qt 初始化失败概率。
os.environ.setdefault("QT_OPENGL", "software")
os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")
os.environ.setdefault("QT_AUTO_SCREEN_SCALE_FACTOR", "1")

# 确保能找到 src 模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QIcon

from src.ui.main_window import MainWindow
from src.utils.config import AppConfig
from src.utils.logger import setup_logger
from src.utils.paths import resource_path


def main():
    """程序入口函数"""
    # Windows 任务栏 AppUserModelID：让打包后任务栏/窗口图标稳定显示
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "QFNU.GraphLabEdu.DiscreteMath"
            )
        except Exception:
            pass

    # 高DPI支持
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("GraphLabEdu")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("DiscreteMathLab")

    icon_path = resource_path("icons", "app_icon.ico")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    # 全局字体
    font = QFont("Microsoft YaHei", 10)
    app.setFont(font)

    # 全局样式
    config = AppConfig()
    stylesheet = config.get_stylesheet()
    if stylesheet:
        app.setStyleSheet(stylesheet)

    # 日志
    setup_logger(config.get_log_path())

    # 启动主窗口
    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
