"""
动态测试数据工厂（基于 Faker）
用于生成隔离、无冲突、可复现的测试输入数据
"""

from dataclasses import dataclass
from typing import Dict, Optional

from faker import Faker


@dataclass(frozen=True)
class CheckoutInfo:
    """结账表单用户信息"""

    first_name: str
    last_name: str
    postal_code: str


def build_checkout_info(locale: str = "en_US", seed: Optional[int] = None) -> CheckoutInfo:
    """生成随机结账信息；传入 seed 可复现相同数据"""
    fake = Faker(locale)
    if seed is not None:
        fake.seed_instance(seed)
    return CheckoutInfo(
        first_name=fake.first_name(),
        last_name=fake.last_name(),
        postal_code=fake.postcode(),
    )


def build_invalid_credentials(locale: str = "en_US", seed: Optional[int] = None) -> Dict[str, str]:
    """生成随机无效登录凭证"""
    fake = Faker(locale)
    if seed is not None:
        fake.seed_instance(seed)
    return {
        "username": fake.user_name(),
        "password": fake.password(length=12),
    }
