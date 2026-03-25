"""配置加载器"""

import os
import yaml
from typing import List, Dict, Any
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


def load_config():
    """加载配置 - 返回 ConfigLoader 实例"""
    return ConfigLoader()


class ConfigLoader:
    """配置加载器"""

    def __init__(self, config_dir: str = None):
        """初始化配置加载器

        Args:
            config_dir: 配置文件目录，默认为项目根目录的 config/
        """
        if config_dir is None:
            # 默认配置目录
            project_root = Path(__file__).parent.parent.parent
            config_dir = project_root / 'config'
        self.config_dir = Path(config_dir)

    def load_source_configs(self) -> List[Dict[str, Any]]:
        """加载数据源配置（使用默认路径）"""
        config_path = self.config_dir / 'source_configs.yaml'
        return self._load_source_configs(str(config_path))

    def load_agent_configs(self) -> List[Dict[str, Any]]:
        """加载智能体配置（使用默认路径）"""
        config_path = self.config_dir / 'agent_configs.yaml'
        return self._load_agent_configs(str(config_path))

    @staticmethod
    def _load_agent_configs(config_path: str) -> List[Dict[str, Any]]:
        """
        加载智能体配置

        只对启用的智能体进行环境变量验证

        Args:
            config_path: YAML 配置文件路径

        Returns:
            配置字典列表
        """
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        agents = config.get('agents', [])
        for agent in agents:
            # 只对启用的智能体进行环境变量替换和验证
            if agent.get('enabled', False) and 'config' in agent:
                agent['config'] = ConfigLoader._replace_env_vars(agent['config'])

        return agents

    @staticmethod
    def _load_source_configs(config_path: str) -> List[Dict[str, Any]]:
        """
        加载数据源配置

        只对启用的数据源进行环境变量验证

        Args:
            config_path: YAML 配置文件路径

        Returns:
            配置字典列表
        """
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        sources = config.get('data_sources', [])
        for source in sources:
            # 只对启用的数据源进行环境变量替换和验证
            if source.get('enabled', False) and 'config' in source:
                source['config'] = ConfigLoader._replace_env_vars(source['config'])

        return sources

    @staticmethod
    def _replace_env_vars(config: Dict[str, Any]) -> Dict[str, Any]:
        """
        替换环境变量，验证关键变量

        关键环境变量（_KEY、_SECRET、_TOKEN、_PASSWORD、_URL 等）必须设置

        Args:
            config: 原始配置字典

        Returns:
            替换后的配置字典

        Raises:
            ValueError: 如果关键环境变量未设置
        """
        result = {}
        for key, value in config.items():
            if isinstance(value, str) and value.startswith('${') and value.endswith('}'):
                env_var = value[2:-1]
                env_value = os.getenv(env_var)

                # 检查是否为关键环境变量
                is_critical = any(env_var.endswith(suffix) for suffix in [
                    '_KEY', '_SECRET', '_TOKEN', '_PASSWORD',
                    '_URL', '_ENDPOINT', '_API'
                ])

                if env_value is None:
                    if is_critical:
                        raise ValueError(
                            f"Critical environment variable '{env_var}' is not set. "
                            f"Please set it before running the application."
                        )
                    else:
                        # 非关键变量，使用原始值作为默认值
                        logger.warning(f"Environment variable '{env_var}' not set, using default value")
                        result[key] = value
                else:
                    result[key] = env_value
            else:
                result[key] = value
        return result


__all__ = ['load_config', 'ConfigLoader']
