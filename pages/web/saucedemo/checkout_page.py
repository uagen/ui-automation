"""SauceDemo 结账流程页面对象（信息填写、金额确认、完成页）"""

import re
from decimal import Decimal
from typing import Tuple

from playwright.sync_api import expect

from pages.web.base_page import BasePage
from utils.screenshot_helper import capture_flow_step


def _parse_amount(label_text: str) -> Decimal:
    """从 'Item total: $39.98' 等文本中提取精确 Decimal 金额"""
    match = re.search(r"\$([0-9]+(?:\.[0-9]{1,2})?)", label_text)
    if not match:
        raise ValueError(f"无法解析金额文本: {label_text!r}")
    return Decimal(match.group(1))


class CheckoutPage(BasePage):
    """SauceDemo 结账页"""

    FIRST_NAME_INPUT = '[data-test="firstName"]'
    LAST_NAME_INPUT = '[data-test="lastName"]'
    POSTAL_CODE_INPUT = '[data-test="postalCode"]'
    CONTINUE_BUTTON = '[data-test="continue"]'
    ERROR_BANNER = '[data-test="error"]'

    SUBTOTAL_LABEL = '[data-test="subtotal-label"]'
    TAX_LABEL = '[data-test="tax-label"]'
    TOTAL_LABEL = '[data-test="total-label"]'
    FINISH_BUTTON = '[data-test="finish"]'

    COMPLETE_HEADER = '[data-test="complete-header"]'
    BACK_HOME_BUTTON = '[data-test="back-to-products"]'

    @capture_flow_step("填写结账信息: {first_name} {last_name} ({postal_code})")
    def fill_customer_info(self, first_name: str, last_name: str, postal_code: str) -> "CheckoutPage":
        self.page.locator(self.FIRST_NAME_INPUT).fill(first_name)
        self.page.locator(self.LAST_NAME_INPUT).fill(last_name)
        self.page.locator(self.POSTAL_CODE_INPUT).fill(postal_code)
        return self

    @capture_flow_step("提交结账信息进入订单确认页")
    def continue_to_overview(self) -> None:
        self.page.locator(self.CONTINUE_BUTTON).click()

    def get_error_message(self) -> str:
        error = self.page.locator(self.ERROR_BANNER)
        expect(error).to_be_visible()
        return error.inner_text().strip()

    @capture_flow_step("获取订单确认页金额明细")
    def get_summary_amounts(self) -> Tuple[Decimal, Decimal, Decimal]:
        """返回 (item_total, tax, total)"""
        expect(self.page).to_have_url(re.compile(r".*/checkout-step-two\.html$"))
        subtotal = _parse_amount(self.page.locator(self.SUBTOTAL_LABEL).inner_text())
        tax = _parse_amount(self.page.locator(self.TAX_LABEL).inner_text())
        total = _parse_amount(self.page.locator(self.TOTAL_LABEL).inner_text())
        return subtotal, tax, total

    @capture_flow_step("点击 Finish 完成下单")
    def finish_order(self) -> None:
        self.page.locator(self.FINISH_BUTTON).click()

    def get_complete_header(self) -> str:
        expect(self.page).to_have_url(re.compile(r".*/checkout-complete\.html$"))
        header = self.page.locator(self.COMPLETE_HEADER)
        expect(header).to_be_visible()
        return header.inner_text().strip()

    @capture_flow_step("返回商品列表页")
    def back_to_products(self) -> None:
        self.page.locator(self.BACK_HOME_BUTTON).click()
