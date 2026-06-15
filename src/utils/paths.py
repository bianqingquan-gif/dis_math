"""路径工具：兼容源码运行与 PyInstaller 打包运行。"""
from __future__ import annotations

import os
import sys


def app_root() -> str:
    """返回应用根目录；打包后指向 PyInstaller 解包目录。"""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return sys._MEIPASS
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def resource_path(*parts: str) -> str:
    """返回 resources 下资源绝对路径。"""
    return os.path.join(app_root(), "resources", *parts)