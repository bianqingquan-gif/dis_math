"""图元素定义：顶点 Vertex 和边 Edge"""
from dataclasses import dataclass, field
from typing import Optional
from PyQt6.QtGui import QColor
from src.utils.constants import (
    VERTEX_DEFAULT_FILL, VERTEX_DEFAULT_BORDER,
    EDGE_DEFAULT_COLOR, VERTEX_DEFAULT_RADIUS
)


@dataclass
class Vertex:
    """顶点数据类"""
    id: str                                     # 唯一标识 (UUID)
    label: str = ""                             # 显示标签
    x: float = 0.0                              # 画布X坐标
    y: float = 0.0                              # 画布Y坐标
    color: QColor = field(default_factory=lambda: QColor(VERTEX_DEFAULT_FILL))
    border_color: QColor = field(default_factory=lambda: QColor(VERTEX_DEFAULT_BORDER))
    radius: float = VERTEX_DEFAULT_RADIUS
    selected: bool = False
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "label": self.label,
            "x": self.x,
            "y": self.y,
            "color": self.color.name(),
            "border_color": self.border_color.name(),
            "radius": self.radius,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Vertex":
        return cls(
            id=data["id"],
            label=data.get("label", ""),
            x=data.get("x", 0.0),
            y=data.get("y", 0.0),
            color=QColor(data.get("color", "#4A90D9")),
            border_color=QColor(data.get("border_color", "#2C5F8A")),
            radius=data.get("radius", VERTEX_DEFAULT_RADIUS),
            metadata=data.get("metadata", {}),
        )

    def copy(self) -> "Vertex":
        return Vertex(
            id=self.id,
            label=self.label,
            x=self.x,
            y=self.y,
            color=QColor(self.color),
            border_color=QColor(self.border_color),
            radius=self.radius,
            selected=self.selected,
            metadata=dict(self.metadata),
        )


@dataclass
class Edge:
    """边数据类"""
    source: str                                 # 源顶点ID
    target: str                                 # 目标顶点ID
    weight: float = 1.0                         # 权重
    directed: bool = False                      # 是否有向
    color: QColor = field(default_factory=lambda: QColor(EDGE_DEFAULT_COLOR))
    style: int = 1                              # EdgeStyle枚举值
    width: float = 1.5
    selected: bool = False
    metadata: dict = field(default_factory=dict)

    @property
    def key(self) -> tuple:
        """边的唯一标识 (source, target)"""
        return (self.source, self.target)

    def to_dict(self) -> dict:
        return {
            "source": self.source,
            "target": self.target,
            "weight": self.weight,
            "directed": self.directed,
            "color": self.color.name(),
            "style": self.style,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Edge":
        return cls(
            source=data["source"],
            target=data["target"],
            weight=data.get("weight", 1.0),
            directed=data.get("directed", False),
            color=QColor(data.get("color", "#666666")),
            style=data.get("style", 1),
            metadata=data.get("metadata", {}),
        )

    def copy(self) -> "Edge":
        return Edge(
            source=self.source,
            target=self.target,
            weight=self.weight,
            directed=self.directed,
            color=QColor(self.color),
            style=self.style,
            width=self.width,
            selected=self.selected,
            metadata=dict(self.metadata),
        )
