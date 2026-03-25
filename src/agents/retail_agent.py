"""散户智能体 - 行为金融学版

行为金融学特性：
1. 羊群效应 (Herd Mentality): 跟随其他投资者的决策
2. 损失厌恶 (Loss Aversion): 亏损时非理性决策（系数2.25）
3. 记忆衰减 (Memory Decay): 历史情绪随时间指数衰减
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import numpy as np

from .base import Agent
from ..models.enums import AgentType, DecisionType
from ..models.decision import Decision
from ..models.sentiment import EnrichedSentimentData
from ..data_sources.base import DataSource

logger = logging.getLogger(__name__)


class RetailAgent(Agent):
    """散户智能体 - 行为金融学版"""

    def __init__(self, name: str, data_source: DataSource, config: Dict[str, Any]):
        # 先初始化参数（在调用父类__init__之前，因为_validate_config需要这些参数）
        # 行为金融学参数
        self.herd_factor = config.get('herd_factor', 0.5)  # 羊群效应强度
        self.loss_aversion = config.get('loss_aversion', 2.25)  # 损失厌恶系数
        self.memory_decay = config.get('memory_decay', 0.9)  # 每日记忆衰减率

        # 决策阈值
        self.sentiment_threshold_buy = config.get('sentiment_threshold_buy', 0.6)
        self.sentiment_threshold_sell = config.get('sentiment_threshold_sell', -0.4)
        self.min_post_count = config.get('min_post_count', 50)

        # 数据质量参数
        self.min_views = config.get('min_views', 50)
        self.min_engagement = config.get('min_engagement', 10.0)

        # 历史状态（用于记忆衰减）
        self._historical_sentiments: Dict[str, List[tuple]] = {}  # symbol -> [(date, sentiment), ...]

        # 然后调用父类初始化（会调用_validate_config）
        super().__init__(
            name=name,
            agent_type=AgentType.RETAIL,
            data_source=data_source,
            config=config
        )

    def _validate_config(self) -> None:
        """验证配置"""
        if not 0 <= self.herd_factor <= 1:
            raise ValueError(f"herd_factor must be between 0 and 1, got {self.herd_factor}")

        if self.loss_aversion < 1:
            raise ValueError(f"loss_aversion must be >= 1, got {self.loss_aversion}")

        if not 0 <= self.memory_decay <= 1:
            raise ValueError(f"memory_decay must be between 0 and 1, got {self.memory_decay}")

    def analyze(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        neighbors: Optional[List[Decision]] = None,
        current_price: Optional[float] = None,
        purchase_price: Optional[float] = None
    ) -> Decision:
        """
        分析并做出决策

        Args:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            neighbors: 邻居智能体的决策（用于羊群效应）
            current_price: 当前价格（用于计算盈亏）
            purchase_price: 买入价格（用于计算盈亏）

        Returns:
            Decision: 决策对象
        """
        try:
            # 1. 获取情感数据
            sentiment_data: EnrichedSentimentData = self.data_source.fetch_data(
                symbol, start_date, end_date
            )

            # 2. 数据质量检查
            if not self._is_data_quality_sufficient(sentiment_data):
                return self._create_hold_decision(
                    symbol,
                    "Insufficient data quality or quantity"
                )

            # 3. 计算基础情感分数（带记忆衰减）
            base_sentiment = self._calculate_sentiment_with_memory(symbol, sentiment_data)

            # 4. 应用损失厌恶修正
            adjusted_sentiment = self._apply_loss_aversion(
                base_sentiment,
                current_price,
                purchase_price
            )

            # 5. 应用羊群效应修正
            final_sentiment = self._apply_herd_effect(adjusted_sentiment, neighbors)

            # 6. 做出决策
            decision = self._make_decision(final_sentiment, sentiment_data)

            self._log_decision(decision)
            return decision

        except Exception as e:
            logger.error(f"Error in {self.name} analysis: {e}")
            return self._create_hold_decision(symbol, f"Analysis error: {e}")

    def _is_data_quality_sufficient(self, data: EnrichedSentimentData) -> bool:
        """检查数据质量是否足够"""
        # 检查帖子数量
        if len(data.posts) < self.min_post_count:
            logger.warning(
                f"Insufficient posts: {len(data.posts)} < {self.min_post_count}"
            )
            return False

        # 检查平均参与度
        if data.total_views and data.total_replies:
            avg_engagement = data.total_replies / len(data.posts)
            if avg_engagement < self.min_engagement:
                logger.warning(
                    f"Low engagement: {avg_engagement} < {self.min_engagement}"
                )
                return False

        return True

    def _calculate_sentiment_with_memory(
        self,
        symbol: str,
        sentiment_data: EnrichedSentimentData
    ) -> float:
        """
        计算带记忆衰减的情感分数

        历史情绪按照指数衰减曲线（艾宾浩斯遗忘曲线）
        """
        current_avg = sentiment_data.avg_sentiment
        current_std = sentiment_data.sentiment_std

        # 获取历史情感记录
        history = self._historical_sentiments.get(symbol, [])

        if not history:
            # 无历史，直接返回当前值
            weighted_sentiment = current_avg
        else:
            # 计算历史情感加权和
            weighted_sum = 0.0
            total_weight = 0.0

            today = datetime.now().date()

            for date, past_sentiment in history:
                # 计算天数差
                days_ago = (today - date.date()).days

                # 指数衰减权重
                weight = self.memory_decay ** days_ago

                weighted_sum += past_sentiment * weight
                total_weight += weight

            # 加入当前情感（权重为1）
            weighted_sum += current_avg
            total_weight += 1

            weighted_sentiment = weighted_sum / total_weight if total_weight > 0 else current_avg

        # 保存当前情感到历史
        self._historical_sentiments.setdefault(symbol, []).append(
            (datetime.now(), current_avg)
        )

        # 限制历史记录长度（最多保留30天）
        if len(self._historical_sentiments[symbol]) > 30:
            self._historical_sentiments[symbol] = self._historical_sentiments[symbol][-30:]

        return weighted_sentiment

    def _apply_loss_aversion(
        self,
        sentiment: float,
        current_price: Optional[float],
        purchase_price: Optional[float]
    ) -> float:
        """
        应用损失厌恶修正

        如果当前亏损，负面情绪会被放大（损失厌恶系数）
        """
        if current_price is None or purchase_price is None:
            return sentiment

        # 计算盈亏比例
        pnl_ratio = (current_price - purchase_price) / purchase_price

        if pnl_ratio < 0:
            # 亏损：负面情绪放大
            if sentiment < 0:
                # 负面情绪加重（但不超过-1）
                abs_sentiment = abs(sentiment)
                if abs_sentiment > 0:
                    adjusted = sentiment * min(self.loss_aversion, 1.0 / abs_sentiment)
                else:
                    adjusted = sentiment
            else:
                # 正面情绪衰减
                adjusted = sentiment / self.loss_aversion
        else:
            # 盈利：情绪不变
            adjusted = sentiment

        return max(-1.0, min(1.0, adjusted))

    def _apply_herd_effect(
        self,
        sentiment: float,
        neighbors: Optional[List[Decision]]
    ) -> float:
        """
        应用羊群效应修正

        根据邻居智能体的决策调整情感
        """
        if not neighbors or self.herd_factor == 0:
            return sentiment

        # 计算邻居决策的平均情感倾向
        neighbor_sentiments = []
        for decision in neighbors:
            # 将决策转换为情感分数
            decision_score = self._decision_to_sentiment(decision.decision)
            # 根据置信度加权
            weighted_score = decision_score * decision.confidence
            neighbor_sentiments.append(weighted_score)

        if not neighbor_sentiments:
            return sentiment

        # 计算邻居平均情感
        avg_neighbor_sentiment = np.mean(neighbor_sentiments)

        # 应用羊群效应：向邻居方向偏移
        adjusted = sentiment + self.herd_factor * (avg_neighbor_sentiment - sentiment)

        return max(-1.0, min(1.0, adjusted))

    def _decision_to_sentiment(self, decision_type: DecisionType) -> float:
        """将决策类型转换为情感分数"""
        mapping = {
            DecisionType.STRONG_BUY: 1.0,
            DecisionType.BUY: 0.6,
            DecisionType.HOLD: 0.0,
            DecisionType.SELL: -0.5,
            DecisionType.STRONG_SELL: -1.0,
        }
        return mapping.get(decision_type, 0.0)

    def _make_decision(
        self,
        sentiment: float,
        sentiment_data: EnrichedSentimentData
    ) -> Decision:
        """根据情感分数做出决策"""
        # 计算置信度（基于数据量和一致性）
        confidence = self._calculate_confidence(sentiment, sentiment_data)

        # 决策逻辑
        if sentiment >= self.sentiment_threshold_buy:
            decision_type = DecisionType.BUY
            reason = self._generate_reason(sentiment, sentiment_data, "positive")
        elif sentiment <= self.sentiment_threshold_sell:
            decision_type = DecisionType.SELL
            reason = self._generate_reason(sentiment, sentiment_data, "negative")
        else:
            decision_type = DecisionType.HOLD
            reason = self._generate_reason(sentiment, sentiment_data, "neutral")

        return Decision(
            agent_name=self.name,
            agent_type=self.agent_type,
            decision=decision_type,
            confidence=confidence,
            reason=reason,
            timestamp=datetime.now(),
            metadata={
                'raw_sentiment': sentiment,
                'avg_sentiment': sentiment_data.avg_sentiment,
                'sentiment_std': sentiment_data.sentiment_std,
                'post_count': len(sentiment_data.posts),
                'urgency_score': sentiment_data.urgency_score,
                'topic_distribution': sentiment_data.topic_distribution,
            }
        )

    def _calculate_confidence(
        self,
        sentiment: float,
        sentiment_data: EnrichedSentimentData
    ) -> float:
        """
        计算置信度

        基于因素：
        1. 情感强度（绝对值越大，置信度越高）
        2. 数据量（帖子数量）
        3. 情感一致性（标准差越小，置信度越高）
        """
        # 1. 情感强度 (0-0.4)
        sentiment_strength = min(abs(sentiment), 1.0) * 0.4

        # 2. 数据量 (0-0.3)
        post_count = len(sentiment_data.posts)
        volume_score = min(post_count / (self.min_post_count * 5), 1.0) * 0.3

        # 3. 一致性 (0-0.3)
        consistency_score = max(0, 1.0 - sentiment_data.sentiment_std) * 0.3

        confidence = sentiment_strength + volume_score + consistency_score

        return max(0.1, min(1.0, confidence))

    def _generate_reason(
        self,
        sentiment: float,
        sentiment_data: EnrichedSentimentData,
        sentiment_label: str
    ) -> str:
        """生成决策原因说明"""
        # 提取主要话题
        top_topics = list(sentiment_data.topic_distribution.items())[:3]
        topic_str = ", ".join([f"{k}({v:.1%})" for k, v in top_topics])

        # 紧急度描述
        urgency = sentiment_data.urgency_score
        urgency_desc = "高" if urgency > 0.5 else "中" if urgency > 0.3 else "低"

        base_reason = (
            f"情感指数: {sentiment:.2f} ({'积极' if sentiment > 0 else '消极'})，"
            f"数据量: {len(sentiment_data.posts)}条，"
            f"紧急度: {urgency_desc}({urgency:.2f})，"
            f"主要话题: {topic_str}"
        )

        # 添加行为金融学因素
        behavioral_factors = []
        if self.herd_factor > 0.3:
            behavioral_factors.append(f"羊群效应因子{self.herd_factor}")
        if self.loss_aversion > 1.5:
            behavioral_factors.append(f"损失厌恶系数{self.loss_aversion}")

        if behavioral_factors:
            base_reason += f"，行为因素: {', '.join(behavioral_factors)}"

        return base_reason

    def _create_hold_decision(self, symbol: str, reason: str) -> Decision:
        """创建持仓决策（用于异常情况）"""
        return Decision(
            agent_name=self.name,
            agent_type=self.agent_type,
            decision=DecisionType.HOLD,
            confidence=0.0,
            reason=reason,
            timestamp=datetime.now(),
            metadata={'symbol': symbol}
        )

    def reset_memory(self, symbol: Optional[str] = None) -> None:
        """
        重置历史记忆

        Args:
            symbol: 指定股票代码，如果为None则重置所有
        """
        if symbol:
            self._historical_sentiments.pop(symbol, None)
        else:
            self._historical_sentiments.clear()

        logger.info(f"{self.name} reset memory for {symbol or 'all symbols'}")
