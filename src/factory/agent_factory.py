"""智能体工厂"""

from typing import Dict, Type
import logging

from ..agents.base import Agent
from ..models.enums import AgentType

logger = logging.getLogger(__name__)


class AgentFactory:
    """智能体工厂 - 负责创建智能体实例"""

    _agent_classes: Dict[AgentType, Type[Agent]] = {}

    @classmethod
    def register_agent_class(cls, agent_type: AgentType, agent_class: Type[Agent]) -> None:
        """
        注册新的智能体类

        Args:
            agent_type: 智能体类型
            agent_class: 智能体类
        """
        cls._agent_classes[agent_type] = agent_class
        logger.info(f"Registered agent class: {agent_type.value} -> {agent_class.__name__}")

    @classmethod
    def create_agent(
        cls,
        agent_type: AgentType,
        name: str,
        data_source,
        config: Dict
    ) -> Agent:
        """
        创建智能体实例

        Args:
            agent_type: 智能体类型
            name: 智能体名称
            data_source: 数据源实例
            config: 配置字典

        Returns:
            Agent: 智能体实例
        """
        if agent_type not in cls._agent_classes:
            raise ValueError(f"Unknown agent type: {agent_type}")

        agent_class = cls._agent_classes[agent_type]
        try:
            # 子类会在内部设置 agent_type，不需要传递
            agent = agent_class(name=name, data_source=data_source, config=config)
            logger.info(f"Created agent: {name} (type: {agent_type.value})")
            return agent
        except Exception as e:
            logger.error(f"Failed to create agent {name}: {e}")
            raise
