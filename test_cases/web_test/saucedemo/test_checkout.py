"""SauceDemo 结账校验与多商品组合下单闭环（业务场景数据驱动 + Faker + Decimal）"""

from decimal import ROUND_HALF_UP, Decimal

import allure
import pytest

from data.data_loader import load_dataset
from data.factories import CheckoutInfo
from pages.web.saucedemo.cart_page import CartPage
from pages.web.saucedemo.checkout_page import CheckoutPage
from pages.web.saucedemo.inventory_page import InventoryPage

CASE_DATA = load_dataset("web/saucedemo_cases")
CHECKOUT_VALIDATION_CASES = CASE_DATA["checkout_validation_cases"]
SAMPLE_PRODUCTS = CASE_DATA["sample_products"]
PURCHASE_SCENARIOS = CASE_DATA["purchase_scenarios"]
TAX_RATE = Decimal(str(CASE_DATA["pricing_rules"]["tax_rate"]))


def _build_purchase_params():
    params = []
    for scenario in PURCHASE_SCENARIOS:
        marks = [pytest.mark.smoke] if scenario.get("is_smoke") else []
        params.append(pytest.param(scenario, id=scenario["case_id"], marks=marks))
    return params


@allure.epic("SauceDemo E2E")
@allure.feature("结账与下单")
@pytest.mark.site("saucedemo")
class TestCheckout:
    """结账表单校验、多商品组合计税规则与完整下单流程验证"""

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

    @allure.story("多商品组合下单与计税规则闭环（业务场景数据驱动）")
    @allure.severity(allure.severity_level.BLOCKER)
    @pytest.mark.e2e
    @pytest.mark.parametrize("scenario", _build_purchase_params())
    def test_purchase_flow_by_scenario(
        self,
        logged_in_inventory: InventoryPage,
        checkout_info: CheckoutInfo,
        scenario: dict,
    ):
        """按 YAML 业务场景组合加购，校验清单、8% 税率精度、下单结果与角标清空"""
        selected = [SAMPLE_PRODUCTS[key] for key in scenario["products"]]
        price_map = logged_in_inventory.get_product_price_map()
        expected_names = [item["name"] for item in selected]
        expected_subtotal = sum(price_map[item["name"]] for item in selected)
        expected_tax = (expected_subtotal * TAX_RATE).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        for item in selected:
            logged_in_inventory.add_product_to_cart(item["slug"])
        assert logged_in_inventory.get_cart_count() == scenario["expected_item_count"]

        logged_in_inventory.open_cart()
        cart = CartPage(logged_in_inventory.page)
        cart.assert_loaded()
        assert cart.get_item_names() == expected_names
        cart.proceed_to_checkout()

        checkout = CheckoutPage(logged_in_inventory.page)
        checkout.fill_customer_info(
            first_name=checkout_info.first_name,
            last_name=checkout_info.last_name,
            postal_code=checkout_info.postal_code,
        ).continue_to_overview()

        subtotal, tax, total = checkout.get_summary_amounts()
        assert subtotal == expected_subtotal
        assert tax == expected_tax
        assert total == subtotal + tax

        checkout.finish_order()
        assert checkout.get_complete_header() == scenario["expected_header"]

        checkout.back_to_products()
        logged_in_inventory.assert_loaded()
        assert logged_in_inventory.get_cart_count() == 0
