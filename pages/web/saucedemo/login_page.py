"""SauceDemo 登录页面对象"""

from playwright.sync_api import expect

from pages.web.base_page import BasePage
from utils.screenshot_helper import capture_flow_step


class LoginPage(BasePage):
    """SauceDemo 登录页"""

    USERNAME_INPUT = '[data-test="username"]'
    PASSWORD_INPUT = '[data-test="password"]'
    LOGIN_BUTTON = '[data-test="login-button"]'
    ERROR_BANNER = '[data-test="error"]'

    @capture_flow_step("打开 SauceDemo 登录页: {base_url}")
    def open_login(self, base_url: str) -> "LoginPage":
        self.open(base_url)
        expect(self.page.locator(self.LOGIN_BUTTON)).to_be_visible()
        return self

    @capture_flow_step("使用账号 {username} 登录")
    def login(self, username: str, password: str) -> None:
        self.page.locator(self.USERNAME_INPUT).fill(username)
        self.page.locator(self.PASSWORD_INPUT).fill(password)
        self.page.locator(self.LOGIN_BUTTON).click()

    @capture_flow_step("校验登录页已加载")
    def assert_loaded(self) -> None:
        expect(self.page.locator(self.LOGIN_BUTTON)).to_be_visible()

    def get_error_message(self) -> str:
        error = self.page.locator(self.ERROR_BANNER)
        expect(error).to_be_visible()
        return error.inner_text().strip()
