"""组件注册表 —— 为未来扩展新部件类型提供统一入口

添加新部件类型时，只需：
1. 在 ItemType 中新增枚举值（dao/models.py）
2. 在 COMPONENT_TYPE_INFO 中注册元信息
3. 在使用页面的 UseCanvas 中添加对应的 Widget 创建逻辑
"""

from dao.models import ItemType
from typing import List, Dict, Optional


# 每种部件类型的元信息
COMPONENT_TYPE_INFO: Dict[ItemType, Dict] = {
    ItemType.STANDARD: {
        "name": "普通部件",
        "description": "勾选即加分，最基础的计分项",
        "icon": "☑",
        "has_checkbox": True,
        "has_counter": False,
        "has_prerequisite": False,
    },
    ItemType.STACKABLE: {
        "name": "可累计部件",
        "description": "同一事件可发生多次，按次数累加计分",
        "icon": "🔢",
        "has_checkbox": False,
        "has_counter": True,
        "has_prerequisite": False,
    },
    ItemType.CONDITIONAL: {
        "name": "条件依赖部件",
        "description": "需先满足前置条件才可勾选计分",
        "icon": "🔒",
        "has_checkbox": True,
        "has_counter": False,
        "has_prerequisite": True,
    },
}


def get_type_name(item_type: ItemType) -> str:
    """获取部件类型的友好名称"""
    return COMPONENT_TYPE_INFO.get(item_type, {}).get("name", "未知类型")


def get_type_description(item_type: ItemType) -> str:
    """获取部件类型的描述"""
    return COMPONENT_TYPE_INFO.get(item_type, {}).get("description", "")


def get_type_icon(item_type: ItemType) -> str:
    """获取部件类型的图标"""
    return COMPONENT_TYPE_INFO.get(item_type, {}).get("icon", "?")


def register_component_type(item_type: ItemType, info: Dict):
    """动态注册新的部件类型（扩展入口）"""
    COMPONENT_TYPE_INFO[item_type] = info


def get_all_type_names() -> List[str]:
    """获取所有已注册的部件类型名称列表"""
    return [info["name"] for info in COMPONENT_TYPE_INFO.values()]
