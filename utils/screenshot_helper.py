"""
通用截图工具
封装截图操作，调用方无需关心 try/except
"""

import logging
import os
from datetime import datetime
from typing import Optional

from playwright.sync_api import Page

from config.settings_manager import SettingsManager

logger = logging.getLogger(__name__)


def take_page_screenshot(page: Page, filename: str, full_page: bool = True) -> Optional[str]:
    """
    截取页面全屏截图
    :param page: Playwright Page 对象
    :param filename: 文件名（不含路径），如 "login_20260101_120000.png"
    :param full_page: 是否全屏截图
    :return: 截图完整路径，失败返回 None
    """
    try:
        settings = SettingsManager()
        screenshot_dir = settings.screenshot_dir
        os.makedirs(screenshot_dir, exist_ok=True)
        filepath = os.path.join(screenshot_dir, filename)
        page.screenshot(path=filepath, full_page=full_page)
        logger.info("截图已保存: %s", filepath)
        return filepath
    except Exception as exc:
        logger.warning("截图失败 (%s): %s", filename, exc)
        return None


def take_page_screenshot_with_ts(page: Page, prefix: str = "page", full_page: bool = True) -> Optional[str]:
    """
    截取页面全屏截图，文件名自动加精确到毫秒的时间戳，防止同秒覆盖
    :param page: Playwright Page 对象
    :param prefix: 文件名前缀
    :param full_page: 是否全屏截图
    :return: 截图完整路径，失败返回 None
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
    filename = f"{prefix}_{timestamp}.png"
    return take_page_screenshot(page, filename, full_page)
