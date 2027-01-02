"""
测试数据加载器（支持 YAML 默认模式 与 PostgreSQL JSONB 数据库模式切换）

环境变量：
    DATA_SOURCE       数据源类型：yaml（默认） / db（PostgreSQL）
    TEST_ENV          目标环境名（如 dev / staging），默认读取 EnvManager 当前环境
    TEST_DATA_DB_URL  PostgreSQL 连接串（DATA_SOURCE=db 时必填，如 postgresql://user:pass@host:5432/db）
"""

import logging
import os
from typing import Any, Dict, Optional, Tuple

import yaml

logger = logging.getLogger(__name__)

DATA_ROOT = os.path.dirname(os.path.abspath(__file__))
_DB_ALIASES = {"db", "postgres", "postgresql"}
_DATASET_CACHE: Dict[Tuple[str, str, str], Dict[str, Any]] = {}


def load_yaml(relative_path: str) -> Any:
    """加载相对于 data/ 目录的 YAML 文件（保留向后兼容）"""
    filepath = os.path.join(DATA_ROOT, relative_path)
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"测试数据文件不存在: {filepath}")
    with open(filepath, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def clear_dataset_cache() -> None:
    """清空进程级数据集缓存（切换环境或单元测试时使用）"""
    _DATASET_CACHE.clear()


def _resolve_env(env: Optional[str]) -> str:
    if env and env.strip():
        return env.strip()
    env_var = os.getenv("TEST_ENV", "").strip()
    if env_var:
        return env_var
    from config.env_manager import EnvManager

    return EnvManager().current_env


def _resolve_data_source(data_source: Optional[str]) -> str:
    raw = (data_source if data_source is not None else os.getenv("DATA_SOURCE", "yaml")).strip().lower()
    if raw == "" or raw == "yaml":
        return "yaml"
    if raw in _DB_ALIASES:
        return "db"
    raise ValueError(f"不支持的数据源 DATA_SOURCE={raw!r}，仅支持 yaml 或 db/postgres/postgresql")


def _load_from_postgres(suite: str, env: str) -> Dict[str, Any]:
    db_url = os.getenv("TEST_DATA_DB_URL", "").strip()
    if not db_url:
        raise RuntimeError(
            "已启用 DATA_SOURCE=db，但未配置环境变量 TEST_DATA_DB_URL（例如 postgresql://qa_user:qa_pass@127.0.0.1:5432/qa_test）"
        )

    import psycopg

    with psycopg.connect(db_url, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT dataset_key, payload
                FROM test_datasets
                WHERE env = %s AND suite = %s AND enabled = TRUE
                ORDER BY dataset_key
                """,
                (env, suite),
            )
            rows = cur.fetchall()

    if not rows:
        raise LookupError(
            f"PostgreSQL test_datasets 中未找到 env={env!r}, suite={suite!r} 的启用数据；请先运行 python scripts/seed_test_data.py --env {env}"
        )

    dataset = {key: payload for key, payload in rows}
    logger.info("已从 PostgreSQL 加载测试数据集: env=%s suite=%s keys=%d", env, suite, len(dataset))
    return dataset


def load_dataset(
    suite: str,
    env: Optional[str] = None,
    data_source: Optional[str] = None,
    use_cache: bool = True,
) -> Dict[str, Any]:
    """
    统一读取业务测试数据集（默认走 YAML，设 DATA_SOURCE=db 时从 PostgreSQL 读取）。

    Args:
        suite: 数据集标识（不含 .yaml 后缀），例如 "web/saucedemo_cases"
        env: 环境名（dev / staging 等），仅 DB 模式按 env 过滤
        data_source: 显式覆盖 DATA_SOURCE（yaml / db）
        use_cache: 是否复用进程内缓存，避免多测试文件重复建连接查询
    """
    normalized_suite = suite[:-5] if suite.endswith(".yaml") else suite
    source = _resolve_data_source(data_source)
    target_env = _resolve_env(env)
    cache_key = (source, target_env, normalized_suite)

    if use_cache and cache_key in _DATASET_CACHE:
        return _DATASET_CACHE[cache_key]

    if source == "yaml":
        dataset = load_yaml(f"{normalized_suite}.yaml")
    else:
        dataset = _load_from_postgres(normalized_suite, target_env)

    if use_cache:
        _DATASET_CACHE[cache_key] = dataset
    return dataset
