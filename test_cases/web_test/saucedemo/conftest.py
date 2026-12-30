"""SauceDemo 用例级公共 Fixture"""

import pytest

from config.account_manager import AccountManager
from config.env_manager import EnvManager
from pages.web.saucedemo.inventory_page import InventoryPage
from pages.web.saucedemo.login_page import LoginPage


@pytest.fixture(scope="function")
def saucedemo_url(env_manager: EnvManager) -> str:
    """获取当前环境配置的 SauceDemo base_url"""
    return env_manager.get_url("saucedemo")


@pytest.fixture(scope="function")
def login_page(web_page, saucedemo_url: str) -> LoginPage:
    """打开 SauceDemo 登录页并返回页面对象"""
    page = LoginPage(web_page)
    return page.open_login(saucedemo_url)


@pytest.fixture(scope="function")
def logged_in_inventory(
    login_page: LoginPage,
    account_manager: AccountManager,
) -> InventoryPage:
    """以标准演示账号登录后返回商品列表页面对象"""
    username = account_manager.get_username("saucedemo", "standard_user")
    password = account_manager.get_password("saucedemo", "standard_user")
    login_page.login(username, password)
    inventory = InventoryPage(login_page.page)
    inventory.assert_loaded()
    return inventory
