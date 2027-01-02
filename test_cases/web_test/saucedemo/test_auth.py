"""SauceDemo 认证与会话测试（登录、锁定账号、参数化负向登录、退出与权限拦截）"""

import allure
import pytest

from config.account_manager import AccountManager
from data.data_loader import load_dataset
from data.factories import build_invalid_credentials
from pages.web.saucedemo.inventory_page import InventoryPage
from pages.web.saucedemo.login_page import LoginPage

CASE_DATA = load_dataset("web/saucedemo_cases")
INVALID_LOGIN_CASES = CASE_DATA["invalid_login_cases"]


@allure.epic("SauceDemo E2E")
@allure.feature("认证与会话")
@pytest.mark.site("saucedemo")
class TestAuthentication:
    """登录与登出核心链路验证"""

    @allure.story("正常登录")
    @allure.severity(allure.severity_level.BLOCKER)
    @pytest.mark.smoke
    @pytest.mark.e2e
    def test_login_success(self, login_page: LoginPage, account_manager: AccountManager):
        """标准账号登录成功后跳转到商品列表页并展示 6 个商品"""
        username = account_manager.get_username("saucedemo", "standard_user")
        password = account_manager.get_password("saucedemo", "standard_user")

        login_page.login(username, password)
        inventory = InventoryPage(login_page.page)
        inventory.assert_loaded()

        assert len(inventory.get_product_names()) == 6

    @allure.story("锁定账号拦截")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.negative
    @pytest.mark.e2e
    def test_login_locked_out_user(self, login_page: LoginPage, account_manager: AccountManager):
        """已锁定账号登录应提示被锁定"""
        username = account_manager.get_username("saucedemo", "locked_out_user")
        password = account_manager.get_password("saucedemo", "locked_out_user")

        login_page.login(username, password)
        error_text = login_page.get_error_message()

        assert "locked out" in error_text.lower()

    @allure.story("参数化负向登录校验")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.negative
    @pytest.mark.e2e
    @pytest.mark.parametrize(
        "case",
        INVALID_LOGIN_CASES,
        ids=[c["case_id"] for c in INVALID_LOGIN_CASES],
    )
    def test_login_invalid_credentials(self, login_page: LoginPage, case: dict):
        """空账号、空密码及错误密码应返回预期校验提示"""
        login_page.login(case["username"], case["password"])
        error_text = login_page.get_error_message()

        assert case["expected_error"] in error_text

    @allure.story("Faker 随机无效凭证登录")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.negative
    @pytest.mark.e2e
    def test_login_random_faker_credentials_rejected(self, login_page: LoginPage):
        """随机生成的无效账号密码应被拒绝登录"""
        creds = build_invalid_credentials(seed=2026)
        login_page.login(creds["username"], creds["password"])
        error_text = login_page.get_error_message()

        assert "Username and password do not match" in error_text

    @allure.story("退出登录与会话清除")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.smoke
    @pytest.mark.e2e
    def test_logout_clears_session(
        self,
        logged_in_inventory: InventoryPage,
        saucedemo_url: str,
    ):
        """退出登录后回到登录页，且直接访问受保护页面会被拦截"""
        logged_in_inventory.logout()
        login_page = LoginPage(logged_in_inventory.page)
        login_page.assert_loaded()

        login_page.open(f"{saucedemo_url}/inventory.html")
        error_text = login_page.get_error_message()
        assert "only access '/inventory.html' when you are logged in" in error_text
