"""
APP自动化驱动（兼容 Appium-Python-Client 3.x~5.x Options API）
"""

import logging
import os

from appium import webdriver
from appium.webdriver.webdriver import WebDriver as AppiumWebDriver

from config.app_config import AppConfig
from config.settings_manager import SettingsManager

logger = logging.getLogger(__name__)


class AppDriver:
    """APP自动化驱动类"""

    def __init__(self):
        self.driver: AppiumWebDriver = None
        self.settings = SettingsManager()

    def start_driver(self) -> AppiumWebDriver:
        """初始化并启动APP自动化驱动"""
        os.makedirs(self.settings.screenshot_dir, exist_ok=True)

        options = AppConfig.get_options()
        self.driver = webdriver.Remote(
            command_executor=AppConfig.APPIUM_SERVER,
            options=options,
        )

        # 默认不开启隐式等待，避免与 WebDriverWait 显式等待叠加；如需启用可设 APP_IMPLICIT_WAIT_SEC
        if AppConfig.IMPLICIT_WAIT_SEC > 0:
            self.driver.implicitly_wait(AppConfig.IMPLICIT_WAIT_SEC)

        logger.info("APP驱动已启动，平台: %s | Server: %s", AppConfig.PLATFORM_NAME, AppConfig.APPIUM_SERVER)
        return self.driver

    def close_driver(self):
        """关闭APP驱动"""
        try:
            if self.driver:
                self.driver.quit()
        except Exception as exc:
            logger.warning("关闭APP驱动时出错: %s", exc)
        finally:
            self.driver = None
        logger.info("APP驱动已关闭")

    def get_driver(self) -> AppiumWebDriver:
        """获取APP驱动对象"""
        return self.driver

    def take_screenshot(self, name: str = "screenshot"):
        """截图功能"""
        if self.driver:
            os.makedirs(self.settings.screenshot_dir, exist_ok=True)
            screenshot_path = os.path.join(
                self.settings.screenshot_dir,
                f"{name}.png",
            )
            self.driver.save_screenshot(screenshot_path)
            logger.info("截图已保存: %s", screenshot_path)
            return screenshot_path
        return None
