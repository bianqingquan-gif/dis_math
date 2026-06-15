"""数据导入导出模块 —— 支持多种图文件格式"""
import os
import json
import csv
import io
import numpy as np
from typing import Dict, List, Tuple, Optional

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QFileDialog, QMessageBox

from src.core.graph_model import GraphModel
from src.core.graph_elements import Vertex, Edge


class DataIO:
    """数据导入导出管理器 —— 全静态方法"""

    @staticmethod
    def import_from_file(file_path: str) -> GraphModel:
        """根据扩展名自动识别格式并导入"""
        ext = os.path.splitext(file_path)[1].lower()
        if ext == '.json':
            return DataIO.import_json(file_path)
        elif ext == '.graphml':
            return DataIO.import_graphml(file_path)
        elif ext == '.gexf':
            return DataIO.import_gexf(file_path)
        elif ext == '.gml':
            return DataIO.import_gml(file_path)
        elif ext == '.csv':
            return DataIO.import_csv_auto(file_path)
        elif ext in ('.dot', '.gv'):
            return DataIO.import_dot(file_path)
        elif ext == '.txt':
            return DataIO.import_text_matrix(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {ext}")

    @staticmethod
    def import_json(file_path: str) -> GraphModel:
        """导入自定义 JSON 格式"""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return GraphModel.from_dict(data)

    @staticmethod
    def import_graphml(file_path: str) -> GraphModel:
        """导入 GraphML 格式"""
        import networkx as nx
        g = nx.read_graphml(file_path)
        model = GraphModel()
        model.from_networkx(g)
        return model

    @staticmethod
    def import_gexf(file_path: str) -> GraphModel:
        """导入 GEXF 格式"""
        import networkx as nx
        g = nx.read_gexf(file_path)
        model = GraphModel()
        model.from_networkx(g)
        return model

    @staticmethod
    def import_gml(file_path: str) -> GraphModel:
        """导入 GML 格式"""
        import networkx as nx
        g = nx.read_gml(file_path)
        model = GraphModel()
        model.from_networkx(g)
        return model

    @staticmethod
    def import_csv_auto(file_path: str) -> GraphModel:
        """自动检测CSV格式（邻接矩阵 or 边列表）"""
        with open(file_path, 'r', encoding='utf-8') as f:
            first_line = f.readline().strip()
        lower = first_line.lower()
        # 第一列为空通常是带表头的邻接矩阵；source/from/u 通常是边列表
        if lower.startswith('source') or lower.startswith('from') or lower.startswith('u,'):
            return DataIO.import_csv_edge_list(file_path)
        else:
            return DataIO.import_csv_adjacency(file_path)

    @staticmethod
    def import_csv_adjacency(file_path: str) -> GraphModel:
        """导入 CSV 邻接矩阵"""
        matrix = []
        labels = []
        def _is_number(text: str) -> bool:
            try:
                float(text.strip())
                return True
            except ValueError:
                return False

        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            header = next(reader)
            header_values = [h.strip() for h in header if h.strip()]
            numeric_header = bool(header_values) and all(_is_number(h) for h in header_values)
            # 检测是否有行标签列
            has_row_labels = (not numeric_header and header and header[0].strip() == '')
            if numeric_header:
                labels = [chr(65 + i) if i < 26 else f"V{i}" for i in range(len(header_values))]
                matrix.append([float(v.strip()) if v.strip() else 0 for v in header[:len(labels)]])
            elif has_row_labels:
                labels = [h.strip() for h in header[1:] if h.strip()]
            else:
                labels = [h.strip() for h in header if h.strip()]

            for row in reader:
                if numeric_header:
                    vals = row[:len(labels)]
                elif has_row_labels:
                    vals = row[1:1+len(labels)]
                else:
                    vals = row[:len(labels)]
                matrix.append([float(v.strip()) if v.strip() else 0 for v in vals])

        n = len(labels)
        if n == 0:
            raise ValueError("CSV文件中没有找到顶点标签")

        m = np.array(matrix, dtype=float)
        if m.shape[0] < n:
            m = np.pad(m, ((0, n - m.shape[0]), (0, 0)))

        directed = any(abs(m[i][j] - m[j][i]) > 1e-9 for i in range(n) for j in range(n))
        weighted = any(m[i][j] not in (0, 1) for i in range(n) for j in range(n) if i != j)
        model = GraphModel(directed=directed, weighted=weighted)
        model.blockSignals(True)
        for i, label in enumerate(labels[:n]):
            model._vertices[label] = Vertex(id=label, label=label,
                                            x=100 + (i % 5) * 150,
                                            y=100 + (i // 5) * 150)
        for i in range(n):
            for j in range(n):
                if m[i][j] != 0 and i != j:
                    if not directed and j < i:
                        continue
                    model._edges[(labels[i], labels[j])] = Edge(
                        source=labels[i], target=labels[j],
                        weight=m[i][j], directed=directed)
        model.blockSignals(False)
        model.graph_changed.emit()
        return model

    @staticmethod
    def import_csv_edge_list(file_path: str) -> GraphModel:
        """导入 CSV 边列表"""
        from collections import OrderedDict
        vertices = OrderedDict()
        edges = []
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            header = next(reader)
            source_idx = 0
            target_idx = 1
            weight_idx = -1
            for i, h in enumerate(header):
                h_lower = h.strip().lower()
                if h_lower in ('source', 'from', 'u'):
                    source_idx = i
                elif h_lower in ('target', 'to', 'v'):
                    target_idx = i
                elif h_lower in ('weight', 'w', 'cost'):
                    weight_idx = i

            for row in reader:
                if len(row) < 2:
                    continue
                u = row[source_idx].strip()
                v = row[target_idx].strip()
                w = float(row[weight_idx]) if weight_idx >= 0 and weight_idx < len(row) and row[weight_idx].strip() else 1.0
                if u not in vertices:
                    vertices[u] = len(vertices)
                if v not in vertices:
                    vertices[v] = len(vertices)
                edges.append((u, v, w))

        model = GraphModel(directed=False, weighted=any(w != 1.0 for _, _, w in edges))
        model.blockSignals(True)
        n = len(vertices)
        for i, label in enumerate(vertices.keys()):
            x = 200 + 200 * (i - n/2) if n > 1 else 200
            y = 300 + 100 * (i % 3)
            model._vertices[label] = Vertex(id=label, label=label, x=x, y=y)
        for u, v, w in edges:
            model._edges[(u, v)] = Edge(source=u, target=v, weight=w, directed=False)
        model.blockSignals(False)
        model.graph_changed.emit()
        return model

    @staticmethod
    def import_text_matrix(file_path: str) -> GraphModel:
        """导入纯文本邻接矩阵（空格/制表符分隔）"""
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = [l.strip() for l in f if l.strip()]
        matrix = []
        for line in lines:
            row = [float(v) for v in line.split()]
            matrix.append(row)
        m = np.array(matrix, dtype=float)
        n = m.shape[0]
        if m.shape[0] != m.shape[1]:
            raise ValueError("文本矩阵必须是方阵")
        # 生成默认标签
        labels = [chr(65 + i) if i < 26 else f"V{i}" for i in range(n)]

        directed = any(abs(m[i][j] - m[j][i]) > 1e-9 for i in range(n) for j in range(n))
        weighted = any(m[i][j] not in (0, 1) for i in range(n) for j in range(n) if i != j)
        model = GraphModel(directed=directed, weighted=weighted)
        model.blockSignals(True)
        for i, label in enumerate(labels):
            model._vertices[label] = Vertex(id=label, label=label,
                                            x=100 + (i % 5) * 150,
                                            y=100 + (i // 5) * 150)
        for i in range(n):
            for j in range(n):
                if m[i][j] != 0 and i != j:
                    if not directed and j < i:
                        continue
                    model._edges[(labels[i], labels[j])] = Edge(
                        source=labels[i], target=labels[j],
                        weight=m[i][j], directed=directed)
        model.blockSignals(False)
        model.graph_changed.emit()
        return model

    @staticmethod
    def import_dot(file_path: str) -> GraphModel:
        """导入 Graphviz DOT 格式"""
        try:
            import networkx as nx
            g = nx.drawing.nx_pydot.read_dot(file_path)
            model = GraphModel()
            model.from_networkx(g)
            return model
        except ImportError:
            raise ImportError("需要安装 pydot 才能导入 DOT 文件: pip install pydot")

    # ================== 导出 ==================

    @staticmethod
    def export_to_file(model: GraphModel, file_path: str) -> None:
        ext = os.path.splitext(file_path)[1].lower()
        if ext == '.json':
            DataIO.export_json(model, file_path)
        elif ext == '.graphml':
            DataIO.export_graphml(model, file_path)
        elif ext == '.csv':
            DataIO.export_csv_edge_list(model, file_path)
        else:
            DataIO.export_json(model, file_path)

    @staticmethod
    def export_json(model: GraphModel, file_path: str) -> None:
        data = model.to_dict()
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    @staticmethod
    def export_graphml(model: GraphModel, file_path: str) -> None:
        import networkx as nx
        g = model.to_networkx()
        nx.write_graphml(g, file_path)

    @staticmethod
    def export_csv_edge_list(model: GraphModel, file_path: str) -> None:
        edges = model.get_all_edges()
        with open(file_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['source', 'target', 'weight'])
            for e in edges:
                writer.writerow([e.source, e.target, e.weight])

    @staticmethod
    def export_csv_adjacency(model: GraphModel, file_path: str) -> None:
        vertices = model.get_vertex_ids()
        labels = [model.get_vertex(v).label for v in vertices]
        with open(file_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([''] + labels)
            for i, u in enumerate(vertices):
                row = [labels[i]]
                for j, v in enumerate(vertices):
                    edge = model.get_edge(u, v)
                    if edge:
                        row.append(str(edge.weight))
                    elif i == j:
                        row.append('0')
                    else:
                        row.append('0')
                writer.writerow(row)

    @staticmethod
    def preview_file(file_path: str) -> Dict:
        """预览文件信息"""
        try:
            model = DataIO.import_from_file(file_path)
            return {
                'vertex_count': model.vertex_count(),
                'edge_count': model.edge_count(),
                'directed': model.directed,
                'weighted': model.weighted,
                'name': model.name,
            }
        except Exception as e:
            return {'error': str(e)}
