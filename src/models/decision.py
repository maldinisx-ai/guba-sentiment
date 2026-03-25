"""决策数据模型"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict

from .enums import AgentType, DecisionType


@dataclass
class Decision:
    """智能体决策"""
    agent_name: str
    agent_type: AgentType
    decision: DecisionType
    confidence: float  # 0.0 - 1.0
    reason: str
    timestamp: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """验证数据"""
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be between 0 and 1, got {self.confidence}")
