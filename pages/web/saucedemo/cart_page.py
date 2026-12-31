"""SauceDemo 购物车页面对象"""

import re
from typing import List

from playwright.sync_api import expect

from pages.web.base_page import BasePage
from utils.screenshot_helper import capture_flow_step


class CartPage(BasePage):
    """SauceDemo 购物车页"""

    PAGE_TITLE = '[data-test="title"]'
    ITEM_NAME = '[data-test="inventory-item-name"]'
    CONTINUE_SHOPPING_BUTTON = '[data-test="continue-shopping"]'
    CHECKOUT_BUTTON = '[data-test="checkout"]'

    @capture_flow_step("校验购物车页面已加载")
    def assert_loaded(self) -> None:
        expect(self.page).to_have_url(re.compile(r".*/cart\.html$"))
        expect(self.page.locator(self.PAGE_TITLE)).to_have_text("Your Cart")

    def get_item_names(self) -> List[str]:
        return [text.strip() for text in self.page.locator(self.ITEM_NAME).all_inner_texts()]

    @capture_flow_step("在购物车移除商品: {product_slug}")
    def remove_item(self, product_slug: str) -> None:
        self.page.locator(f'[data-test="remove-{product_slug}"]').click()

    @capture_flow_step("点击继续购物")
    def continue_shopping(self) -> None:
        self.page.locator(self.CONTINUE_SHOPPING_BUTTON).click()

    @capture_flow_step("点击去结算")
    def proceed_to_checkout(self) -> None:
        self.page.locator(self.CHECKOUT_BUTTON).click()
