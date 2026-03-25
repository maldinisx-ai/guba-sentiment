"""机构投资者智能体

基于基本面分析和估值模型进行决策。
特点：
- 关注财务指标（营收、利润、负债、现金流）
- 使用估值模型（DCF、P/E、P/B）
- 长期持仓（月-年）
- 反应速度慢
- 对市场噪音敏感度低

理论依据：
- 价值投资（Graham & Dodd）
- DCF 估值模型
- 相对估值法
"""
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from dataclasses import dataclass

from .base import Agent, Decision, DecisionType
from ..models.sentiment import EnrichedSentimentData
from ..models.enums import AgentType
from ..data_sources.base import DataSource

logger = logging.getLogger(__name__)


@dataclass
class FinancialMetrics:
    """财务指标"""
    revenue: float = 0.0          # 营收
    net_profit: float = 0.0       # 净利润
    total_assets: float = 0.0     # 总资产
    total_liabilities: float = 0.0 # 总负债
    cash_flow: float = 0.0        # 经营性现金流
    eps: float = 0.0              # 每股收益
    bvps: float = 0.0             # 每股净资产

    # 估值指标
    pe_ratio: float = 0.0         # 市盈率
    pb_ratio: float = 0.0         # 市净率
    ps_ratio: float = 0.0         # 市销率

    # 增长指标
    revenue_growth: float = 0.0   # 营收增长率
    profit_growth: float = 0.0    # 利润增长率


@dataclass
class ValuationResult:
    """估值结果"""
    intrinsic_value: float  # 内在价值
    current_price: float    # 当前价格
    upside: float           # 上涨空间 (%)
    rating: str             # 评级: buy | hold | sell
    confidence: float       # 置信度 (0-1)


