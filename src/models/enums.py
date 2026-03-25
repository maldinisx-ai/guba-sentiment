"""枚举类型"""

from enum import Enum


class AgentType(Enum):
    """智能体类型"""
    RETAIL = "retail"
    INSTITUTE = "institute"
    ANALYST = "analyst"
    MARKET_MAKER = "market_maker"


class DecisionType(Enum):
    """决策类型"""
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"
    STRONG_BUY = "strong_buy"
    STRONG_SELL = "strong_sell"
