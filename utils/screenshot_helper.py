"""
通用截图与失败步骤回放截图工具
- 常规手动截图：take_page_screenshot / take_page_screenshot_with_ts
- 失败分步截图：StepScreenshotRecorder + @capture_flow_step
  用例执行期间仅在内存中按业务步骤缓存截图，用例通过则自动丢弃（零落盘、零报告膨胀）；
  用例失败时才按步骤顺序落盘并挂载到 Allure 报告。
"""

import contextvars
import inspect
import logging
import os
import re
from dataclasses import dataclass
from datetime import datetime
from functools import wraps
from typing import Callable, List, Optional, Tuple

import allure
from playwright.sync_api import Page

from config.settings_manager import SettingsManager

logger = logging.getLogger(__name__)

_ACTIVE_RECORDER: contextvars.ContextVar[Optional["StepScreenshotRecorder"]] = contextvars.ContextVar(
    "active_step_screenshot_recorder",
    default=None,
)


def sanitize_filename(value: str, max_len: int = 80) -> str:
    """清洗字符串为安全文件名"""
    cleaned = re.sub(r"[^A-Za-z0-9\u4e00-\u9fa5._-]+", "_", value).strip("_")
    return cleaned[:max_len] or "step"


def set_active_recorder(recorder: Optional["StepScreenshotRecorder"]) -> contextvars.Token:
    """绑定当前用例的 StepScreenshotRecorder"""
    return _ACTIVE_RECORDER.set(recorder)


def get_active_recorder() -> Optional["StepScreenshotRecorder"]:
    """获取当前用例的 StepScreenshotRecorder"""
    return _ACTIVE_RECORDER.get()


def reset_active_recorder(token: contextvars.Token) -> None:
    """恢复上下文中的 StepScreenshotRecorder"""
    _ACTIVE_RECORDER.reset(token)


@dataclass
class _CapturedStep:
    index: int
    label: str
    timestamp: str
    png_bytes: bytes


class StepScreenshotRecorder:
    """按业务步骤在内存中缓存截图，仅在用例失败时落盘并挂载到 Allure"""

    def __init__(self, page: Page, test_name: str):
        self.page = page
        self.test_name = test_name
        self._steps: List[_CapturedStep] = []
        self._flushed = False

    def capture(self, step_label: str) -> None:
        """截取当前页面状态到内存缓冲区（不写磁盘）"""
        if self._flushed:
            return
        try:
            png_bytes = self.page.screenshot(full_page=True)
            timestamp = datetime.now().strftime("%H%M%S_%f")[:-3]
            self._steps.append(
                _CapturedStep(
                    index=len(self._steps) + 1,
                    label=step_label,
                    timestamp=timestamp,
                    png_bytes=png_bytes,
                )
            )
        except Exception as exc:
            logger.debug("缓冲步骤截图失败 (%s): %s", step_label, exc)

    def flush_to_allure(self, screenshot_dir: str, final_png_bytes: Optional[bytes] = None) -> List[str]:
        """仅在失败时调用：将所有缓存步骤截图按顺序写入磁盘并挂载到 Allure"""
        if self._flushed:
            return []
        self._flushed = True

        run_ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        safe_test = sanitize_filename(self.test_name, max_len=60)
        case_dir = os.path.join(screenshot_dir, f"failure_{safe_test}_{run_ts}")
        os.makedirs(case_dir, exist_ok=True)

        saved_paths: List[str] = []
        for step in self._steps:
            safe_label = sanitize_filename(step.label, max_len=40)
            filename = f"{step.index:02d}_{safe_label}_{step.timestamp}.png"
            filepath = os.path.join(case_dir, filename)
            with open(filepath, "wb") as f:
                f.write(step.png_bytes)
            allure.attach(
                step.png_bytes,
                name=f"步骤 {step.index:02d}: {step.label}",
                attachment_type=allure.attachment_type.PNG,
            )
            saved_paths.append(filepath)

        if final_png_bytes:
            final_index = len(self._steps) + 1
            final_path = os.path.join(case_dir, f"{final_index:02d}_final_failure_{run_ts}.png")
            with open(final_path, "wb") as f:
                f.write(final_png_bytes)
            allure.attach(
                final_png_bytes,
                name=f"失败现场 ({self.test_name})",
                attachment_type=allure.attachment_type.PNG,
            )
            saved_paths.append(final_path)

        logger.info("已保存并挂载 %d 张失败流程截图至: %s", len(saved_paths), case_dir)
        return saved_paths

    def clear(self) -> None:
        """清空内存缓冲区"""
        self._steps.clear()


def _format_step_title(func: Callable, title: str, args: Tuple, kwargs: dict) -> str:
    """安全格式化步骤标题中的参数占位符"""
    if "{" not in title:
        return title
    try:
        bound = inspect.signature(func).bind_partial(*args, **kwargs)
        bound.apply_defaults()
        return title.format(**bound.arguments)
    except Exception:
        return title


def capture_flow_step(title: str) -> Callable:
    """
    结合 Allure Step 与失败时按业务步骤截图回放的装饰器。
    - 正常执行时仅将截图缓存在内存，通过后自动丢弃。
    - 用例失败时由 pytest_runtest_makereport 按顺序落盘并挂载至 Allure。
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            formatted = _format_step_title(func, title, args, kwargs)
            step_failed = False
            with allure.step(formatted):
                try:
                    return func(*args, **kwargs)
                except Exception:
                    step_failed = True
                    raise
                finally:
                    recorder = get_active_recorder()
                    if recorder is not None:
                        label = f"{formatted} [FAILED]" if step_failed else formatted
                        recorder.capture(label)

        return wrapper

    return decorator


def take_page_screenshot(page: Page, filename: str, full_page: bool = True) -> Optional[str]:
    """
    截取页面全屏截图
    :param page: Playwright Page 对象
    :param filename: 文件名（不含路径），如 "login_20260101_120000.png"
    :param full_page: 是否全屏截图
    :return: 截图完整路径，失败返回 None
    """
    try:
        settings = SettingsManager()
        screenshot_dir = settings.screenshot_dir
        os.makedirs(screenshot_dir, exist_ok=True)
        filepath = os.path.join(screenshot_dir, filename)
        page.screenshot(path=filepath, full_page=full_page)
        logger.info("截图已保存: %s", filepath)
        return filepath
    except Exception as exc:
        logger.warning("截图失败 (%s): %s", filename, exc)
        return None


def take_page_screenshot_with_ts(page: Page, prefix: str = "page", full_page: bool = True) -> Optional[str]:
    """
    截取页面全屏截图，文件名自动加精确到毫秒的时间戳，防止同秒覆盖
    :param page: Playwright Page 对象
    :param prefix: 文件名前缀
    :param full_page: 是否全屏截图
    :return: 截图完整路径，失败返回 None
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
    filename = f"{prefix}_{timestamp}.png"
    return take_page_screenshot(page, filename, full_page)
