"""Server 层 —— 封装所有 DAO 调用，为前端提供干净的 API

前端（Form 层）只需与本层交互，不应直接 import dao.*。
"""

from typing import List, Optional

from dao.models import (
    Calculator, Component, ExclusiveGroup, ExclusiveOption, ItemType,
)
from dao.storage import (
    load_calculators, save_calculators,
    export_calculator_to_file, import_calculator_from_file,
    create_sample_calculators,
)
from dao.score_engine import ScoreResult, calculate_score, get_available_components
from dao.component_registry import (
    COMPONENT_TYPE_INFO, get_type_name, get_type_description,
    get_type_icon, get_all_type_names,
)


class CalculatorServer:
    """计算器服务 —— 前端唯一的 API 入口"""

    # ── 计算器 CRUD ──────────────────────────────────────────

    def load_calculators(self) -> List[Calculator]:
        """加载所有计算器（首次自动创建示例）"""
        return load_calculators()

    def save_calculators(self, calculators: List[Calculator]):
        """保存所有计算器到 JSON 文件"""
        save_calculators(calculators)

    def export_calculator(self, calculator: Calculator, filepath: str):
        """导出单个计算器为 JSON 文件"""
        export_calculator_to_file(calculator, filepath)

    def import_calculator(self, filepath: str) -> Calculator:
        """从 JSON 文件导入计算器"""
        return import_calculator_from_file(filepath)

    def create_sample_calculators(self) -> List[Calculator]:
        """生成内置示例计算器"""
        return create_sample_calculators()

    # ── 计分 ──────────────────────────────────────────────────

    def calculate_score(self, calculator: Calculator) -> ScoreResult:
        """计算指定计算器的当前总分"""
        return calculate_score(calculator)

    def get_available_components(self, calculator: Calculator) -> List[Component]:
        """获取当前可用的部件（前置条件已满足）"""
        return get_available_components(calculator)

    # ── 部件类型信息（组件注册表） ───────────────────────────

    def get_component_type_name(self, item_type: ItemType) -> str:
        """获取部件类型名称"""
        return get_type_name(item_type)

    def get_component_type_description(self, item_type: ItemType) -> str:
        """获取部件类型描述"""
        return get_type_description(item_type)

    def get_component_type_icon(self, item_type: ItemType) -> str:
        """获取部件类型图标"""
        return get_type_icon(item_type)

    def get_all_component_type_names(self) -> List[str]:
        """获取所有已注册的部件类型名称"""
        return get_all_type_names()

    def get_component_type_info(self) -> dict:
        """获取完整的部件类型注册信息"""
        return dict(COMPONENT_TYPE_INFO)
