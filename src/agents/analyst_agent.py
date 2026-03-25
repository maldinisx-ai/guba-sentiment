"""分析师智能体

分析师智能体特点：
- 数据源：研报、新闻、公司公告
- 决策逻辑：预期管理、发布评级
- 功能：生成"市场共识"、影响其他智能体的预期
- 反应速度：中等

理论依据：
- 预期管理理论
- 羊群效应（分析师作为意见领袖）
- 信息不对称理论
"""
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

from .base import Agent, Decision, DecisionType
from ..models.sentiment import EnrichedSentimentData
from ..models.enums import AgentType
from ..data_sources.base import DataSource

logger = logging.getLogger(__name__)


class Rating(Enum):
    """分析师评级"""
    STRONG_BUY = "strong_buy"    # 强烈买入
    BUY = "buy"                  # 买入
    HOLD = "hold"                # 持有
    SELL = "sell"                # 卖出
    STRONG_SELL = "strong_sell"  # 强烈卖出


@dataclass
class ResearchReport:
    """研报数据"""
    rating: Rating              # 评级
    target_price: float         # 目标价
    current_price: float        # 当前价格
    upside: float               # 上涨空间
    confidence: float           # 置信度
    key_points: List[str]       # 关键观点
    risk_factors: List[str]     # 风险因素
    report_date: datetime       # 报告日期


@dataclass
class MarketConsensus:
    """市场共识"""
    avg_rating: float           # 平均评级 (1-5)
    buy_count: int              # 买入评级数量
    hold_count: int             # 持有评级数量
    sell_count: int             # 卖出评级数量
    avg_target_price: float     # 平均目标价
    consensus_strength: float   # 共识强度 (0-1)


