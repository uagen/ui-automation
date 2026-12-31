"""SauceDemo 商品列表页面对象"""

import re
from decimal import Decimal
from typing import Dict, List

from playwright.sync_api import expect

from pages.web.base_page import BasePage
from utils.screenshot_helper import capture_flow_step


class InventoryPage(BasePage):
    """SauceDemo 商品列表页"""

    PAGE_TITLE = '[data-test="title"]'
    INVENTORY_ITEM = '[data-test="inventory-item"]'
    ITEM_NAME = '[data-test="inventory-item-name"]'
    ITEM_PRICE = '[data-test="inventory-item-price"]'
    SORT_SELECT = '[data-test="product-sort-container"]'
    CART_BADGE = '[data-test="shopping-cart-badge"]'
    CART_LINK = '[data-test="shopping-cart-link"]'
    MENU_BUTTON = "#react-burger-menu-btn"
    LOGOUT_LINK = '[data-test="logout-sidebar-link"]'

    @capture_flow_step("校验商品列表页已加载")
    def assert_loaded(self) -> None:
        expect(self.page).to_have_url(re.compile(r".*/inventory\.html$"))
        expect(self.page.locator(self.PAGE_TITLE)).to_have_text("Products")

    def get_product_names(self) -> List[str]:
        return [text.strip() for text in self.page.locator(self.ITEM_NAME).all_inner_texts()]

    def get_product_prices(self) -> List[Decimal]:
        raw_prices = self.page.locator(self.ITEM_PRICE).all_inner_texts()
        return [Decimal(p.strip().lstrip("$")) for p in raw_prices]

    def get_product_price_map(self) -> Dict[str, Decimal]:
        """返回 {商品名称: 精确单价Decimal} 映射"""
        price_map: Dict[str, Decimal] = {}
        cards = self.page.locator(self.INVENTORY_ITEM)
        for i in range(cards.count()):
            card = cards.nth(i)
            name = card.locator(self.ITEM_NAME).inner_text().strip()
            price_text = card.locator(self.ITEM_PRICE).inner_text().strip().lstrip("$")
            price_map[name] = Decimal(price_text)
        return price_map

    @capture_flow_step("按规则 {option_value} 排序商品")
    def sort_by(self, option_value: str) -> None:
        self.page.locator(self.SORT_SELECT).select_option(option_value)

    @capture_flow_step("加入购物车: {product_slug}")
    def add_product_to_cart(self, product_slug: str) -> None:
        self.page.locator(f'[data-test="add-to-cart-{product_slug}"]').click()

    @capture_flow_step("移出购物车: {product_slug}")
    def remove_product_from_cart(self, product_slug: str) -> None:
        self.page.locator(f'[data-test="remove-{product_slug}"]').click()

    def get_cart_count(self) -> int:
        badge = self.page.locator(self.CART_BADGE)
        if badge.count() == 0 or not badge.is_visible():
            return 0
        return int(badge.inner_text().strip())

    @capture_flow_step("打开购物车页面")
    def open_cart(self) -> None:
        self.page.locator(self.CART_LINK).click()

    @capture_flow_step("通过侧边栏退出登录")
    def logout(self) -> None:
        self.page.locator(self.MENU_BUTTON).click()
        logout_link = self.page.locator(self.LOGOUT_LINK)
        expect(logout_link).to_be_visible()
        logout_link.click()
