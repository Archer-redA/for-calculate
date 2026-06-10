"""计分引擎 —— 根据计算器运行时状态计算总分"""

from dao.models import Calculator, Component, ExclusiveGroup, ItemType
from typing import List, Tuple


class ScoreResult:
    """计分结果"""

    def __init__(self):
        self.total: float = 0.0
        self.standard_score: float = 0.0
        self.stackable_score: float = 0.0
        self.conditional_score: float = 0.0
        self.exclusive_score: float = 0.0
        self.total_items: int = 0
        self.checked_items: int = 0
        self.details: List[str] = []  # 每项得分的文字说明

    @property
    def progress(self) -> float:
        """已得分项占比（0~1）"""
        if self.total_items == 0:
            return 0.0
        return min(self.checked_items / self.total_items, 1.0)


def calculate_score(calculator: Calculator) -> ScoreResult:
    """计算指定计算器的总分"""
    result = ScoreResult()
    all_component_ids = {c.id for c in calculator.components}
    checked_ids = {c.id for c in calculator.components if c.checked}

    # 建立ID->Component的快速索引
    comp_map = {c.id: c for c in calculator.components}

    # 统计总部件数（所有部件 + 互斥组每个算一项）
    result.total_items = len(calculator.components) + sum(
        len(g.options) for g in calculator.exclusive_groups
    )

    # 1. 普通部件计分
    for comp in calculator.components:
        if comp.item_type != ItemType.STANDARD:
            continue
        if comp.checked:
            result.standard_score += comp.weight
            result.checked_items += 1
            result.details.append(f"✓ {comp.name}: +{comp.weight}")
        else:
            result.details.append(f"○ {comp.name}: 0")

    # 2. 可累计部件计分
    for comp in calculator.components:
        if comp.item_type != ItemType.STACKABLE:
            continue
        if comp.count > 0:
            score = comp.weight * comp.count
            result.stackable_score += score
            result.checked_items += 1
            result.details.append(
                f"✓ {comp.name}: +{score} ({comp.weight} × {comp.count})"
            )
        else:
            result.details.append(f"○ {comp.name}: 0")

    # 3. 条件依赖部件计分
    for comp in calculator.components:
        if comp.item_type != ItemType.CONDITIONAL:
            continue
        prerequisite_met = _is_prerequisite_met(comp, checked_ids, all_component_ids, comp_map)
        if comp.checked and prerequisite_met:
            result.conditional_score += comp.weight
            result.checked_items += 1
            result.details.append(f"✓ {comp.name}: +{comp.weight}")
        elif comp.checked and not prerequisite_met:
            # 前提未满足但被勾选了（不应该发生，防御性处理）
            result.details.append(f"⚠ {comp.name}: 前提未满足，不计分")
        else:
            status = "🔒" if not prerequisite_met else "○"
            result.details.append(f"{status} {comp.name}: 0")

    # 4. 互斥组计分
    for group in calculator.exclusive_groups:
        if group.selected_id:
            selected_option = None
            for opt in group.options:
                if opt.id == group.selected_id:
                    selected_option = opt
                    break
            if selected_option:
                result.exclusive_score += selected_option.weight
                result.checked_items += 1
                result.details.append(
                    f"✓ [{group.name}] {selected_option.name}: +{selected_option.weight}"
                )
            else:
                result.details.append(f"○ [{group.name}]: 未选择")
        else:
            result.details.append(f"○ [{group.name}]: 未选择")

    result.total = (
        result.standard_score
        + result.stackable_score
        + result.conditional_score
        + result.exclusive_score
    )
    return result


def _is_prerequisite_met(
    comp: Component,
    checked_ids: set,
    all_ids: set,
    comp_map: dict,
) -> bool:
    """检查部件的先决条件是否满足。递归检查依赖链。"""
    if not comp.prerequisite_id:
        return True  # 无前置条件

    prereq_id = comp.prerequisite_id
    if prereq_id not in all_ids:
        return True  # 前置部件不存在（可能被删除了），默认放行

    prereq_comp = comp_map.get(prereq_id)
    if prereq_comp is None:
        return True

    # 前置部件必须已勾选
    if not prereq_comp.checked:
        return False

    # 如果前置部件也有前置条件，递归检查
    if prereq_comp.prerequisite_id:
        return _is_prerequisite_met(prereq_comp, checked_ids, all_ids, comp_map)

    return True


def get_available_components(calculator: Calculator) -> List[Component]:
    """获取当前可用（前提已满足）的条件部件列表"""
    checked_ids = {c.id for c in calculator.components if c.checked}
    all_ids = {c.id for c in calculator.components}
    comp_map = {c.id: c for c in calculator.components}

    available = []
    for comp in calculator.components:
        if comp.item_type == ItemType.CONDITIONAL:
            if _is_prerequisite_met(comp, checked_ids, all_ids, comp_map):
                available.append(comp)
        else:
            available.append(comp)
    return available
