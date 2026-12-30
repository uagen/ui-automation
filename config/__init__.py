"""
配置层
采用分层设计：

config/
├── environments/        # 环境配置（dev/staging/prod）
│   ├── dev.yaml
│   ├── staging.yaml
│   └── prod.yaml
├── accounts/            # 账号配置
│   ├── accounts.yaml    # 测试账号（引用 secrets 中的敏感变量）
│   └── secrets.yaml     # 敏感信息（已 .gitignore）
├── settings/            # 框架设置
│   ├── browser.yaml     # 浏览器参数
│   └── report.yaml      # 报告/日志/截图配置
├── env_manager.py       # 环境配置加载器
├── account_manager.py   # 账号配置加载器
├── settings_manager.py  # 框架设置加载器

使用示例：
    from config.env_manager import EnvManager
    from config.account_manager import AccountManager
    from config.settings_manager import SettingsManager

    env = EnvManager()
    url = env.get_full_url("hpx_shop", "login_url")

    accounts = AccountManager()
    email = accounts.get_username("hpx_shop")
    pwd = accounts.get_password("hpx_shop")

    settings = SettingsManager()
    viewport = settings.viewport
"""
