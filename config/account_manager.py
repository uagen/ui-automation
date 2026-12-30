"""
账号配置管理器
从 YAML 文件加载测试账号，支持 secrets 变量引用
"""

import logging
import os
import re
from typing import Any, Dict, Optional

import yaml

logger = logging.getLogger(__name__)


class AccountManager:
    """账号配置管理器 - 单例模式（支持 reset/reload）"""

    _instance = None
    _accounts: Dict[str, Any] = {}
    _secrets: Dict[str, Any] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._accounts and not self._secrets:
            self._load_all()

    @classmethod
    def reset(cls) -> None:
        """重置单例缓存"""
        cls._accounts = {}
        cls._secrets = {}
        cls._instance = None

    def reload(self) -> None:
        """重新从磁盘加载账号与密钥"""
        self._load_all()

    def _load_all(self):
        """加载账号配置和密钥"""
        config_dir = os.path.dirname(__file__)

        # 1. 加载密钥
        secrets_file = os.path.join(config_dir, "accounts", "secrets.yaml")
        if os.path.exists(secrets_file):
            with open(secrets_file, "r", encoding="utf-8") as f:
                self._secrets = yaml.safe_load(f) or {}
        else:
            logger.warning("secrets.yaml 不存在，如需使用密钥引用请创建 config/accounts/secrets.yaml")
            self._secrets = {}

        # 2. 加载账号配置
        accounts_file = os.path.join(config_dir, "accounts", "accounts.yaml")
        with open(accounts_file, "r", encoding="utf-8") as f:
            raw_accounts = yaml.safe_load(f) or {}

        # 3. 解析 ${SECRETS.XXX} 变量引用
        self._accounts = self._resolve_secrets(raw_accounts)

    def _resolve_secrets(self, data) -> Any:
        """递归解析 ${SECRETS.XXX} 变量引用（同时支持环境变量回退）"""
        if isinstance(data, str):
            pattern = r'^\$\{SECRETS\.(\w+)\}$'
            match = re.match(pattern, data)
            if match:
                key = match.group(1)
                if key in self._secrets:
                    return self._secrets[key]
                env_val = os.getenv(key)
                if env_val is not None:
                    return env_val
                logger.warning("密钥 %s 未在 secrets.yaml 或环境变量中定义", key)
                return ""
            return data
        elif isinstance(data, dict):
            return {k: self._resolve_secrets(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [self._resolve_secrets(item) for item in data]
        return data

    def get_account(self, site: str, account_type: str = "valid_user") -> Optional[Dict[str, str]]:
        """获取指定站点的测试账号"""
        site_accounts = self._accounts.get(site, {})
        if not isinstance(site_accounts, dict):
            return None
        return site_accounts.get(account_type)

    def get_username(self, site: str, account_type: str = "valid_user") -> str:
        """获取用户名/邮箱（兼容 email / username / Account 字段）"""
        account = self.get_account(site, account_type)
        if account:
            return account.get("email") or account.get("username") or account.get("Account", "")
        return ""

    def get_password(self, site: str, account_type: str = "valid_user") -> str:
        """获取密码"""
        account = self.get_account(site, account_type)
        if account:
            return account.get("password", "")
        return ""

    def list_available_accounts(self) -> Dict[str, list]:
        """列出所有可用账号（隐藏密码）"""
        result = {}
        for site, accounts in self._accounts.items():
            if isinstance(accounts, dict):
                result[site] = []
                for acc_type, acc_info in accounts.items():
                    if isinstance(acc_info, dict):
                        identifier = (
                            acc_info.get("email")
                            or acc_info.get("username")
                            or acc_info.get("Account", "")
                        )
                        result[site].append({
                            "type": acc_type,
                            "username": identifier,
                            "password": "******",
                            "description": acc_info.get("description", ""),
                        })
        return result
