"""SauceDemo 商品排序与购物车状态管理测试"""

import allure
import pytest

from data.data_loader import load_yaml
from pages.web.saucedemo.cart_page import CartPage
from pages.web.saucedemo.inventory_page import InventoryPage

SAMPLE_PRODUCTS = load_yaml("web/saucedemo_cases.yaml")["sample_products"]


@allure.epic("SauceDemo E2E")
@allure.feature("商品与购物车")
@pytest.mark.site("saucedemo")
class TestInventoryAndCart:
    """商品排序与购物车增删状态一致性验证"""

    @allure.story("按价格升序排序")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.e2e
    def test_sort_products_by_price_low_to_high(self, logged_in_inventory: InventoryPage):
        """选择 Price (low to high) 后商品价格严格升序排列"""
        logged_in_inventory.sort_by("lohi")
        prices = logged_in_inventory.get_product_prices()

        assert len(prices) == 6
        assert prices == sorted(prices)

    @allure.story("按名称倒序排序")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.e2e
    def test_sort_products_by_name_z_to_a(self, logged_in_inventory: InventoryPage):
        """选择 Name (Z to A) 后商品名称严格倒序排列"""
        logged_in_inventory.sort_by("za")
        names = logged_in_inventory.get_product_names()

        assert len(names) == 6
        assert names == sorted(names, reverse=True)

    @allure.story("加购与移除商品同步角标")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.smoke
    @pytest.mark.e2e
    def test_add_and_remove_items_updates_cart_badge(self, logged_in_inventory: InventoryPage):
        """加入 2 件商品后角标为 2，进入购物车移除 1 件后角标与列表同步更新"""
        backpack = SAMPLE_PRODUCTS["backpack"]
        bike_light = SAMPLE_PRODUCTS["bike_light"]

        logged_in_inventory.add_product_to_cart(backpack["slug"])
        logged_in_inventory.add_product_to_cart(bike_light["slug"])
        assert logged_in_inventory.get_cart_count() == 2

        logged_in_inventory.open_cart()
        cart = CartPage(logged_in_inventory.page)
        cart.assert_loaded()
        assert cart.get_item_names() == [backpack["name"], bike_light["name"]]

        cart.remove_item(backpack["slug"])
        assert cart.get_item_names() == [bike_light["name"]]
        assert logged_in_inventory.get_cart_count() == 1

    @allure.story("继续购物保留购物车状态")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.e2e
    def test_continue_shopping_preserves_cart(self, logged_in_inventory: InventoryPage):
        """从购物车返回商品列表页后已加购数量保持不变"""
        bolt_tshirt = SAMPLE_PRODUCTS["bolt_tshirt"]

        logged_in_inventory.add_product_to_cart(bolt_tshirt["slug"])
        logged_in_inventory.open_cart()
        cart = CartPage(logged_in_inventory.page)
        cart.assert_loaded()

        cart.continue_shopping()
        logged_in_inventory.assert_loaded()
        assert logged_in_inventory.get_cart_count() == 1
