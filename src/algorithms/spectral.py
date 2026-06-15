"""谱方法算法：邻接谱 / 拉普拉斯谱 / PageRank"""
import numpy as np
from typing import List, Dict, Tuple

from src.core.graph_model import GraphModel
from src.core.step_recorder import StepRecorder, AlgorithmResult
from src.algorithms.base import AlgorithmBase


class AdjacencySpectrum(AlgorithmBase):
    """邻接矩阵谱分析"""

    @staticmethod
    def name(): return "邻接矩阵谱分析"
    @staticmethod
    def name_en(): return "adjacency_spectrum"
    @staticmethod
    def description(): return "计算邻接矩阵的特征值，分析图的谱性质"
    @staticmethod
    def complexity(): return "O(V³)"
    @staticmethod
    def category(): return "谱方法"
    @staticmethod
    def chapter(): return 13

    def run(self, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        vertices = self.graph.get_vertex_ids()
        n = len(vertices)
        if n == 0:
            return self.make_result(False, "图中没有顶点")
        if n > 200:
            return self.make_result(False, f"顶点数{n}>200，谱计算可能较慢")

        # 构建邻接矩阵
        idx = {v: i for i, v in enumerate(vertices)}
        A = np.zeros((n, n))
        for e in self.graph.get_all_edges():
            i, j = idx[e.source], idx[e.target]
            A[i][j] = e.weight if self.graph.weighted else 1
            if not e.directed:
                A[j][i] = A[i][j]

        self.record_step(f"构建 {n}×{n} 邻接矩阵")

        # 计算特征值
        eigenvalues = np.linalg.eigvals(A)
        eigenvalues = sorted(eigenvalues.real, reverse=True)

        self.record_step("计算邻接矩阵的特征值")
        for i, ev in enumerate(eigenvalues[:min(10, n)]):
            self.record_step(f"λ{i+1} = {ev:.4f}")

        lambda1 = eigenvalues[0] if eigenvalues else 0
        avg_degree = sum(self.graph.get_degree(v) for v in vertices) / n if n > 0 else 0
        max_degree = max((self.graph.get_degree(v) for v in vertices), default=0)

        self.record_step(
            f"\n谱分析结果:",
            description_detail=
            f"最大特征值 λ₁ = {lambda1:.4f}\n"
            f"平均度 d_avg = {avg_degree:.2f}\n"
            f"最大度 Δ = {max_degree}\n"
            f"验证: d_avg ≤ λ₁ ≤ Δ → {avg_degree:.2f} ≤ {lambda1:.4f} ≤ {max_degree}"
            ,
            highlighted_vertices=vertices,
            vertex_labels_extra={v: f"deg={self.graph.get_degree(v)}" for v in vertices},
            data_snapshot={"lambda1": float(lambda1), "avg_degree": avg_degree, "max_degree": max_degree},
            duration_ms=1400,
        )

        self.recorder.finish_recording()
        return self.make_result(True,
            f"邻接谱分析完成，λ₁={lambda1:.4f}",
            {"eigenvalues": [float(e) for e in eigenvalues[:10]],
             "lambda1": float(lambda1), "avg_degree": avg_degree})


class LaplacianSpectrum(AlgorithmBase):
    """拉普拉斯矩阵谱分析"""

    @staticmethod
    def name(): return "拉普拉斯谱分析"
    @staticmethod
    def name_en(): return "laplacian_spectrum"
    @staticmethod
    def description(): return "计算拉普拉斯矩阵的特征值，包括Fiedler值"
    @staticmethod
    def complexity(): return "O(V³)"
    @staticmethod
    def category(): return "谱方法"
    @staticmethod
    def chapter(): return 13

    def run(self, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        vertices = self.graph.get_vertex_ids()
        n = len(vertices)
        if n == 0:
            return self.make_result(False, "图中没有顶点")
        if n > 200:
            return self.make_result(False, f"顶点数{n}>200，谱计算可能较慢")

        # 构建拉普拉斯矩阵 L = D - A
        idx = {v: i for i, v in enumerate(vertices)}
        L = np.zeros((n, n))
        for i, v in enumerate(vertices):
            L[i][i] = self.graph.get_degree(v)

        for e in self.graph.get_all_edges():
            i, j = idx[e.source], idx[e.target]
            w = e.weight if self.graph.weighted else 1
            L[i][j] -= w
            if not e.directed:
                L[j][i] -= w

        self.record_step(f"构建 {n}×{n} 拉普拉斯矩阵 L = D - A")

        eigenvalues = np.linalg.eigvals(L)
        eigenvalues = sorted(eigenvalues.real)

        self.record_step("计算拉普拉斯矩阵的特征值")
        for i, ev in enumerate(eigenvalues[:min(10, n)]):
            label = f"λ{i+1}"
            if i == 0:
                label += " (平凡特征值)"
            elif i == 1:
                label += " (Fiedler值/代数连通度)"
            self.record_step(f"{label} = {ev:.4f}")

        lambda2 = eigenvalues[1] if n > 1 else 0

        self.record_step(
            f"\n拉普拉斯谱分析结果:",
            description_detail=
            f"Fiedler值 λ₂ = {lambda2:.4f}\n"
            f"λ₂ > 0 → 图连通 ✓" if lambda2 > 1e-10 else
            f"λ₂ = 0 → 图不连通\n"
            f"λ₂ 越大，图越紧密连通"
            ,
            highlighted_vertices=vertices,
            vertex_labels_extra={v: f"deg={self.graph.get_degree(v)}" for v in vertices},
            data_snapshot={"fiedler_value": float(lambda2)},
            duration_ms=1400,
        )

        self.recorder.finish_recording()
        return self.make_result(True,
            f"Fiedler值(代数连通度) = {lambda2:.4f}",
            {"eigenvalues": [float(e) for e in eigenvalues[:10]],
             "fiedler_value": float(lambda2)})


class PageRankDemo(AlgorithmBase):
    """PageRank 算法演示"""

    @staticmethod
    def name(): return "PageRank"
    @staticmethod
    def name_en(): return "pagerank"
    @staticmethod
    def description(): return "迭代计算网页重要性排名"
    @staticmethod
    def complexity(): return "O(k·E)，k为迭代次数"
    @staticmethod
    def category(): return "谱方法"
    @staticmethod
    def chapter(): return 13
    @staticmethod
    def requires_directed(): return True

    def run(self, damping: float = 0.85, epsilon: float = 1e-6,
            max_iterations: int = 100, **params) -> AlgorithmResult:
        self.recorder.start_recording(self.name())
        self.reset_colors()

        vertices = self.graph.get_vertex_ids()
        n = len(vertices)
        if n == 0:
            return self.make_result(False, "图中没有顶点")

        self.record_step(f"PageRank: 阻尼系数d={damping}, ε={epsilon}")

        # 初始化
        pr = {v: 1.0 / n for v in vertices}

        self.record_step(f"初始化: 每个顶点的PR值 = 1/{n} = {1.0/n:.6f}")

        for iteration in range(max_iterations):
            new_pr = {v: (1 - damping) / n for v in vertices}

            for u in vertices:
                out_neighbors = self.graph.get_out_neighbors(u)
                out_degree = len(out_neighbors)

                if out_degree == 0:
                    # Dangling node
                    for v in vertices:
                        new_pr[v] += damping * pr[u] / n
                else:
                    share = damping * pr[u] / out_degree
                    for v in out_neighbors:
                        new_pr[v] += share

            # 检查收敛
            diff = max(abs(new_pr[v] - pr[v]) for v in vertices)
            pr = new_pr

            if iteration < 5 or iteration % 10 == 0:
                top = sorted(pr.items(), key=lambda x: x[1], reverse=True)[:5]
                self.record_step(
                    f"迭代{iteration+1}: diff={diff:.6f}",
                    data_snapshot={
                        "top5": [(self.graph.get_vertex(v).label, f"{p:.4f}") 
                                  for v, p in top],
                        "diff": diff,
                    },
                )

            if diff < epsilon:
                self.record_step(f"收敛于迭代{iteration+1}，diff={diff:.8f} < ε")
                break

        # 输出排名
        ranked = sorted(pr.items(), key=lambda x: x[1], reverse=True)
        self.record_step("\nPageRank排名:")
        for rank, (v, score) in enumerate(ranked, 1):
            self.record_step(
                f"  {rank}. {self.graph.get_vertex(v).label}: {score:.6f}",
                highlighted_vertices=[v],
                vertex_labels_extra={v: f"PR={score:.3f}"},
            )

        self.record_step(
            "PageRank 排名总览",
            highlighted_vertices=[v for v, _ in ranked],
            vertex_labels_extra={v: f"#{rank}\n{score:.3f}" for rank, (v, score) in enumerate(ranked, 1)},
            vertex_colors={
                v: ("#00C853" if rank == 1 else "#90CAF9")
                for rank, (v, score) in enumerate(ranked, 1)
            },
            data_snapshot={"pagerank": dict(pr)},
            duration_ms=1400,
        )

        self.recorder.finish_recording()
        return self.make_result(True,
            f"PageRank完成，{len(ranked)}个顶点",
            {"pagerank": pr, "ranked": ranked})
