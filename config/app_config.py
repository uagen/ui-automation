"""
APP设备配置（兼容 Appium 2.x / 3.x 及 Appium-Python-Client 3.x~5.x W3C Options）
支持通过环境变量覆盖 Appium 服务地址、设备参数及测试账号
"""

import os

from appium.options.android import UiAutomator2Options
from appium.options.ios import XCUITestOptions


class AppConfig:
    # Appium 服务地址（Appium 2.x/3.x 默认无 /wd/hub，可通过 APPIUM_SERVER 覆盖）
    APPIUM_SERVER = os.getenv("APPIUM_SERVER", "http://127.0.0.1:4723")

    # 平台与设备参数
    PLATFORM_NAME = os.getenv("APP_PLATFORM", "Android")
    DEVICE_NAME = os.getenv("APP_DEVICE_NAME", "Android Device")
    APP_PACKAGE = os.getenv("APP_PACKAGE", "com.example.app")
    APP_ACTIVITY = os.getenv("APP_ACTIVITY", ".MainActivity")
    IOS_DEVICE_NAME = os.getenv("APP_IOS_DEVICE_NAME", "iPhone Simulator")
    IOS_BUNDLE_ID = os.getenv("APP_BUNDLE_ID", "com.example.app")

    # 隐式等待秒数（默认 0，推荐在页面对象中统一使用 WebDriverWait 显式等待，避免超时叠加）
    IMPLICIT_WAIT_SEC = int(os.getenv("APP_IMPLICIT_WAIT_SEC", "0"))

    # Android W3C Capabilities 模板
    ANDROID_CONFIG = {
        "platformName": "Android",
        "appium:deviceName": DEVICE_NAME,
        "appium:appPackage": APP_PACKAGE,
        "appium:appActivity": APP_ACTIVITY,
        "appium:noReset": True,
        "appium:unicodeKeyboard": True,
        "appium:resetKeyboard": True,
    }

    # iOS W3C Capabilities 模板
    IOS_CONFIG = {
        "platformName": "iOS",
        "appium:deviceName": IOS_DEVICE_NAME,
        "appium:bundleId": IOS_BUNDLE_ID,
        "appium:noReset": True,
    }

    # 默认测试账号占位（真实凭证请通过环境变量注入）
    TEST_USER = {
        "username": os.getenv("APP_TEST_USERNAME", ""),
        "password": os.getenv("APP_TEST_PASSWORD", ""),
    }

    @classmethod
    def get_desired_caps(cls) -> dict:
        """返回当前平台的 W3C capabilities 字典"""
        if cls.PLATFORM_NAME.lower() == "android":
            return {
                **cls.ANDROID_CONFIG,
                "appium:deviceName": cls.DEVICE_NAME,
                "appium:appPackage": cls.APP_PACKAGE,
                "appium:appActivity": cls.APP_ACTIVITY,
            }
        if cls.PLATFORM_NAME.lower() == "ios":
            return {
                **cls.IOS_CONFIG,
                "appium:deviceName": cls.IOS_DEVICE_NAME,
                "appium:bundleId": cls.IOS_BUNDLE_ID,
            }
        raise ValueError(f"不支持的平台: {cls.PLATFORM_NAME}（仅支持 Android / iOS）")

    @classmethod
    def get_options(cls):
        """构建 Appium-Python-Client 3.x~5.x 标准的 Options 对象"""
        caps = cls.get_desired_caps()
        if cls.PLATFORM_NAME.lower() == "android":
            return UiAutomator2Options().load_capabilities(caps)
        return XCUITestOptions().load_capabilities(caps)
