"""交互练习题系统"""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum

from PyQt6.QtCore import QObject, pyqtSignal


class QuestionType(Enum):
    SINGLE_CHOICE = "单选题"
    MULTIPLE_CHOICE = "多选题"
    TRUE_FALSE = "判断题"
    FILL_BLANK = "填空题"


@dataclass
class Question:
    id: str
    type: QuestionType
    chapter: int
    difficulty: int
    question_text: str
    options: List[str] = None
    correct_answer: Any = None
    explanation: str = ""


@dataclass
class QuizInfo:
    id: str
    title: str
    description: str
    chapter: int
    question_count: int
    difficulty: str


class QuizSystem(QObject):
    """练习题系统"""

    quiz_started = pyqtSignal(str, int)
    question_presented = pyqtSignal(int, str)
    answer_submitted = pyqtSignal(int, bool, str)
    quiz_finished = pyqtSignal(int, int, float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_quiz: List[Question] = []
        self._current_index: int = 0
        self._correct_count: int = 0
        self._answers: Dict[int, Any] = {}
        self._all_questions = self._build_question_bank()

    def get_all_quizzes(self) -> List[QuizInfo]:
        return [
            QuizInfo("q_basic", "图的基本概念", "图定义、分类、运算", 1, 10, "入门"),
            QuizInfo("q_traversal", "图的遍历", "DFS/BFS/边分类", 4, 8, "入门"),
            QuizInfo("q_shortest", "最短路径", "Dijkstra/Bellman-Ford/Floyd", 5, 10, "中级"),
            QuizInfo("q_mst", "最小生成树", "Prim/Kruskal算法", 6, 6, "中级"),
            QuizInfo("q_coloring", "图着色", "色数/四色定理/贪心着色", 9, 6, "中级"),
            QuizInfo("q_matching", "匹配理论", "匈牙利算法/稳定婚姻", 10, 6, "中级"),
            QuizInfo("q_flow", "网络流", "最大流/最小割", 11, 6, "高级"),
            QuizInfo("q_euler", "欧拉与哈密顿", "欧拉回路判定/Hierholzer", 8, 6, "中级"),
        ]

    def _build_question_bank(self) -> Dict[str, List[Question]]:
        """构建完整题库"""
        return {
            "q_basic": [
                Question("q1", QuestionType.SINGLE_CHOICE, 1, 1,
                    "一个无向图的顶点数为5，则其最多可以有多少条边？",
                    ["5", "10", "15", "20"], 1,
                    "完全图K_5有5个顶点，边数 = 5×4/2 = 10。"),
                Question("q2", QuestionType.SINGLE_CHOICE, 1, 1,
                    "以下哪个是简单图的定义？",
                    ["允许自环", "允许重边", "无自环且无重边", "必须有向"], 2,
                    "简单图不允许自环(loop)和重边(parallel edges)。"),
                Question("q3", QuestionType.TRUE_FALSE, 1, 1,
                    "树一定是二分图。", [], True,
                    "树是无环连通图，可以二着色，所以是二分图。"),
                Question("q4", QuestionType.SINGLE_CHOICE, 1, 2,
                    "握手定理的推论是：任何图中，奇度顶点的个数一定是？",
                    ["奇数", "偶数", "0", "无法确定"], 1,
                    "由Σdeg(v)=2|E|可知，奇度顶点个数必为偶数。"),
                Question("q5", QuestionType.SINGLE_CHOICE, 1, 2,
                    "完全二分图K_{3,4}有多少条边？",
                    ["7", "10", "12", "16"], 2,
                    "K_{m,n}的边数 = m×n = 3×4 = 12。"),
            ],
            "q_traversal": [
                Question("q6", QuestionType.SINGLE_CHOICE, 4, 1,
                    "BFS使用的数据结构是？",
                    ["栈", "队列", "优先队列", "堆"], 1,
                    "BFS使用队列(Queue)按层展开。"),
                Question("q7", QuestionType.SINGLE_CHOICE, 4, 1,
                    "DFS使用的数据结构是？",
                    ["队列", "优先队列", "栈（递归）", "哈希表"], 2,
                    "DFS使用栈（递归调用栈或显式栈）进行回溯。"),
                Question("q8", QuestionType.SINGLE_CHOICE, 4, 2,
                    "在无向图的BFS树中，同一层的顶点之间是否存在边？",
                    ["一定存在", "一定不存在", "可能存在", "只有树存在"], 1,
                    "在简单无向图的BFS树中，同一层内无边，否则会在BFS时被分到不同层。"),
            ],
            "q_shortest": [
                Question("q9", QuestionType.SINGLE_CHOICE, 5, 2,
                    "Dijkstra算法能否处理负权边？为什么？",
                    ["能", "不能，因为贪心策略会失效", "能但需要修改", "取决于图的大小"], 1,
                    "Dijkstra依赖于'已确定顶点的dist不会再变'，负权边可能破坏此性质。"),
                Question("q10", QuestionType.SINGLE_CHOICE, 5, 2,
                    "以下哪个算法可以检测负权环？",
                    ["Dijkstra", "Bellman-Ford", "Floyd-Warshall", "以上全部"], 1,
                    "Bellman-Ford在第|V|轮松弛后仍可更新dist，则存在负权环。Floyd也可通过D[i][i]<0检测。"),
                Question("q11", QuestionType.SINGLE_CHOICE, 5, 2,
                    "Floyd-Warshall算法的时间复杂度是？",
                    ["O(V²)", "O(V³)", "O(V·E)", "O(E log V)"], 1,
                    "Floyd-Warshall三重循环，每重O(V)，总O(V³)。"),
            ],
            "q_mst": [
                Question("q12", QuestionType.SINGLE_CHOICE, 6, 2,
                    "如果所有边权都互不相同，MST是否唯一？",
                    ["是，一定唯一", "不一定", "取决于顶点数", "取决于算法"], 0,
                    "若所有边权互异，则排序结果是确定的，MST唯一。"),
                Question("q13", QuestionType.SINGLE_CHOICE, 6, 2,
                    "Kruskal算法使用什么数据结构来检测环？",
                    ["栈", "优先队列", "并查集(Union-Find)", "哈希表"], 2,
                    "Kruskal使用并查集检测加入边后是否会形成环。"),
            ],
            "q_coloring": [
                Question("q14", QuestionType.TRUE_FALSE, 9, 2,
                    "四色定理说任何平面图都可以用4种颜色着色。", [], True,
                    "四色定理（1976年计算机辅助证明）：任何平面图χ(G) ≤ 4。"),
                Question("q15", QuestionType.SINGLE_CHOICE, 9, 2,
                    "贪心着色算法使用颜色的上界是？",
                    ["Δ(G)", "Δ(G)+1", "n", "χ(G)"], 1,
                    "贪心着色最多使用Δ(G)+1种颜色（每个顶点最多受Δ个邻居颜色限制）。"),
            ],
            "q_euler": [
                Question("q16", QuestionType.SINGLE_CHOICE, 8, 2,
                    "无向连通图存在欧拉回路的充要条件是？",
                    ["所有顶点度数为偶数", "恰好2个奇度顶点", "图是二分图", "图是完全图"], 0,
                    "欧拉回路充要条件：连通且所有顶点度数为偶数。"),
                Question("q17", QuestionType.TRUE_FALSE, 8, 3,
                    "哈密顿回路问题可以在多项式时间内判定。", [], False,
                    "哈密顿回路问题是NP完全的，目前没有多项式时间精确算法。"),
            ],
            "q_matching": [
                Question("q18", QuestionType.SINGLE_CHOICE, 10, 3,
                    "Kőnig定理说的是二分图中什么关系？",
                    ["最大匹配=最小顶点覆盖", "最大匹配=最大独立集",
                     "完美匹配=最小边覆盖", "最大匹配=色数"], 0,
                    "Kőnig定理：二分图中最大匹配的大小 = 最小顶点覆盖的大小。"),
            ],
            "q_flow": [
                Question("q19", QuestionType.SINGLE_CHOICE, 11, 3,
                    "最大流最小割定理说的是什么？",
                    ["最大流=最小割容量", "最大流=顶点数", "最小割=边数", "最大流=权和"], 0,
                    "最大流最小割定理：网络中最大流的值等于最小s-t割的容量。"),
                Question("q20", QuestionType.SINGLE_CHOICE, 11, 3,
                    "Edmonds-Karp算法相比Ford-Fulkerson的改进是？",
                    ["使用DFS找增广路径", "使用BFS找最短增广路径", "使用贪心算法", "使用动态规划"], 1,
                    "Edmonds-Karp使用BFS找最短增广路径，保证O(VE²)时间复杂度。"),
            ],
        }

    def load_quiz(self, quiz_id: str) -> None:
        self._current_quiz = self._all_questions.get(quiz_id, [])
        self._current_index = 0
        self._correct_count = 0
        self._answers.clear()

    def start_quiz(self) -> None:
        if self._current_quiz:
            self.quiz_started.emit(
                f"练习", len(self._current_quiz))
            self._present_question()

    def _present_question(self) -> None:
        if 0 <= self._current_index < len(self._current_quiz):
            q = self._current_quiz[self._current_index]
            self.question_presented.emit(
                self._current_index + 1, q.question_text)

    def get_current_question(self) -> Optional[Question]:
        if 0 <= self._current_index < len(self._current_quiz):
            return self._current_quiz[self._current_index]
        return None

    def submit_answer(self, answer: Any) -> bool:
        q = self.get_current_question()
        if not q:
            return False
        correct = (answer == q.correct_answer)
        if correct:
            self._correct_count += 1
        self._answers[self._current_index] = answer
        self.answer_submitted.emit(
            self._current_index + 1, correct, q.explanation)
        return correct

    def next_question(self) -> bool:
        self._current_index += 1
        if self._current_index >= len(self._current_quiz):
            self.quiz_finished.emit(
                self._correct_count, len(self._current_quiz),
                self._correct_count / max(len(self._current_quiz), 1))
            return False
        self._present_question()
        return True

    def get_progress(self):
        return (self._current_index + 1, len(self._current_quiz))

    def get_score(self) -> float:
        if not self._current_quiz:
            return 0.0
        return self._correct_count / len(self._current_quiz)

    def get_wrong_questions(self) -> List[Question]:
        wrong = []
        for i, q in enumerate(self._current_quiz):
            ans = self._answers.get(i)
            if ans is not None and ans != q.correct_answer:
                wrong.append(q)
        return wrong
