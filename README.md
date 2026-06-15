# GraphLab Edu

曲阜师范大学 · 离散数学图论教学平台。

## 运行

```powershell
.\.venv\Scripts\python.exe main.py
```

## 打包

```powershell
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean GraphLabEdu.spec
```

打包结果位于：`dist\GraphLabEdu\GraphLabEdu.exe`。
发布时请分发整个 `dist\GraphLabEdu` 文件夹，不能只复制单个 EXE，因为 `_internal` 中包含运行库和资源。

## 主要功能

- 鼠标拖拽构图、Shift 自主连边、磁吸连边。
- 矩阵输入、模板建图、多格式导入导出。
- DFS/BFS、最短路径、MST、拓扑排序、欧拉/哈密顿、着色、匹配、网络流等算法动画演示。
- 暖阳橙、樱粉暖、曲园蓝、深色蓝多主题皮肤。
- 内置完整使用教程。
