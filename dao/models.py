"""数据模型定义"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import uuid


class ItemType(Enum):
    STANDARD = "standard"        # 普通复选框
    STACKABLE = "stackable"      # 可累计（数字微调器）
    CONDITIONAL = "conditional"  # 条件依赖（复选框 + 前置条件）


@dataclass
class Component:
    """单个部件"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    weight: float = 0.0
    item_type: ItemType = ItemType.STANDARD
    prerequisite_id: Optional[str] = None
    count: int = 0
    checked: bool = False
    # 拖拽布局坐标与尺寸
    x: float = 0.0
    y: float = 0.0
    w: float = 0.0   # 卡片宽度，0=默认
    h: float = 0.0   # 卡片高度，0=默认

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "weight": self.weight,
            "item_type": self.item_type.value,
            "prerequisite_id": self.prerequisite_id,
            "count": self.count,
            "checked": self.checked,
            "x": self.x,
            "y": self.y,
            "w": self.w,
            "h": self.h,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Component":
        return cls(
            id=d.get("id", str(uuid.uuid4())),
            name=d.get("name", ""),
            weight=d.get("weight", 0.0),
            item_type=ItemType(d.get("item_type", "standard")),
            prerequisite_id=d.get("prerequisite_id"),
            count=d.get("count", 0),
            checked=d.get("checked", False),
            x=d.get("x", 0.0),
            y=d.get("y", 0.0),
            w=d.get("w", 0.0),
            h=d.get("h", 0.0),
        )


@dataclass
class ExclusiveOption:
    """互斥组内的一个选项"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    weight: float = 0.0

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name, "weight": self.weight}

    @classmethod
    def from_dict(cls, d: dict) -> "ExclusiveOption":
        return cls(
            id=d.get("id", str(uuid.uuid4())),
            name=d.get("name", ""),
            weight=d.get("weight", 0.0),
        )


@dataclass
class ExclusiveGroup:
    """互斥事件组"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    required: bool = True
    options: list = field(default_factory=list)
    selected_id: Optional[str] = None
    x: float = 0.0
    y: float = 0.0
    w: float = 0.0
    h: float = 0.0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "required": self.required,
            "options": [o.to_dict() for o in self.options],
            "selected_id": self.selected_id,
            "x": self.x,
            "y": self.y,
            "w": self.w,
            "h": self.h,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "ExclusiveGroup":
        return cls(
            id=d.get("id", str(uuid.uuid4())),
            name=d.get("name", ""),
            required=d.get("required", True),
            options=[ExclusiveOption.from_dict(o) for o in d.get("options", [])],
            selected_id=d.get("selected_id"),
            x=d.get("x", 0.0),
            y=d.get("y", 0.0),
            w=d.get("w", 0.0),
            h=d.get("h", 0.0),
        )


@dataclass
class Calculator:
    """一个完整的计算器"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    components: list = field(default_factory=list)
    exclusive_groups: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "components": [c.to_dict() for c in self.components],
            "exclusive_groups": [g.to_dict() for g in self.exclusive_groups],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Calculator":
        return cls(
            id=d.get("id", str(uuid.uuid4())),
            name=d.get("name", ""),
            description=d.get("description", ""),
            components=[Component.from_dict(c) for c in d.get("components", [])],
            exclusive_groups=[ExclusiveGroup.from_dict(g) for g in d.get("exclusive_groups", [])],
        )

    def find_component(self, component_id: str) -> Optional[Component]:
        for c in self.components:
            if c.id == component_id:
                return c
        return None

    def find_exclusive_group(self, group_id: str) -> Optional[ExclusiveGroup]:
        for g in self.exclusive_groups:
            if g.id == group_id:
                return g
        return None

    def reset_runtime_state(self):
        for c in self.components:
            c.checked = False
            c.count = 0
        for g in self.exclusive_groups:
            g.selected_id = None
            if g.required and len(g.options) == 1:
                g.selected_id = g.options[0].id
