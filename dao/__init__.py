"""DAO 层 —— 数据模型、存储、计分引擎、组件注册表"""
from dao.models import (
    Calculator, Component, ExclusiveGroup, ExclusiveOption, ItemType,
)
from dao.storage import (
    load_calculators, save_calculators,
    export_calculator_to_file, import_calculator_from_file,
    create_sample_calculators,
)
from dao.score_engine import ScoreResult, calculate_score, get_available_components
