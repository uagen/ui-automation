"""
跨端E2E自动化测试框架 - 主入口

使用方法:
    python main.py                         # 执行所有用例（默认生成 pytest-html 报告）
    python main.py --web                   # 仅执行Web用例
    python main.py --app                   # 仅执行APP用例
    python main.py --allure                # 执行用例并生成Allure报告
    python main.py --allure-open           # 执行用例并自动打开Allure报告
    python main.py --no-report             # 不生成HTML报告
    python main.py --test <path>           # 执行指定测试文件/目录
"""

import argparse
import logging
import os
import shutil
import subprocess
import sys

import pytest

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.settings_manager import SettingsManager

logger = logging.getLogger(__name__)


def run_tests(mode="all", test_path=None, report=True, enable_allure=False, allure_open=False):
    """执行测试并按配置生成报告"""
    settings = SettingsManager()
    pytest_args = [
        "-v",
        "-s",
        "--tb=short",
    ]

    if test_path:
        pytest_args.append(test_path)
    elif mode == "web":
        pytest_args.append("test_cases/web_test/")
    elif mode == "app":
        pytest_args.append("test_cases/app_test/")
    else:
        pytest_args.append("test_cases/")

    allure_results_dir = settings.allure_results_dir
    allure_report_dir = settings.allure_report_dir
    if enable_allure:
        os.makedirs(allure_results_dir, exist_ok=True)
        pytest_args.extend([
            "--alluredir", allure_results_dir,
            "--clean-alluredir",
        ])

    if report and settings.html_report_enabled:
        html_path = settings.html_report_path
        os.makedirs(os.path.dirname(html_path) or ".", exist_ok=True)
        pytest_args.extend([
            f"--html={html_path}",
            "--self-contained-html",
        ])

    logger.info("运行模式: %s | HTML报告: %s | Allure报告: %s", mode.upper(), report, enable_allure)

    result = pytest.main(pytest_args)

    if enable_allure:
        logger.info("生成 Allure 报告: %s -> %s", allure_results_dir, allure_report_dir)
        try:
            allure_bin = shutil.which("allure")
            if not allure_bin:
                raise FileNotFoundError("allure")
            if os.path.exists(allure_report_dir):
                shutil.rmtree(allure_report_dir)
            cmd = [allure_bin, "generate", allure_results_dir, "-o", allure_report_dir]
            version_out = subprocess.run(
                [allure_bin, "--version"],
                capture_output=True,
                text=True,
                check=False,
            )
            major = (version_out.stdout or "").strip().split(".")[0]
            if major.isdigit() and int(major) < 3:
                cmd.append("--clean")
            subprocess.run(cmd, check=True)
            logger.info("Allure 报告已生成: %s", allure_report_dir)
            if allure_open:
                subprocess.run([allure_bin, "open", allure_report_dir], check=False)
        except FileNotFoundError:
            logger.error("未安装 Allure CLI，请参考官方文档安装（如 scoop/brew/npm install -g allure-commandline）")
        except Exception as exc:
            logger.error("Allure 报告生成失败: %s", exc)

    return result


def parse_args():
    parser = argparse.ArgumentParser(description="跨端E2E自动化测试框架 - 主入口")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--web", action="store_true", help="仅执行 Web 用例")
    group.add_argument("--app", action="store_true", help="仅执行 APP 用例")
    parser.add_argument("--test", dest="test_path", default=None, help="执行指定测试文件或目录")
    parser.add_argument("--no-report", action="store_true", help="不生成 HTML 报告")
    parser.add_argument("--allure", action="store_true", help="生成 Allure 报告")
    parser.add_argument("--allure-open", action="store_true", help="生成并打开 Allure 报告")
    return parser.parse_args()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    args = parse_args()
    mode = "web" if args.web else ("app" if args.app else "all")
    enable_allure = args.allure or args.allure_open
    exit_code = run_tests(
        mode=mode,
        test_path=args.test_path,
        report=not args.no_report,
        enable_allure=enable_allure,
        allure_open=args.allure_open,
    )
    sys.exit(exit_code)