class InstituteAgent(Agent):
    """机构投资者智能体

    决策流程：
    1. 获取财务数据
    2. 计算估值指标
    3. 运行估值模型
    4. 生成投资决策
    """

    def __init__(self, name: str, data_source: DataSource, config: Dict[str, Any]):
        # 估值模型参数
        self.discount_rate = config.get('discount_rate', 0.10)  # 折现率 10%
        self.growth_rate = config.get('growth_rate', 0.05)     # 永续增长率 5%
        self.terminal_multiple = config.get('terminal_multiple', 15)  # 终值倍数

        # 估值阈值
        self.buy_threshold = config.get('buy_threshold', 0.20)    # 上涨空间 > 20% 买入
        self.sell_threshold = config.get('sell_threshold', -0.15) # 上涨空间 < -15% 卖出

        # 持仓周期
        self.holding_period = config.get('holding_period', 90)  # 默认持仓 90 天

        # 历史估值记录
        self._valuation_history: Dict[str, list] = {}

        # 调用父类初始化
        super().__init__(
            name=name,
            agent_type=AgentType.INSTITUTE,
            data_source=data_source,
            config=config
        )

        # 估值模型参数
        self.discount_rate = config.get('discount_rate', 0.10)  # 折现率 10%
        self.growth_rate = config.get('growth_rate', 0.05)     # 永续增长率 5%
        self.terminal_multiple = config.get('terminal_multiple', 15)  # 终值倍数

        # 估值阈值
        self.buy_threshold = config.get('buy_threshold', 0.20)    # 上涨空间 > 20% 买入
        self.sell_threshold = config.get('sell_threshold', -0.15) # 上涨空间 < -15% 卖出

        # 持仓周期
        self.holding_period = config.get('holding_period', 90)  # 默认持仓 90 天

        # 历史估值记录
        self._valuation_history: Dict[str, list] = {}

    def _validate_config(self) -> None:
        """验证配置参数"""
        # 验证折现率
        discount_rate = self.config.get('discount_rate', 0.10)
        if not 0.05 <= discount_rate <= 0.20:
            raise ValueError(
                f"discount_rate must be between 0.05 and 0.20, got {discount_rate}"
            )

        # 验证永续增长率
        growth_rate = self.config.get('growth_rate', 0.05)
        if not 0 <= growth_rate <= 0.10:
            raise ValueError(
                f"growth_rate must be between 0 and 0.10, got {growth_rate}"
            )

        # 验证阈值
        buy_threshold = self.config.get('buy_threshold', 0.20)
        sell_threshold = self.config.get('sell_threshold', -0.15)
        if buy_threshold <= sell_threshold:
            raise ValueError(
                f"buy_threshold ({buy_threshold}) must be > sell_threshold ({sell_threshold})"
            )

    def analyze(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        neighbors: Optional[List[Decision]] = None,
        current_price: Optional[float] = None,
        purchase_price: Optional[float] = None
    ) -> Decision:
        """分析并生成投资决策

        Args:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            neighbors: 邻居智能体的决策（机构智能体不使用）
            current_price: 当前股价
            purchase_price: 买入价格（不使用）

        Returns:
            投资决策
        """
        logger.info(f"Analyzing {symbol} with InstituteAgent")

        # 如果没有提供当前价格，使用默认值
        if current_price is None:
            current_price = 10.0  # 默认价格

        # 1. 获取情绪数据（机构智能体对市场情绪不敏感，但仍然获取）
        sentiment_data: EnrichedSentimentData = self.data_source.fetch_data(
            symbol, start_date, end_date
        )

        # 2. 获取财务数据（模拟）
        metrics = self._get_financial_metrics(symbol)

        # 3. 计算估值
        valuation = self._calculate_valuation(symbol, metrics, current_price)

        # 4. 生成决策
        decision = self._make_decision(symbol, valuation, sentiment_data)

        # 5. 记录估值历史
        self._record_valuation(symbol, valuation)

        return decision

    def _get_financial_metrics(self, symbol: str) -> FinancialMetrics:
        """获取财务指标（模拟实现）

        实际应用中，应该从财报数据库或 API 获取
        """
        # 模拟数据 - 实际应该从数据源获取
        return FinancialMetrics(
            revenue=10_000_000_000,      # 100亿营收
            net_profit=1_500_000_000,     # 15亿净利润
            total_assets=50_000_000_000,  # 500亿总资产
            total_liabilities=20_000_000_000,  # 200亿总负债
            cash_flow=2_000_000_000,      # 20亿现金流
            eps=3.5,                     # 每股收益 3.5元
            bvps=25.0,                   # 每股净资产 25元
            pe_ratio=15.0,               # 市盈率 15倍
            pb_ratio=2.1,                # 市净率 2.1倍
            ps_ratio=1.5,                # 市销率 1.5倍
            revenue_growth=0.12,         # 营收增长 12%
            profit_growth=0.15,          # 利润增长 15%
        )

    def _calculate_valuation(
        self,
        symbol: str,
        metrics: FinancialMetrics,
        current_price: float
    ) -> ValuationResult:
        """计算估值（使用 DCF 模型）

        DCF (Discounted Cash Flow) 现金流折现模型：
        1. 预测未来现金流
        2. 计算终值
        3. 折现到现值
        4. 得到每股内在价值
        """
        # 1. DCF 估值
        dcf_value = self._dcf_valuation(metrics)

        # 2. 相对估值（P/E、P/B）
        pe_value = metrics.eps * 18.0  # 假设合理 P/E = 18
        pb_value = metrics.bvps * 2.5  # 假设合理 P/B = 2.5

        # 3. 综合估值（加权平均）
        intrinsic_value = (
            dcf_value * 0.5 +   # DCF 权重 50%
            pe_value * 0.3 +    # P/E 权重 30%
            pb_value * 0.2      # P/B 权重 20%
        )

        # 4. 计算上涨空间
        upside = (intrinsic_value - current_price) / current_price

        # 5. 确定评级
        if upside > self.buy_threshold:
            rating = "buy"
        elif upside < self.sell_threshold:
            rating = "sell"
        else:
            rating = "hold"

        # 6. 计算置信度（基于数据质量）
        confidence = self._calculate_confidence(metrics)

        return ValuationResult(
            intrinsic_value=intrinsic_value,
            current_price=current_price,
            upside=upside,
            rating=rating,
            confidence=confidence
        )

    def _dcf_valuation(self, metrics: FinancialMetrics) -> float:
        """DCF 现金流折现模型"""
        # 简化的 DCF 模型
        # 假设未来 5 年现金流，按增长率增长
        cash_flow = metrics.cash_flow
        terminal_value = cash_flow * (1 + self.growth_rate) / (
            self.discount_rate - self.growth_rate
        ) * self.terminal_multiple

        # 折现未来现金流
        pv_cash_flows = 0
        for year in range(1, 6):
            projected_cf = cash_flow * (1 + metrics.revenue_growth) ** year
            pv = projected_cf / (1 + self.discount_rate) ** year
            pv_cash_flows += pv

        # 折现终值
        pv_terminal = terminal_value / (1 + self.discount_rate) ** 5

        # 计算企业价值
        enterprise_value = pv_cash_flows + pv_terminal

        # 简化：假设总股本为 43 亿股（平安银行）
        shares_outstanding = 4_300_000_000

        # 每股内在价值
        intrinsic_value_per_share = enterprise_value / shares_outstanding

        return intrinsic_value_per_share

    def _calculate_confidence(self, metrics: FinancialMetrics) -> float:
        """计算估值置信度

        考虑因素：
        - 数据完整性
        - 增长率稳定性
        - 行业前景
        """
        confidence = 0.5  # 基础置信度

        # 数据完整性加分
        if metrics.revenue > 0:
            confidence += 0.1
        if metrics.net_profit > 0:
            confidence += 0.1
        if metrics.cash_flow > 0:
            confidence += 0.1

        # 增长率稳定性加分
        if 0.05 <= metrics.revenue_growth <= 0.20:
            confidence += 0.1
        if 0.05 <= metrics.profit_growth <= 0.25:
            confidence += 0.1

        return min(confidence, 1.0)

    def _make_decision(
        self,
        symbol: str,
        valuation: ValuationResult,
        sentiment_data: EnrichedSentimentData
    ) -> Decision:
        """生成投资决策"""
        # 基于估值评级生成决策
        if valuation.rating == "buy":
            decision_type = DecisionType.BUY
            reason = f"估值偏低，上涨空间 {valuation.upside*100:.1f}%"
        elif valuation.rating == "sell":
            decision_type = DecisionType.SELL
            reason = f"估值偏高，下跌空间 {abs(valuation.upside)*100:.1f}%"
        else:
            decision_type = DecisionType.HOLD
            reason = "估值合理，建议持有"

        # 机构投资者对市场情绪不敏感，但会参考
        # 如果市场情绪极度悲观，可以视为买入机会
        if sentiment_data.is_bearish() and valuation.rating != "sell":
            decision_type = DecisionType.BUY
            reason = "市场恐慌，基本面优质，逢低买入"

        return Decision(
            agent_name=self.name,
            agent_type=AgentType.INSTITUTE,
            decision=decision_type,
            confidence=valuation.confidence,
            reason=reason,
            timestamp=datetime.now(),
            metadata={
                'valuation': valuation,
            }
        )

    def _record_valuation(self, symbol: str, valuation: ValuationResult) -> None:
        """记录估值历史"""
        if symbol not in self._valuation_history:
            self._valuation_history[symbol] = []

        self._valuation_history[symbol].append({
            'timestamp': datetime.now(),
            'intrinsic_value': valuation.intrinsic_value,
            'current_price': valuation.current_price,
            'upside': valuation.upside,
            'rating': valuation.rating,
        })

    def get_valuation_history(self, symbol: str) -> list:
        """获取估值历史"""
        return self._valuation_history.get(symbol, [])

    def should_rebalance(
        self,
        symbol: str,
        current_price: float,
        holding_days: int
    ) -> bool:
        """判断是否需要调仓

        机构投资者不会频繁交易，只有在以下情况才会调仓：
        1. 估值偏离较大
        2. 持仓时间超过预期
        3. 基本面发生重大变化
        """
        # 持仓时间检查
        if holding_days < self.holding_period:
            return False

        # 估值偏离检查
        history = self.get_valuation_history(symbol)
        if not history:
            return False

        last_valuation = history[-1]
        intrinsic_value = last_valuation['intrinsic_value']

        # 如果当前价格偏离内在价值超过 30%
        if abs(current_price - intrinsic_value) / intrinsic_value > 0.3:
            return True

        return False
