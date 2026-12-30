#!/usr/bin/env python3
"""
验证 YAML 配置文件能正确加载
用法:
    python check_config.py
    TEST_ENV=demo python check_config.py   # 切换环境
"""

import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.account_manager import AccountManager
from config.env_manager import EnvManager
from config.settings_manager import SettingsManager


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    print("=" * 60)
    print("验证 YAML 分层配置加载")
    print("=" * 60)

    # 1. 环境配置
    print("\n[EnvManager]")
    env = EnvManager()
    print(f"  当前环境: {env.current_env}")
    sites = env.get_sites()
    if not sites:
        print("  (当前环境未配置 web 站点)")
    for site, site_cfg in sites.items():
        print(f"  - {site}: base_url={site_cfg.get('base_url', '')} mode={site_cfg.get('routing_mode', 'history')}")
        if site_cfg.get("login_url"):
            print(f"    login_url={env.get_full_url(site, 'login_url')}")
    print(f"  超时配置: page_load={env.get_timeout('page_load')}ms element_wait={env.get_timeout('element_wait')}ms")

    # 2. 账号配置
    print("\n[AccountManager]")
    accounts = AccountManager()
    available = accounts.list_available_accounts()
    for site, acc_list in available.items():
        print(f"  [{site}]")
        for acc in acc_list:
            print(f"    - {acc['type']}: {acc['username']} / {acc['password']} ({acc['description']})")

    # 3. 框架设置
    print("\n[SettingsManager]")
    settings = SettingsManager()
    print(f"  浏览器类型: {settings.browser_type}")
    print(f"  无头模式: {settings.headless}")
    print(f"  视口: {settings.viewport}")
    print(f"  持久化 profile: {settings.persistent} ({settings.profile_dir})")
    print(f"  移动端模拟: {settings.mobile_enabled} ({settings.mobile_device})")
    print(f"  截图目录: {settings.screenshot_dir}")
    print(f"  日志目录: {settings.log_dir}")
    print(f"  HTML报告路径: {settings.html_report_path}")
    print(f"  Allure结果目录: {settings.allure_results_dir}")

    print("\n" + "=" * 60)
    print("配置加载完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
