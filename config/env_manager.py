"""
环境配置管理器
从 YAML 文件加载环境配置
"""

import logging
import os
from typing import Any, Dict

import yaml

logger = logging.getLogger(__name__)


class EnvManager:
    """环境配置管理器 - 单例模式（支持 reset/reload 以便测试隔离）"""

    _instance = None
    _config: Dict[str, Any] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._config:
            self._config = self._load_config()

    @classmethod
    def reset(cls) -> None:
        """重置单例缓存，便于切换环境或单元测试"""
        cls._config = {}
        cls._instance = None

    def reload(self) -> Dict[str, Any]:
        """重新从磁盘加载环境配置"""
        self._config = self._load_config()
        return self._config

    def _load_config(self) -> Dict[str, Any]:
        """加载环境配置（优先级: TEST_ENV > browser.yaml > dev）"""
        env = os.getenv("TEST_ENV", "").strip() or None
        if env:
            logger.info("使用环境变量 TEST_ENV: %s", env)
        else:
            settings_dir = os.path.join(os.path.dirname(__file__), "settings")
            browser_file = os.path.join(settings_dir, "browser.yaml")
            if os.path.exists(browser_file):
                with open(browser_file, "r", encoding="utf-8") as f:
                    cfg = yaml.safe_load(f) or {}
                env = (cfg.get("env") or "").strip() or None
                if env:
                    logger.info("从 browser.yaml 读取 env: %s", env)
            else:
                logger.warning("%s 不存在，使用默认环境 dev", browser_file)

        if not env:
            env = "dev"
            logger.info("未配置 env，使用默认值: %s", env)

        config_dir = os.path.join(os.path.dirname(__file__), "environments")
        config_file = os.path.join(config_dir, f"{env}.yaml")

        if not os.path.exists(config_file):
            logger.warning("环境配置 %s 不存在，回退到 dev 环境", config_file)
            config_file = os.path.join(config_dir, "dev.yaml")

        with open(config_file, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f) or {}

        logger.info("当前环境: %s", config.get("description", env))
        return config

    @property
    def current_env(self) -> str:
        """获取当前环境名称"""
        return self._config.get("environment", "dev")

    def get_sites(self) -> Dict[str, Dict[str, Any]]:
        """获取当前环境所有站点配置"""
        return self._config.get("web", {}) or {}

    def get_url(self, site: str) -> str:
        """获取指定站点的 base_url"""
        return (self._config.get("web", {}) or {}).get(site, {}).get("base_url", "")

    def get_path(self, site: str, key: str) -> str:
        """获取指定站点的路径"""
        return (self._config.get("web", {}) or {}).get(site, {}).get(key, "")

    def get_routing_mode(self, site: str) -> str:
        """获取指定站点路由模式（hash / history）"""
        return (self._config.get("web", {}) or {}).get(site, {}).get("routing_mode", "history")

    def get_full_url(self, site: str, path_key: str) -> str:
        """获取完整 URL（避免重复斜杠，base_url 缺失时返回空字符串）"""
        base = self.get_url(site).rstrip("/")
        if not base:
            return ""
        path = self.get_path(site, path_key)
        if not path:
            return base
        return f"{base}/{path.lstrip('/')}"

    def get_timeout(self, key: str, default: int = 10000) -> int:
        """获取超时配置（毫秒）"""
        return (self._config.get("timeout", {}) or {}).get(key, default)

    def get_app_config(self) -> Dict[str, Any]:
        """获取 APP 配置"""
        return self._config.get("app", {}) or {}

    @property
    def default_site(self) -> str:
        """获取当前环境配置中的第一个站点"""
        sites = list(self.get_sites().keys())
        return sites[0] if sites else ""

    def get(self, key: str, default=None):
        """通用获取配置（支持点号分隔路径）"""
        keys = key.split(".")
        value = self._config
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
        return value if value is not None else default
