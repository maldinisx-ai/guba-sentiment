"""市场环境层 - OASIS风格

市场环境负责：
1. 维护市场状态（股价、交易量等）
2. 协调多个智能体的交互
3. 收集并聚合所有智能体的决策
4. 执行市场出清
5. 更新市场状态

基于OASIS (Open AI Social Interaction Simulator) 理念
"""

import logging
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
import numpy as np

from ..agents.base import Agent
from ..models.decision import Decision
from ..models.enums import DecisionType

logger = logging.getLogger(__name__)


@dataclass
class MarketState:
    """市场状态"""
    symbol: str
    current_price: float
    previous_price: float
    volume: int
    timestamp: datetime

    # 买卖压力
    buy_pressure: float = 0.0  # 买入压力总和
    sell_pressure: float = 0.0  # 卖出压力总和

    # 参与者统计
    participant_count: int = 0
    buy_count: int = 0
    sell_count: int = 0
    hold_count: int = 0

    def price_change_pct(self) -> float:
        """价格变化百分比"""
        if self.previous_price == 0:
            return 0.0
        return (self.current_price - self.previous_price) / self.previous_price

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'symbol': self.symbol,
            'current_price': self.current_price,
            'previous_price': self.previous_price,
            'price_change_pct': self.price_change_pct(),
            'volume': self.volume,
            'timestamp': self.timestamp.isoformat(),
            'buy_pressure': self.buy_pressure,
            'sell_pressure': self.sell_pressure,
            'participant_count': self.participant_count,
            'buy_count': self.buy_count,
            'sell_count': self.sell_count,
            'hold_count': self.hold_count,
        }


@dataclass
class AgentInteraction:
    """智能体交互记录"""
    agent_name: str
    agent_type: str
    decision: DecisionType
    confidence: float
    timestamp: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MarketRoundResult:
    """一轮市场交互的结果"""
    round_number: int
    timestamp: datetime
    market_state: MarketState
    decisions: List[Decision]
    interactions: List[AgentInteraction]

    # 统计信息
    avg_confidence: float = 0.0
    consensus: Optional[DecisionType] = None  # 共识决策
    consensus_strength: float = 0.0  # 共识强度 (0-1)

    def calculate_statistics(self):
        """计算统计信息"""
        if not self.decisions:
            return

        # 平均置信度
        self.avg_confidence = np.mean([d.confidence for d in self.decisions])

        # 共识分析
        decision_counts = {}
        for d in self.decisions:
            decision_counts[d.decision] = decision_counts.get(d.decision, 0) + 1

        if decision_counts:
            # 找出最多的决策
            self.consensus = max(decision_counts, key=decision_counts.get)
            self.consensus_strength = decision_counts[self.consensus] / len(self.decisions)


