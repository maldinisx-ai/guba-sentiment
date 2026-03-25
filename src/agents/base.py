"""智能体抽象基类"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, Any
import logging

from ..models.enums import AgentType, DecisionType
from ..models.decision import Decision
from ..data_sources.base import DataSource

logger = logging.getLogger(__name__)


class Agent(ABC):
    """智能体抽象基类"""

    def __init__(
        self,
        name: str,
        agent_type: AgentType,
        data_source: DataSource,
        config: Dict[str, Any]
    ):
        self.name = name
        self.agent_type = agent_type
        self.data_source = data_source
        self.config = config
        self._validate_config()

    @abstractmethod
    def _validate_config(self) -> None:
        """验证智能体配置"""
        pass

    @abstractmethod
    def analyze(self, symbol: str, start_date: datetime, end_date: datetime) -> Decision:
        """
        分析并做出决策

        Args:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            Decision: 决策对象
        """
        pass

    def get_name(self) -> str:
        return self.name

    def get_type(self) -> AgentType:
        return self.agent_type

    def get_data_source(self) -> DataSource:
        return self.data_source

    def _log_decision(self, decision: Decision) -> None:
        """记录决策日志"""
        logger.info(
            f"Agent {self.name} made decision: {decision.decision.value} "
            f"with confidence {decision.confidence:.2f}. "
            f"Reason: {decision.reason}"
        )
