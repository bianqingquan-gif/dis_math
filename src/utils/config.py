"""应用配置管理"""
import os
import json
from PyQt6.QtCore import QSettings, QByteArray
from src.utils.constants import APP_ORG, APP_NAME
from src.utils.paths import resource_path


class AppConfig:
    """全局配置管理器 —— 使用 QSettings 持久化"""

    THEME_OPTIONS = {
        "warm": "暖阳橙",
        "rose": "樱粉暖",
        "light": "曲园蓝",
        "dark": "深色蓝",
    }

    DEFAULT_CONFIG = {
        "theme": "warm",
        "language": "zh_CN",
        "animation_speed": 1.0,
        "auto_play": True,
        "show_grid": True,
        "snap_to_grid": False,
        "grid_size": 20,
        "vertex_default_radius": 22,
        "antialiasing": True,
        "max_recent_files": 10,
        "check_updates": True,
    }

    def __init__(self):
        self.settings = QSettings(APP_ORG, APP_NAME)
        self._ensure_defaults()

    def _ensure_defaults(self):
        for key, value in self.DEFAULT_CONFIG.items():
            if not self.settings.contains(key):
                self.settings.setValue(key, value)

    def get(self, key, default=None):
        value = self.settings.value(key, default)
        if isinstance(value, str) and value in ("true", "false"):
            return value == "true"
        return value

    def set(self, key, value):
        self.settings.setValue(key, value)

    def save_window_state(self, geometry: QByteArray, 
                          state: QByteArray) -> None:
        self.settings.setValue("window_geometry", geometry)
        self.settings.setValue("window_state", state)

    def restore_window_geometry(self) -> QByteArray:
        return self.settings.value("window_geometry", QByteArray())

    def restore_window_state(self) -> QByteArray:
        return self.settings.value("window_state", QByteArray())

    def add_recent_file(self, path: str) -> None:
        files = self.get_recent_files()
        if path in files:
            files.remove(path)
        files.insert(0, path)
        max_files = self.get("max_recent_files", 10)
        files = files[:max_files]
        self.settings.setValue("recent_files", json.dumps(files))

    def get_recent_files(self) -> list:
        data = self.settings.value("recent_files", "[]")
        try:
            return json.loads(data) if isinstance(data, str) else data
        except json.JSONDecodeError:
            return []

    def clear_recent_files(self) -> None:
        self.settings.setValue("recent_files", "[]")

    def get_log_path(self) -> str:
        log_dir = os.path.join(os.path.expanduser("~"), ".graphlab_edu", "logs")
        os.makedirs(log_dir, exist_ok=True)
        return os.path.join(log_dir, "app.log")

    def get_stylesheet(self) -> str:
        theme = self.get("theme", "light")
        style_file = resource_path("styles", f"{theme}.qss")
        if not os.path.exists(style_file):
            style_file = resource_path("styles", "warm.qss")
        if os.path.exists(style_file):
            with open(style_file, "r", encoding="utf-8") as f:
                return f.read()
        return ""

    def reset(self) -> None:
        self.settings.clear()
        self._ensure_defaults()