class AnalystAgent(Agent):
    """分析师智能体

    决策流程：
    1. 分析研报和新闻
    2. 生成评级
    3. 发布市场共识
    4. 影响其他智能体预期
    """

    # 评级权重（用于计算平均评级）
    RATING_WEIGHTS = {
        Rating.STRONG_BUY: 5,
        Rating.BUY: 4,
        Rating.HOLD: 3,
        Rating.SELL: 2,
        Rating.STRONG_SELL: 1,
    }

    def __init__(
        self,
        name: str,
        data_source: DataSource,
        config: Dict[str, Any]
    ):
        # 分析风格参数
        self.analyst_style = config.get('analyst_style', 'balanced')  # bullish | bearish | balanced
        self.influence_weight = config.get('influence_weight', 0.3)  # 对其他智能体的影响权重
        self.report_frequency = config.get('report_frequency', 7)  # 发布报告频率（天）

        # 评级阈值
        self.strong_buy_threshold = config.get('strong_buy_threshold', 0.30)  # 上涨空间 > 30%
        self.buy_threshold = config.get('buy_threshold', 0.15)  # 上涨空间 > 15%
        self.sell_threshold = config.get('sell_threshold', -0.10)  # 上涨空间 < -10%
        self.strong_sell_threshold = config.get('strong_sell_threshold', -0.25)  # 上涨空间 < -25%

        # 历史报告记录
        self._report_history: Dict[str, List[ResearchReport]] = {}
        self._last_report_date: Dict[str, datetime] = {}

        # 调用父类初始化
        super().__init__(
            name=name,
            agent_type=AgentType.ANALYST,
            data_source=data_source,
            config=config
        )

    def _validate_config(self) -> None:
        """验证配置参数"""
        # 验证影响权重
        influence_weight = self.config.get('influence_weight', 0.3)
        if not 0 <= influence_weight <= 1:
            raise ValueError(
                f"influence_weight must be between 0 and 1, got {influence_weight}"
            )

        # 验证分析风格
        analyst_style = self.config.get('analyst_style', 'balanced')
        if analyst_style not in ['bullish', 'bearish', 'balanced']:
            raise ValueError(
                f"analyst_style must be one of: bullish, bearish, balanced, got {analyst_style}"
            )

        # 验证阈值
        strong_buy = self.config.get('strong_buy_threshold', 0.30)
        buy = self.config.get('buy_threshold', 0.15)
        sell = self.config.get('sell_threshold', -0.10)
        strong_sell = self.config.get('strong_sell_threshold', -0.25)

        if not (strong_buy > buy > sell > strong_sell):
            raise ValueError(
                f"Threshold order must be: strong_buy > buy > sell > strong_sell"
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
            neighbors: 邻居智能体的决策
            current_price: 当前价格
            purchase_price: 买入价格

        Returns:
            投资决策
        """
        logger.info(f"Analyzing {symbol} with AnalystAgent")

        # 如果没有提供当前价格，使用默认值
        if current_price is None:
            current_price = 10.0

        # 1. 获取市场数据
        sentiment_data: EnrichedSentimentData = self.data_source.fetch_data(
            symbol, start_date, end_date
        )

        # 2. 生成研报
        report = self._generate_report(symbol, sentiment_data, current_price)

        # 3. 计算市场共识
        consensus = self._calculate_consensus(symbol)

        # 4. 生成决策
        decision = self._make_decision(symbol, report, consensus, sentiment_data)

        # 5. 记录报告历史
        self._record_report(symbol, report)

        return decision

    def _generate_report(
        self,
        symbol: str,
        sentiment_data: EnrichedSentimentData,
        current_price: float
    ) -> ResearchReport:
        """生成研报

        基于市场情绪和数据生成评级和目标价
        """
        # 1. 计算目标价（基于情绪数据）
        target_price = self._calculate_target_price(
            sentiment_data, current_price
        )

        # 2. 计算上涨空间
        upside = (target_price - current_price) / current_price

        # 3. 确定评级
        rating = self._determine_rating(upside, sentiment_data)

        # 4. 提取关键观点
        key_points = self._extract_key_points(sentiment_data)

        # 5. 识别风险因素
        risk_factors = self._identify_risks(sentiment_data)

        # 6. 计算置信度
        confidence = self._calculate_confidence(sentiment_data)

        return ResearchReport(
            rating=rating,
            target_price=target_price,
            current_price=current_price,
            upside=upside,
            confidence=confidence,
            key_points=key_points,
            risk_factors=risk_factors,
            report_date=datetime.now()
        )

    def _calculate_target_price(
        self,
        sentiment_data: EnrichedSentimentData,
        current_price: float
    ) -> float:
        """计算目标价

        基于情绪数据和分析师风格
        """
        # 基础目标价 = 当前价格
        base_price = current_price

        # 根据情绪调整
        sentiment_adjustment = sentiment_data.avg_sentiment * 0.2  # 20% 情绪影响

        # 根据分析师风格调整
        style_adjustment = 0
        if self.analyst_style == 'bullish':
            style_adjustment = 0.1  # 看涨分析师 +10%
        elif self.analyst_style == 'bearish':
            style_adjustment = -0.05  # 看跌分析师 -5%

        # 计算目标价
        target_price = base_price * (1 + sentiment_adjustment + style_adjustment)

        # 确保目标价为正
        return max(target_price, 0.01)

    def _determine_rating(
        self,
        upside: float,
        sentiment_data: EnrichedSentimentData
    ) -> Rating:
        """确定评级

        基于上涨空间和市场情绪
        """
        # 考虑分析师风格
        if self.analyst_style == 'bullish':
            upside += 0.05  # 看涨分析师更倾向于积极评级
        elif self.analyst_style == 'bearish':
            upside -= 0.05  # 看跌分析师更倾向于保守评级

        # 基于上涨空间确定评级
        if upside >= self.strong_buy_threshold:
            return Rating.STRONG_BUY
        elif upside >= self.buy_threshold:
            return Rating.BUY
        elif upside <= self.strong_sell_threshold:
            return Rating.STRONG_SELL
        elif upside <= self.sell_threshold:
            return Rating.SELL
        else:
            return Rating.HOLD

    def _extract_key_points(
        self,
        sentiment_data: EnrichedSentimentData
    ) -> List[str]:
        """提取关键观点

        基于话题分布和情绪数据
        """
        key_points = []

        # 基于话题分布
        if sentiment_data.topic_distribution:
            top_topics = sorted(
                sentiment_data.topic_distribution.items(),
                key=lambda x: x[1],
                reverse=True
            )[:3]

            for topic, weight in top_topics:
                key_points.append(f"市场关注: {topic}")

        # 基于情绪趋势
        if sentiment_data.avg_sentiment > 0.3:
            key_points.append("市场情绪积极")
        elif sentiment_data.avg_sentiment < -0.3:
            key_points.append("市场情绪消极")
        else:
            key_points.append("市场情绪中性")

        # 基于数据质量
        if sentiment_data.data_quality_score > 0.7:
            key_points.append("数据质量良好")

        return key_points

    def _identify_risks(
        self,
        sentiment_data: EnrichedSentimentData
    ) -> List[str]:
        """识别风险因素"""
        risks = []

        # 情绪波动风险
        if sentiment_data.sentiment_std > 0.5:
            risks.append("市场情绪波动较大")

        # 数据质量风险
        if sentiment_data.data_quality_score < 0.5:
            risks.append("数据质量不足")

        # 紧迫度风险
        if sentiment_data.urgency_score > 0.7:
            risks.append("市场关注度较高，波动风险增加")

        # 负面情绪风险
        if sentiment_data.negative_ratio > 0.5:
            risks.append("负面情绪占比较高")

        return risks

    def _calculate_confidence(
        self,
        sentiment_data: EnrichedSentimentData
    ) -> float:
        """计算置信度

        基于数据质量和样本量
        """
        confidence = sentiment_data.confidence_score

        # 调整置信度
        if sentiment_data.post_count < 20:
            confidence *= 0.7
        elif sentiment_data.post_count < 50:
            confidence *= 0.9

        return min(confidence, 1.0)

    def _calculate_consensus(self, symbol: str) -> MarketConsensus:
        """计算市场共识

        基于历史报告
        """
        history = self._report_history.get(symbol, [])

        if not history:
            # 无历史记录，返回中性共识
            return MarketConsensus(
                avg_rating=3.0,
                buy_count=0,
                hold_count=0,
                sell_count=0,
                avg_target_price=10.0,
                consensus_strength=0.0
            )

        # 计算平均评级
        total_weight = 0
        weighted_sum = 0
        buy_count = 0
        hold_count = 0
        sell_count = 0
        target_prices = []

        for report in history:
            weight = self.RATING_WEIGHTS[report.rating]
            weighted_sum += weight
            total_weight += 1

            if report.rating in [Rating.BUY, Rating.STRONG_BUY]:
                buy_count += 1
            elif report.rating == Rating.HOLD:
                hold_count += 1
            else:
                sell_count += 1

            target_prices.append(report.target_price)

        avg_rating = weighted_sum / total_weight if total_weight > 0 else 3.0
        avg_target_price = sum(target_prices) / len(target_prices) if target_prices else 10.0

        # 计算共识强度（基于评级一致性）
        consensus_strength = 0.0
        if total_weight > 1:
            max_count = max(buy_count, hold_count, sell_count)
            consensus_strength = max_count / total_weight

        return MarketConsensus(
            avg_rating=avg_rating,
            buy_count=buy_count,
            hold_count=hold_count,
            sell_count=sell_count,
            avg_target_price=avg_target_price,
            consensus_strength=consensus_strength
        )

    def _make_decision(
        self,
        symbol: str,
        report: ResearchReport,
        consensus: MarketConsensus,
        sentiment_data: EnrichedSentimentData
    ) -> Decision:
        """生成投资决策

        基于评级和市场共识
        """
        # 将评级转换为决策类型
        rating_to_decision = {
            Rating.STRONG_BUY: DecisionType.STRONG_BUY,
            Rating.BUY: DecisionType.BUY,
            Rating.HOLD: DecisionType.HOLD,
            Rating.SELL: DecisionType.SELL,
            Rating.STRONG_SELL: DecisionType.STRONG_SELL,
        }

        decision_type = rating_to_decision[report.rating]

        # 生成理由
        reason = f"评级: {report.rating.value}, 目标价: {report.target_price:.2f}, 上涨空间: {report.upside*100:.1f}%"

        # 添加共识信息
        if consensus.consensus_strength > 0.7:
            reason += f", 市场共识: {'一致看多' if consensus.avg_rating > 3 else '一致看空' if consensus.avg_rating < 3 else '中性'}"

        return Decision(
            agent_name=self.name,
            agent_type=AgentType.ANALYST,
            decision=decision_type,
            confidence=report.confidence,
            reason=reason,
            timestamp=datetime.now(),
            metadata={
                'report': report,
                'consensus': consensus,
                'influence_weight': self.influence_weight,
            }
        )

    def _record_report(self, symbol: str, report: ResearchReport) -> None:
        """记录报告历史"""
        if symbol not in self._report_history:
            self._report_history[symbol] = []

        self._report_history[symbol].append(report)
        self._last_report_date[symbol] = datetime.now()

    def get_report_history(self, symbol: str) -> List[ResearchReport]:
        """获取报告历史"""
        return self._report_history.get(symbol, [])

    def get_consensus(self, symbol: str) -> Optional[MarketConsensus]:
        """获取市场共识"""
        return self._calculate_consensus(symbol)

    def should_publish_report(self, symbol: str) -> bool:
        """判断是否应该发布新报告

        基于发布频率
        """
        if symbol not in self._last_report_date:
            return True

        days_since_last = (datetime.now() - self._last_report_date[symbol]).days
        return days_since_last >= self.report_frequency

    def get_influence_weight(self) -> float:
        """获取影响权重"""
        return self.influence_weight
