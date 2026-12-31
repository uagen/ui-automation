"""
Pytest 全局配置文件
提供会话级浏览器复用、用例级隔离 Context/Page、APP 驱动（按需懒加载）、
日志初始化以及失败自动截图 + Playwright Trace 挂载 Allure 报告
"""

import logging
import os
import re
import sys
from datetime import datetime

import allure
import pytest

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.account_manager import AccountManager
from config.env_manager import EnvManager
from config.settings_manager import SettingsManager
from data.factories import build_checkout_info
from driver.web_driver import WebDriver
from utils.screenshot_helper import (
    StepScreenshotRecorder,
    reset_active_recorder,
    set_active_recorder,
)

logger = logging.getLogger(__name__)


def _sanitize_filename(value: str, max_len: int = 80) -> str:
    """将测试节点名清洗为安全文件名"""
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("_")
    return cleaned[:max_len] or "unknown_test"


@pytest.fixture(scope="session")
def env_manager() -> EnvManager:
    """环境配置管理器"""
    return EnvManager()


@pytest.fixture(scope="session")
def account_manager() -> AccountManager:
    """账号配置管理器"""
    return AccountManager()


@pytest.fixture(scope="session")
def web_driver() -> WebDriver:
    """
    Web 浏览器会话级驱动 Fixture
    同一 pytest 会话仅启动一次 Browser 进程，用例之间通过独立 BrowserContext 隔离状态。
    """
    logger.info("初始化 Web Browser 进程...")
    driver = WebDriver()
    driver.start_browser()

    yield driver

    logger.info("关闭 Web Browser 进程...")
    driver.close_driver()


@pytest.fixture(scope="function")
def web_page(web_driver: WebDriver, request: pytest.FixtureRequest):
    """
    用例级隔离 Page Fixture
    每条用例使用独立 BrowserContext（Cookie / Storage / 购物车互不污染），
    并启用失败分步截图回放 + Playwright Trace。
    """
    context, page = web_driver.new_isolated_page()
    recorder = StepScreenshotRecorder(page, request.node.name)
    request.node._step_recorder = recorder
    recorder_token = set_active_recorder(recorder)

    tracing_enabled = False
    try:
        context.tracing.start(screenshots=True, snapshots=True, sources=True)
        tracing_enabled = True
    except Exception as exc:
        logger.debug("启动 Playwright Tracing 跳过: %s", exc)

    yield page

    rep_setup = getattr(request.node, "rep_setup", None)
    rep_call = getattr(request.node, "rep_call", None)
    failed = bool((rep_setup and rep_setup.failed) or (rep_call and rep_call.failed))

    if tracing_enabled:
        if failed:
            settings = SettingsManager()
            trace_dir = os.path.join(settings.report_dir, "traces")
            os.makedirs(trace_dir, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
            trace_path = os.path.join(trace_dir, f"trace_{_sanitize_filename(request.node.name)}_{timestamp}.zip")
            try:
                context.tracing.stop(path=trace_path)
                allure.attach.file(
                    trace_path,
                    name=f"Playwright Trace ({request.node.name})",
                    extension="zip",
                )
                logger.info("失败 Trace 已保存并挂载到 Allure: %s", trace_path)
            except Exception as exc:
                logger.warning("保存 Trace 失败 (%s): %s", request.node.nodeid, exc)
        else:
            try:
                context.tracing.stop()
            except Exception:
                pass

    recorder.clear()
    reset_active_recorder(recorder_token)

    try:
        context.close()
    except Exception as exc:
        logger.warning("关闭浏览器上下文时出错: %s", exc)


@pytest.fixture(scope="function")
def checkout_info():
    """通过 Faker 动态生成的结账用户信息"""
    return build_checkout_info(locale="en_US")


@pytest.fixture(scope="session")
def app_driver():
    """
    APP 驱动 Fixture（按需懒加载，避免纯 Web 执行受 Appium 依赖影响）
    """
    from driver.app_driver import AppDriver

    logger.info("初始化 APP 驱动...")
    app_driver_obj = AppDriver()
    driver = app_driver_obj.start_driver()

    yield driver

    logger.info("关闭 APP 驱动...")
    app_driver_obj.close_driver()


def pytest_configure(config):
    """Pytest 配置钩子：初始化控制台+文件日志、创建必要目录、注册自定义标记"""
    settings = SettingsManager()
    os.makedirs(settings.report_dir, exist_ok=True)
    os.makedirs(settings.screenshot_dir, exist_ok=True)
    os.makedirs(settings.log_dir, exist_ok=True)

    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)
    log_format = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    formatter = logging.Formatter(log_format)

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # 避免 main.py 与 pytest 重复挂载控制台处理器
    if not any(
        isinstance(h, logging.StreamHandler) and not isinstance(h, logging.FileHandler)
        for h in root_logger.handlers
    ):
        stream_handler = logging.StreamHandler()
        stream_handler.setLevel(log_level)
        stream_handler.setFormatter(formatter)
        root_logger.addHandler(stream_handler)

    # 显式挂载 UTF-8 文件处理器，确保 pytest 与 main.py 两种入口都能落盘日志
    abs_log_dir = os.path.abspath(settings.log_dir)
    has_file_handler = any(
        isinstance(h, logging.FileHandler)
        and os.path.dirname(os.path.abspath(h.baseFilename)) == abs_log_dir
        for h in root_logger.handlers
    )
    if not has_file_handler:
        run_ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_path = os.path.join(settings.log_dir, f"test_run_{run_ts}.log")
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
        logger.info("运行日志文件: %s", log_path)

    config.addinivalue_line("markers", "site(name): 指定测试站点，如 saucedemo")
    config.addinivalue_line("markers", "smoke: 快速冒烟用例")
    config.addinivalue_line("markers", "e2e: 端到端用例")
    config.addinivalue_line("markers", "negative: 负向/异常边界用例")
    config.addinivalue_line("markers", "destructive_e2e: 会修改真实数据的破坏性端到端用例")


