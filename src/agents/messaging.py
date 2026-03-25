"""智能体间消息传递系统

实现分析师智能体与其他智能体之间的消息通信机制。
"""
import logging
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class MessageType(str, Enum):
    """消息类型枚举"""
    RATING_UPDATE = "rating_update"  # 评级更新
    CONSENSUS_ALERT = "consensus_alert"  # 共识预警
    MARKET_SIGNAL = "market_signal"  # 市场信号
    SENTIMENT_SHIFT = "sentiment_shift"  # 情绪转变


@dataclass
class AgentMessage:
    """智能体消息"""
    message_type: MessageType
    sender_id: str
    sender_type: str  # "analyst", "retail", "institute"
    stock_id: str
    timestamp: datetime
    content: Dict[str, Any]
    influence_weight: float = 1.0
    priority: int = 0


class MessageBus:
    """消息总线"""

    def __init__(self):
        self._messages: Dict[str, List[AgentMessage]] = {}
        self._global_messages: List[AgentMessage] = []
        logger.info("MessageBus initialized")

    def publish(self, message: AgentMessage) -> None:
        """发布消息"""
        if message.stock_id:
            if message.stock_id not in self._messages:
                self._messages[message.stock_id] = []
            self._messages[message.stock_id].append(message)
        else:
            self._global_messages.append(message)

    def get_messages(
        self,
        stock_id: Optional[str] = None,
        message_type: Optional[MessageType] = None,
        sender_type: Optional[str] = None,
        limit: Optional[int] = None
    ) -> List[AgentMessage]:
        """获取消息"""
        messages = self._global_messages if stock_id is None else self._messages.get(stock_id, [])

        filtered = []
        for msg in messages:
            if message_type and msg.message_type != message_type:
                continue
            if sender_type and msg.sender_type != sender_type:
                continue
            filtered.append(msg)

        filtered.sort(key=lambda m: (m.priority, m.timestamp), reverse=True)
        if limit:
            filtered = filtered[:limit]

        return filtered

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        total_messages = sum(len(msgs) for msgs in self._messages.values()) + len(self._global_messages)
        return {
            "total_messages": total_messages,
            "stocks_tracked": len(self._messages),
            "global_messages": len(self._global_messages)
        }

    def clear_messages(self, stock_id: Optional[str] = None) -> int:
        """清理消息"""
        if stock_id is None:
            count = len(self._global_messages)
            self._global_messages = []
        else:
            messages = self._messages.get(stock_id, [])
            count = len(messages)
            self._messages[stock_id] = []
        return count
