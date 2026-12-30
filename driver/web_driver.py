"""
Web自动化驱动
从 YAML 配置加载浏览器设置，支持会话级浏览器复用与用例级上下文隔离
"""

import logging
import os

from playwright.sync_api import Browser, BrowserContext, Page, sync_playwright

from config.env_manager import EnvManager
from config.settings_manager import SettingsManager

logger = logging.getLogger(__name__)


class WebDriver:
    """Web自动化驱动类"""

    def __init__(self):
        self.playwright = None
        self.browser: Browser = None
        self.context: BrowserContext = None
        self.page: Page = None
        self.settings = SettingsManager()
        self.env = EnvManager()

    def _build_launch_args(self) -> list:
        """构建去重后的浏览器启动参数"""
        args = list(self.settings.launch_args)
        anti_detect_flag = "--disable-blink-features=AutomationControlled"
        if anti_detect_flag not in args:
            args.append(anti_detect_flag)
        return args

    def _build_launch_kwargs(self) -> dict:
        """构建浏览器启动参数（支持通过 PROXY_SERVER 环境变量指定代理）"""
        kwargs = {
            "headless": self.settings.headless,
            "args": self._build_launch_args(),
            "slow_mo": self.settings.slow_mo,
        }
        proxy_server = os.getenv("PROXY_SERVER", "").strip()
        if proxy_server:
            kwargs["proxy"] = {"server": proxy_server}
        return kwargs

    def _build_context_kwargs(self) -> dict:
        """根据配置构建浏览器上下文参数（支持移动端模拟）"""
        if self.settings.mobile_enabled and self.settings.mobile_device in self.playwright.devices:
            device_cfg = dict(self.playwright.devices[self.settings.mobile_device])
            if self.settings.mobile_user_agent:
                device_cfg["user_agent"] = self.settings.mobile_user_agent
            logger.info("已启用移动端模拟: %s", self.settings.mobile_device)
            return device_cfg

        return {
            "viewport": self.settings.viewport,
            "user_agent": self.settings.user_agent,
            "no_viewport": False,
        }

    def _inject_stealth_script(self, context: BrowserContext) -> None:
        """注入基础反自动化特征脚本"""
        context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined,
                configurable: true
            });
            window.navigator.chrome = { runtime: {} };
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5],
                configurable: true
            });
            Object.defineProperty(navigator, 'languages', {
                get: () => ['zh-CN', 'zh', 'en'],
                configurable: true
            });
        """)

    def start_browser(self) -> Browser:
        """启动 Playwright 与 Browser 实例（供会话级复用）"""
        os.makedirs(self.settings.screenshot_dir, exist_ok=True)
        if self.playwright is None:
            self.playwright = sync_playwright().start()
        if self.browser is None:
            browser_type = getattr(self.playwright, self.settings.browser_type)
            self.browser = browser_type.launch(**self._build_launch_kwargs())
            logger.info(
                "Web浏览器已启动: %s (headless=%s)",
                self.settings.browser_type,
                self.settings.headless,
            )
        return self.browser

    def new_isolated_page(self) -> tuple[BrowserContext, Page]:
        """基于已启动的 Browser 创建完全隔离的新 Context 与 Page"""
        if self.browser is None:
            self.start_browser()

        context_kwargs = self._build_context_kwargs()
        if self.settings.incognito:
            context_kwargs["storage_state"] = None

        context = self.browser.new_context(**context_kwargs)
        self._inject_stealth_script(context)
        page = context.new_page()
        page.set_default_timeout(self.env.get_timeout("element_wait", 10000))
        page.set_default_navigation_timeout(self.env.get_timeout("page_load", 60000))
        return context, page

    def start_driver(self, url: str = None) -> Page:
        """
        初始化并启动 Web 浏览器（兼容单会话持久化与非持久化模式）
        Args:
            url: 初始访问地址，不传则停留在 about:blank
        """
        os.makedirs(self.settings.screenshot_dir, exist_ok=True)

        self.playwright = sync_playwright().start()
        browser_type = getattr(self.playwright, self.settings.browser_type)
        context_kwargs = self._build_context_kwargs()

        if self.settings.persistent:
            profile_dir = self.settings.profile_dir
            context = browser_type.launch_persistent_context(
                user_data_dir=profile_dir,
                **self._build_launch_kwargs(),
                **context_kwargs,
            )
            self.context = context
            self.page = context.pages[0] if context.pages else context.new_page()
            self._inject_stealth_script(self.context)
            logger.info("持久化模式已启动 (profile: %s)", profile_dir)
        else:
            self.browser = browser_type.launch(**self._build_launch_kwargs())
            self.context, self.page = self.new_isolated_page()

        target_url = url or "about:blank"
        if target_url != "about:blank":
            self.page.goto(target_url, timeout=self.env.get_timeout("page_load", 60000))
            logger.info("Web浏览器已启动，访问: %s", target_url)
        else:
            logger.info("Web浏览器已启动（未指定URL）")

        return self.page

    def close_driver(self):
        """安全关闭 Web 浏览器及 Playwright 实例"""
        try:
            if self.context:
                self.context.close()
        except Exception as exc:
            logger.warning("关闭浏览器上下文时出错: %s", exc)
        finally:
            self.context = None

        try:
            if self.browser:
                self.browser.close()
        except Exception as exc:
            logger.warning("关闭浏览器实例时出错: %s", exc)
        finally:
            self.browser = None

        try:
            if self.playwright:
                self.playwright.stop()
        except Exception as exc:
            logger.warning("停止 Playwright 时出错: %s", exc)
        finally:
            self.playwright = None
            self.page = None

        logger.info("Web浏览器已关闭")

    def get_page(self) -> Page:
        """获取当前页面对象"""
        return self.page

    def take_screenshot(self, name: str = "screenshot"):
        """截图功能"""
        if self.page:
            os.makedirs(self.settings.screenshot_dir, exist_ok=True)
            screenshot_path = os.path.join(
                self.settings.screenshot_dir,
                f"{name}.png",
            )
            self.page.screenshot(path=screenshot_path)
            logger.info("截图已保存: %s", screenshot_path)
            return screenshot_path
        return None