def pytest_sessionfinish(session, exitstatus):
    """会话结束时刷新文件日志缓冲区"""
    for handler in logging.getLogger().handlers:
        if isinstance(handler, logging.FileHandler):
            handler.flush()


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """记录阶段报告并在用例失败时（setup/call）按业务步骤顺序落盘截图并挂载到 Allure"""
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"rep_{report.when}", report)

    if report.when not in ("setup", "call") or not report.failed:
        return

    settings = SettingsManager()
    if not settings.screenshot_on_failure:
        return

    page = None
    driver = None

    for fixture_name in ("web_page", "page", "browser_page"):
        val = item.funcargs.get(fixture_name)
        if val is not None:
            page = val
            break

    if page is None:
        for fixture_name in ("app_driver", "driver", "appium_driver"):
            val = item.funcargs.get(fixture_name)
            if val is not None:
                driver = val
                break

    recorder: StepScreenshotRecorder = getattr(item, "_step_recorder", None)
    if page is None and driver is None and recorder is None:
        logger.debug("未找到可用的 page 或 driver fixture，跳过失败截图: %s", item.nodeid)
        return

    screenshot_dir = settings.screenshot_dir
    os.makedirs(screenshot_dir, exist_ok=True)

    try:
        if recorder is not None:
            final_bytes = None
            target_page = page or recorder.page
            if target_page is not None:
                try:
                    final_bytes = target_page.screenshot(full_page=True)
                except Exception as exc:
                    logger.warning("失败现场最终截图失败 (%s): %s", item.nodeid, exc)
            recorder.flush_to_allure(screenshot_dir, final_png_bytes=final_bytes)
            return

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        safe_name = _sanitize_filename(item.name)
        screenshot_path = os.path.join(screenshot_dir, f"failure_{safe_name}_{timestamp}.png")
        if page is not None:
            page.screenshot(path=screenshot_path, full_page=True)
        else:
            driver.save_screenshot(screenshot_path)
        allure.attach.file(
            screenshot_path,
            name=f"失败截图 ({item.name})",
            attachment_type=allure.attachment_type.PNG,
        )
        logger.info("失败截图已保存并挂载到 Allure: %s", screenshot_path)
    except Exception as exc:
        logger.warning("失败截图保存出错 (%s): %s", item.nodeid, exc)
