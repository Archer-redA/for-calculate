"""JSON 文件持久化存储 + 示例数据生成"""

import json
import os
from typing import List
from dao.models import Calculator, Component, ExclusiveGroup, ExclusiveOption, ItemType


STORAGE_FILENAME = "calculators.json"


def get_storage_path() -> str:
    """获取存储文件的完整路径（位于应用目录下）"""
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), STORAGE_FILENAME)


def load_calculators() -> List[Calculator]:
    """从 JSON 文件加载所有计算器，如果文件不存在则返回示例数据"""
    path = get_storage_path()
    if not os.path.exists(path):
        calculators = create_sample_calculators()
        save_calculators(calculators)
        return calculators

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return [Calculator.from_dict(d) for d in data]
    except (json.JSONDecodeError, KeyError, TypeError):
        # 文件损坏时返回示例数据
        calculators = create_sample_calculators()
        save_calculators(calculators)
        return calculators


def save_calculators(calculators: List[Calculator]):
    """将所有计算器保存到 JSON 文件"""
    path = get_storage_path()
    data = [c.to_dict() for c in calculators]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def export_calculator_to_file(calculator: Calculator, filepath: str):
    """导出单个计算器到指定 JSON 文件"""
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(calculator.to_dict(), f, ensure_ascii=False, indent=2)


def import_calculator_from_file(filepath: str) -> Calculator:
    """从 JSON 文件导入计算器"""
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    return Calculator.from_dict(data)


def create_sample_calculators() -> List[Calculator]:
    """创建内置示例计算器"""

    # ===== 示例1: 肉鸽游戏比赛计分 =====
    rogue_like = Calculator(
        name="肉鸽游戏比赛计分",
        description="民间肉鸽游戏比赛标准计分表",
        components=[
            # 基础关卡 - 普通部件
            Component(name="通过第一关", weight=10, item_type=ItemType.STANDARD),
            Component(name="通过第二关", weight=15, item_type=ItemType.STANDARD),
            Component(name="通过第三关", weight=20, item_type=ItemType.STANDARD),
            # 可累计部件
            Component(name="击败精英怪", weight=5, item_type=ItemType.STACKABLE),
            Component(name="收集金币", weight=1, item_type=ItemType.STACKABLE),
            # 条件依赖部件
            Component(name="发现隐藏房间", weight=0, item_type=ItemType.CONDITIONAL),
            Component(
                name="击败隐藏Boss",
                weight=50,
                item_type=ItemType.CONDITIONAL,
                prerequisite_id="",  # 稍后设置为"发现隐藏房间"的ID
            ),
            Component(
                name="获得隐藏圣物",
                weight=25,
                item_type=ItemType.CONDITIONAL,
                prerequisite_id="",  # 稍后设置
            ),
            # 击败最终Boss - 条件依赖"通过第三关"
            Component(
                name="击败最终Boss",
                weight=50,
                item_type=ItemType.CONDITIONAL,
                prerequisite_id="",  # 稍后设置
            ),
            Component(
                name="无伤击败Boss",
                weight=30,
                item_type=ItemType.CONDITIONAL,
                prerequisite_id="",  # 稍后设置为"击败最终Boss"的ID
            ),
        ],
        exclusive_groups=[
            ExclusiveGroup(
                name="选择挑战路线",
                required=True,
                options=[
                    ExclusiveOption(name="上路（高难度）", weight=30),
                    ExclusiveOption(name="中路（中等难度）", weight=20),
                    ExclusiveOption(name="下路（简单难度）", weight=10),
                ],
            ),
            ExclusiveGroup(
                name="角色选择",
                required=True,
                options=[
                    ExclusiveOption(name="战士", weight=5),
                    ExclusiveOption(name="法师", weight=5),
                    ExclusiveOption(name="射手", weight=5),
                ],
            ),
        ],
    )

    # 设置条件依赖关系（通过部件名称查找ID）
    def find_comp_id(calc: Calculator, name: str) -> str:
        for c in calc.components:
            if c.name == name:
                return c.id
        return ""

    hide_room_id = find_comp_id(rogue_like, "发现隐藏房间")
    pass_l3_id = find_comp_id(rogue_like, "通过第三关")
    boss_id = find_comp_id(rogue_like, "击败最终Boss")

    for c in rogue_like.components:
        if c.name == "击败隐藏Boss":
            c.prerequisite_id = hide_room_id
        elif c.name == "获得隐藏圣物":
            c.prerequisite_id = hide_room_id
        elif c.name == "击败最终Boss":
            c.prerequisite_id = pass_l3_id
        elif c.name == "无伤击败Boss":
            c.prerequisite_id = boss_id

    # 设置必选互斥组的默认选中
    for g in rogue_like.exclusive_groups:
        if g.required and g.options:
            g.selected_id = g.options[0].id

    # ===== 示例2: 厨艺大赛计分 =====
    cooking_contest = Calculator(
        name="厨艺大赛计分",
        description="民间厨艺比赛评分表",
        components=[
            Component(name="完成前菜", weight=10, item_type=ItemType.STANDARD),
            Component(name="完成主菜", weight=20, item_type=ItemType.STANDARD),
            Component(name="完成甜品", weight=15, item_type=ItemType.STANDARD),
            Component(name="摆盘精美", weight=5, item_type=ItemType.STANDARD),
            Component(name="获得观众投票", weight=2, item_type=ItemType.STACKABLE),
            Component(
                name="评委特别奖",
                weight=30,
                item_type=ItemType.CONDITIONAL,
                prerequisite_id="",  # 稍后设置
            ),
            Component(
                name="创意加分",
                weight=15,
                item_type=ItemType.CONDITIONAL,
                prerequisite_id="",  # 稍后设置
            ),
        ],
        exclusive_groups=[
            ExclusiveGroup(
                name="菜系主题",
                required=True,
                options=[
                    ExclusiveOption(name="中式料理", weight=0),
                    ExclusiveOption(name="西式料理", weight=0),
                    ExclusiveOption(name="融合料理", weight=10),
                ],
            ),
        ],
    )

    main_dish_id = find_comp_id(cooking_contest, "完成主菜")
    dessert_id = find_comp_id(cooking_contest, "完成甜品")
    # 评委特别奖需要完成主菜和甜品，这里设置主菜为前提（甜品用另一个条件部件的依赖）
    for c in cooking_contest.components:
        if c.name == "评委特别奖":
            c.prerequisite_id = main_dish_id
        elif c.name == "创意加分":
            c.prerequisite_id = dessert_id

    for g in cooking_contest.exclusive_groups:
        if g.required and g.options:
            g.selected_id = g.options[0].id

    return [rogue_like, cooking_contest]
