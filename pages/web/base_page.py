"""
Web 页面对象基类
提供通用的导航、元素定位与可见性操作方法
"""

from playwright.sync_api import Page


class BasePage:
    """Web 页面对象基类，封装通用元素操作方法"""

    LOCATORS = {}

    def __init__(self, page: Page):
        self.page = page

    def open(self, url: str) -> None:
        """打开指定 URL"""
        self.page.goto(url, wait_until="domcontentloaded")

    @property
    def current_url(self) -> str:
        """获取当前页面 URL"""
        return self.page.url

    # ==================== 工具方法 ====================

    def _first_visible(self, key: str):
        """按 LOCATORS[key] 顺序找到第一个真正可见元素（遍历每个匹配项，而非仅 .first）"""
        for selector in self.LOCATORS.get(key, []):
            locator = self.page.locator(selector)
            count = locator.count()
            for i in range(count):
                el = locator.nth(i)
                try:
                    if el.is_visible():
                        return el
                except Exception:
                    continue
        return None

    def _click_first_visible(self, key: str, force: bool = False) -> bool:
        """按 LOCATORS[key] 顺序点击第一个可见元素"""
        el = self._first_visible(key)
        if el:
            el.click(force=force)
            return True
        return False

    def _wait_for_first_visible(self, key: str, timeout: int = 5000) -> bool:
        """按 LOCATORS[key] 顺序等待第一个元素可见"""
        for selector in self.LOCATORS.get(key, []):
            locator = self.page.locator(selector)
            count = locator.count()
            for i in range(count):
                el = locator.nth(i)
                try:
                    if el.is_visible(timeout=timeout):
                        return True
                except Exception:
                    continue
        return False
