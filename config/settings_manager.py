"""
框架设置管理器
从 YAML 文件加载浏览器、报告等配置
"""

import logging
import os
from typing import Any, Dict

import yaml

logger = logging.getLogger(__name__)


class SettingsManager:
    """框架设置管理器 - 单例模式（支持 reset/reload）"""

    _instance = None
    _browser_config: Dict[str, Any] = {}
    _report_config: Dict[str, Any] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._browser_config and not self._report_config:
            self._load_all()

    @classmethod
    def reset(cls) -> None:
        """重置单例缓存"""
        cls._browser_config = {}
        cls._report_config = {}
        cls._instance = None

    def reload(self) -> None:
        """重新加载 YAML 设置"""
        self._load_all()

    def _load_yaml(self, filename: str) -> Dict[str, Any]:
        """加载 YAML 文件"""
        filepath = os.path.join(os.path.dirname(__file__), "settings", filename)
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                return yaml.safe_load(f) or {}
        logger.warning("配置文件 %s 不存在", filepath)
        return {}

    def _load_all(self):
        """加载所有设置"""
        self._browser_config = self._load_yaml("browser.yaml")
        self._report_config = self._load_yaml("report.yaml")

    # ========== 浏览器配置 ==========

    @property
    def browser_type(self) -> str:
        """获取浏览器类型"""
        return self._browser_config.get("browser_type", "chromium")

    @property
    def headless(self) -> bool:
        """是否无头模式（环境变量 HEADLESS 优先）"""
        env_headless = os.getenv("HEADLESS")
        if env_headless is not None:
            return env_headless.lower() in ("true", "1", "yes")
        return self._browser_config.get("launch", {}).get("headless", False)

    @property
    def slow_mo(self) -> int:
        """获取操作延迟（环境变量 SLOW_MO 优先）"""
        env_slow_mo = os.getenv("SLOW_MO")
        if env_slow_mo is not None and env_slow_mo.strip() != "":
            return int(env_slow_mo)
        return self._browser_config.get("launch", {}).get("slow_mo", 0)

    @property
    def launch_args(self) -> list:
        """获取浏览器启动参数（自动去重，保持顺序）"""
        args = self._browser_config.get("launch", {}).get("args", [])
        return list(dict.fromkeys(args))

    @property
    def viewport(self) -> Dict[str, int]:
        """获取视口大小"""
        return self._browser_config.get("viewport", {"width": 1280, "height": 800})

    @property
    def user_agent(self) -> str:
        """获取 User-Agent"""
        return self._browser_config.get(
            "user_agent",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        )

    @property
    def incognito(self) -> bool:
        """是否无痕模式（隐私模式）"""
        return self._browser_config.get("launch", {}).get("incognito", True)

    @property
    def persistent(self) -> bool:
        """是否持久化 profile（复用登录态）"""
        return self._browser_config.get("launch", {}).get("persistent", False)

    @property
    def profile_dir(self) -> str:
        """持久化浏览器 profile 目录"""
        return os.getenv(
            "BROWSER_PROFILE_DIR",
            self._browser_config.get("launch", {}).get("profile_dir", ".browser_profile"),
        )

    @property
    def mobile_enabled(self) -> bool:
        """是否启用移动端模拟"""
        return self._browser_config.get("mobile", {}).get("enabled", False)

    @property
    def mobile_device(self) -> str:
        """移动端模拟设备名称"""
        return self._browser_config.get("mobile", {}).get("device", "iPhone 13")

    @property
    def mobile_user_agent(self) -> str:
        """移动端模拟 User-Agent"""
        return self._browser_config.get("mobile", {}).get("user_agent", "")

    # ========== 报告配置 ==========

    @property
    def screenshot_dir(self) -> str:
        """截图目录"""
        return self._report_config.get("screenshot", {}).get("dir", "reports/screenshots")

    @property
    def screenshot_on_failure(self) -> bool:
        """失败时是否截图"""
        return self._report_config.get("screenshot", {}).get("on_failure", True)

    @property
    def report_dir(self) -> str:
        """报告目录"""
        return self._report_config.get("report_dir", "reports")

    @property
    def log_dir(self) -> str:
        """日志目录"""
        return self._report_config.get("logging", {}).get("dir", "reports/logs")

    @property
    def log_level(self) -> str:
        """日志级别"""
        return self._report_config.get("logging", {}).get("level", "INFO")

    @property
    def html_report_enabled(self) -> bool:
        """是否启用 HTML 报告"""
        return self._report_config.get("html_report", {}).get("enabled", True)

    @property
    def html_report_path(self) -> str:
        """HTML 报告路径"""
        return self._report_config.get("html_report", {}).get("path", "reports/test_report.html")

    @property
    def allure_enabled(self) -> bool:
        """是否启用 Allure 报告"""
        return self._report_config.get("allure", {}).get("enabled", True)

    @property
    def allure_results_dir(self) -> str:
        """Allure 结果目录"""
        return self._report_config.get("allure", {}).get("results_dir", "reports/allure_results")

    @property
    def allure_report_dir(self) -> str:
        """Allure 报告目录"""
        return self._report_config.get("allure", {}).get("report_dir", "reports/allure_report")
