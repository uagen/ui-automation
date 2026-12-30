"""SauceDemo 结账校验、Faker 动态造数与完整下单闭环测试"""

import allure
import pytest

from data.data_loader import load_yaml
from data.factories import CheckoutInfo
from pages.web.saucedemo.cart_page import CartPage
from pages.web.saucedemo.checkout_page import CheckoutPage
from pages.web.saucedemo.inventory_page import InventoryPage

CASE_DATA = load_yaml("web/saucedemo_cases.yaml")
CHECKOUT_VALIDATION_CASES = CASE_DATA["checkout_validation_cases"]
SAMPLE_PRODUCTS = CASE_DATA["sample_products"]


@allure.epic("SauceDemo E2E")
@allure.feature("结账与下单")
@pytest.mark.site("saucedemo")
class TestCheckout:
    """结账表单校验、金额精度计算与完整下单流程验证"""

    @allure.story("结账必填项校验")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.negative
    @pytest.mark.e2e
    @pytest.mark.parametrize(
        "case",
        CHECKOUT_VALIDATION_CASES,
        ids=[c["case_id"] for c in CHECKOUT_VALIDATION_CASES],
    )
    def test_checkout_validation_missing_fields(
        self,
        logged_in_inventory: InventoryPage,
        case: dict,
    ):
        """缺失任意必填项时阻止跳转并提示准确错误文案"""
        logged_in_inventory.add_product_to_cart(SAMPLE_PRODUCTS["backpack"]["slug"])
        logged_in_inventory.open_cart()

        cart = CartPage(logged_in_inventory.page)
        cart.assert_loaded()
        cart.proceed_to_checkout()

        checkout = CheckoutPage(logged_in_inventory.page)
        checkout.fill_customer_info(
            first_name=case["first_name"],
            last_name=case["last_name"],
            postal_code=case["postal_code"],
        ).continue_to_overview()

        assert case["expected_error"] in checkout.get_error_message()

    @allure.story("结账金额精确计算（Faker + Decimal）")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.e2e
    def test_checkout_price_calculation_with_faker(
        self,
        logged_in_inventory: InventoryPage,
        checkout_info: CheckoutInfo,
    ):
        """使用 Faker 动态填写信息，断言商品小计与含税总额精确无误差"""
        selected = [SAMPLE_PRODUCTS["backpack"], SAMPLE_PRODUCTS["bike_light"]]
        price_map = logged_in_inventory.get_product_price_map()
        expected_subtotal = sum(price_map[item["name"]] for item in selected)

        for item in selected:
            logged_in_inventory.add_product_to_cart(item["slug"])

        logged_in_inventory.open_cart()
        CartPage(logged_in_inventory.page).proceed_to_checkout()

        checkout = CheckoutPage(logged_in_inventory.page)
        checkout.fill_customer_info(
            first_name=checkout_info.first_name,
            last_name=checkout_info.last_name,
            postal_code=checkout_info.postal_code,
        ).continue_to_overview()

        subtotal, tax, total = checkout.get_summary_amounts()
        assert subtotal == expected_subtotal
        assert total == subtotal + tax

    @allure.story("完整下单闭环（Faker 动态数据）")
    @allure.severity(allure.severity_level.BLOCKER)
    @pytest.mark.smoke
    @pytest.mark.e2e
    def test_complete_purchase_flow(
        self,
        logged_in_inventory: InventoryPage,
        checkout_info: CheckoutInfo,
    ):
        """从加购到完成订单全链路通过，且完成后购物车角标清空"""
        logged_in_inventory.add_product_to_cart(SAMPLE_PRODUCTS["backpack"]["slug"])
        logged_in_inventory.open_cart()

        cart = CartPage(logged_in_inventory.page)
        cart.assert_loaded()
        cart.proceed_to_checkout()

        checkout = CheckoutPage(logged_in_inventory.page)
        checkout.fill_customer_info(
            first_name=checkout_info.first_name,
            last_name=checkout_info.last_name,
            postal_code=checkout_info.postal_code,
        ).continue_to_overview()
        checkout.finish_order()

        assert checkout.get_complete_header() == "Thank you for your order!"

        checkout.back_to_products()
        logged_in_inventory.assert_loaded()
        assert logged_in_inventory.get_cart_count() == 0
