"""
静态测试数据加载器
统一从 data/ 目录读取 YAML 测试数据文件
"""

import os
from typing import Any

import yaml

DATA_ROOT = os.path.dirname(os.path.abspath(__file__))


def load_yaml(relative_path: str) -> Any:
    """加载相对于 data/ 目录的 YAML 文件"""
    filepath = os.path.join(DATA_ROOT, relative_path)
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"测试数据文件不存在: {filepath}")
    with open(filepath, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)