class MarketEnvironment:
    """市场环境 - OASIS风格

    负责协调多个智能体的交互和市场状态更新
    """

    def __init__(
        self,
        symbol: str,
        initial_price: float,
        price_volatility: float = 0.02,  # 价格波动率
        volume_base: int = 1000000,  # 基础交易量
    ):
        self.symbol = symbol
        self.initial_price = initial_price
        self.price_volatility = price_volatility
        self.volume_base = volume_base

        # 市场状态
        self.current_state = MarketState(
            symbol=symbol,
            current_price=initial_price,
            previous_price=initial_price,
            volume=volume_base,
            timestamp=datetime.now()
        )

        # 智能体注册表
        self._agents: List[Agent] = []

        # 历史记录
        self._history: List[MarketRoundResult] = []
        self._round_number = 0

        logger.info(
            f"MarketEnvironment initialized for {symbol} "
            f"with initial price {initial_price}"
        )

    def register_agent(self, agent: Agent) -> None:
        """注册智能体"""
        self._agents.append(agent)
        logger.info(f"Registered agent: {agent.get_name()} ({agent.get_type().value})")

    def unregister_agent(self, agent_name: str) -> None:
        """注销智能体"""
        self._agents = [a for a in self._agents if a.get_name() != agent_name]
        logger.info(f"Unregistered agent: {agent_name}")

    def get_agents(self) -> List[Agent]:
        """获取所有注册的智能体"""
        return self._agents.copy()

    def run_round(
        self,
        start_date: datetime,
        end_date: datetime,
        enable_herd_effect: bool = True,
    ) -> MarketRoundResult:
        """
        执行一轮市场交互

        Args:
            start_date: 分析开始日期
            end_date: 分析结束日期
            enable_herd_effect: 是否启用羊群效应

        Returns:
            MarketRoundResult: 本轮结果
        """
        self._round_number += 1
        logger.info(f"=== Round {self._round_number} started ===")

        # 1. 收集所有智能体的决策
        decisions = []
        interactions = []

        for agent in self._agents:
            try:
                # 如果启用羊群效应，传递邻居决策
                neighbors = None
                if enable_herd_effect and len(decisions) > 0:
                    neighbors = decisions[:-1]  # 使用之前智能体的决策作为邻居

                # 获取当前价格和持仓成本（模拟）
                current_price = self.current_state.current_price
                purchase_price = current_price * 0.95  # 假设买入价略低

                # 执行分析
                decision = agent.analyze(
                    symbol=self.symbol,
                    start_date=start_date,
                    end_date=end_date,
                    neighbors=neighbors,
                    current_price=current_price,
                    purchase_price=purchase_price
                )

                decisions.append(decision)

                # 记录交互
                interaction = AgentInteraction(
                    agent_name=decision.agent_name,
                    agent_type=decision.agent_type.value,
                    decision=decision.decision,
                    confidence=decision.confidence,
                    timestamp=decision.timestamp,
                    metadata=decision.metadata
                )
                interactions.append(interaction)

                logger.info(
                    f"  {decision.agent_name}: {decision.decision.value} "
                    f"(confidence: {decision.confidence:.2f})"
                )

            except Exception as e:
                logger.error(f"Error getting decision from {agent.get_name()}: {e}")

        # 2. 更新市场状态
        new_market_state = self._update_market_state(decisions)

        # 3. 创建本轮结果
        result = MarketRoundResult(
            round_number=self._round_number,
            timestamp=datetime.now(),
            market_state=new_market_state,
            decisions=decisions,
            interactions=interactions
        )
        result.calculate_statistics()

        # 4. 保存历史
        self._history.append(result)

        # 5. 更新当前状态
        self.current_state = new_market_state

        logger.info(
            f"=== Round {self._round_number} completed ===\n"
            f"  Price: {new_market_state.current_price:.2f} "
            f"({new_market_state.price_change_pct():+.2%})\n"
            f"  Participants: {new_market_state.participant_count}\n"
            f"  Consensus: {result.consensus.value if result.consensus else 'N/A'} "
            f"(strength: {result.consensus_strength:.2%})"
        )

        return result

    def _update_market_state(self, decisions: List[Decision]) -> MarketState:
        """
        根据决策更新市场状态

        使用简单的供需模型：
        - 买入决策增加买压
        - 卖出决策增加卖压
        - 价格根据净压力调整
        """
        # 计算买卖压力
        buy_pressure = 0.0
        sell_pressure = 0.0
        buy_count = 0
        sell_count = 0
        hold_count = 0

        for decision in decisions:
            # 根据决策类型和置信度计算压力
            weight = decision.confidence

            if decision.decision in [DecisionType.BUY, DecisionType.STRONG_BUY]:
                buy_pressure += weight
                buy_count += 1
            elif decision.decision in [DecisionType.SELL, DecisionType.STRONG_SELL]:
                sell_pressure += weight
                sell_count += 1
            else:
                hold_count += 1

        # 计算净压力
        net_pressure = (buy_pressure - sell_pressure) / max(len(decisions), 1)

        # 更新价格（带随机波动）
        price_change = net_pressure * self.price_volatility
        random_noise = np.random.normal(0, self.price_volatility * 0.1)
        total_change = price_change + random_noise

        new_price = self.current_state.current_price * (1 + total_change)
        new_price = max(new_price, 0.01)  # 价格不能为负

        # 更新交易量
        volume_change = int(self.volume_base * (abs(net_pressure) + 0.1))
        new_volume = max(volume_change, 1000)

        # 创建新状态
        new_state = MarketState(
            symbol=self.symbol,
            current_price=new_price,
            previous_price=self.current_state.current_price,
            volume=new_volume,
            timestamp=datetime.now(),
            buy_pressure=buy_pressure,
            sell_pressure=sell_pressure,
            participant_count=len(decisions),
            buy_count=buy_count,
            sell_count=sell_count,
            hold_count=hold_count
        )

        return new_state

    def get_history(self) -> List[MarketRoundResult]:
        """获取历史记录"""
        return self._history.copy()

    def get_current_state(self) -> MarketState:
        """获取当前市场状态"""
        return self.current_state

    def get_consensus_history(self) -> List[DecisionType]:
        """获取共识历史"""
        return [r.consensus for r in self._history if r.consensus]

    def get_price_history(self) -> List[float]:
        """获取价格历史"""
        return [r.market_state.current_price for r in self._history]

    def reset(self, new_price: Optional[float] = None) -> None:
        """重置市场环境"""
        if new_price is None:
            new_price = self.initial_price

        self.current_state = MarketState(
            symbol=self.symbol,
            current_price=new_price,
            previous_price=new_price,
            volume=self.volume_base,
            timestamp=datetime.now()
        )

        self._history.clear()
        self._round_number = 0

        logger.info(f"MarketEnvironment reset for {self.symbol}")

    def generate_report(self) -> Dict[str, Any]:
        """生成市场报告"""
        if not self._history:
            return {
                'symbol': self.symbol,
                'rounds': 0,
                'message': 'No history available'
            }

        price_history = self.get_price_history()
        consensus_history = self.get_consensus_history()

        # 计算统计
        prices = np.array(price_history)
        returns = np.diff(prices) / prices[:-1]

        return {
            'symbol': self.symbol,
            'rounds': len(self._history),
            'price_stats': {
                'initial': prices[0],
                'current': prices[-1],
                'min': float(np.min(prices)),
                'max': float(np.max(prices)),
                'mean': float(np.mean(prices)),
                'std': float(np.std(prices)),
                'total_return': (prices[-1] - prices[0]) / prices[0],
            },
            'volatility': float(np.std(returns)) if len(returns) > 0 else 0.0,
            'consensus_distribution': {
                str(dt.value): sum(1 for c in consensus_history if c == dt)
                for dt in DecisionType
            },
            'current_state': self.current_state.to_dict(),
        }
