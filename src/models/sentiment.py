"""情感数据模型

增强版情绪数据结构，支持：
- 时间序列分析
- 情绪趋势追踪
- 智能体决策支持
"""
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from datetime import datetime
import numpy as np


@dataclass
class SentimentData:
    """基础情感数据"""
    sentiment_score: float  # -1.0 到 1.0
    post_count: int
    total_views: int
    total_replies: int
    avg_engagement: float


@dataclass
class PostInfo:
    """单条帖子信息（增强版）"""
    timestamp: datetime  # 发布时间
    sentiment: float  # -1 到 +1
    topic: str  # 话题关键词
    urgency: float  # 紧急程度 0-1
    views: int
    replies: int
    title: str  # 帖子标题
    author: str  # 作者
    sentiment_label: str = ""  # positive | negative | neutral
    confidence: float = 1.0  # 情绪置信度


@dataclass
class TimeSeriesSentiment:
    """时间序列情绪数据"""
    timestamp: datetime
    avg_sentiment: float
    post_count: int
    sentiment_std: float
    max_sentiment: float
    min_sentiment: float
    urgency_avg: float


@dataclass
class SentimentTrend:
    """情绪趋势指标"""
    direction: str  # 'up', 'down', 'stable'
    momentum: float  # 趋势强度 -1 到 1
    volatility: float  # 波动率
    change_rate: float  # 变化率


@dataclass
class EnrichedSentimentData:
    """增强版情感数据（完整版）

    用于智能体决策的完整情绪数据结构
    """
    # 基础数据
    posts: List[Dict[str, Any]]
    avg_sentiment: float
    sentiment_std: float
    topic_distribution: Dict[str, float]
    urgency_score: float
    total_views: int = 0
    total_replies: int = 0

    # 扩展字段（新增）
    post_count: int = field(default=0)
    min_sentiment: float = field(default=0.0)
    max_sentiment: float = field(default=0.0)
    sentiment_range: float = field(default=0.0)

    # 时间序列数据
    time_series: List[TimeSeriesSentiment] = field(default_factory=list)
    daily_sentiment: Dict[str, float] = field(default_factory=dict)  # 日期 -> 平均情绪

    # 趋势指标
    trend: Optional[SentimentTrend] = None

    # 质量指标
    data_quality_score: float = field(default=1.0)  # 数据质量分数 0-1
    confidence_score: float = field(default=1.0)  # 整体置信度 0-1

    # 情绪分布
    positive_ratio: float = field(default=0.0)  # 正面情绪比例
    negative_ratio: float = field(default=0.0)  # 负面情绪比例
    neutral_ratio: float = field(default=0.0)  # 中性情绪比例

    # 元数据
    symbol: str = ""
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    analyzer_type: str = "dictionary"  # 使用的分析器类型

    def calculate_extended_metrics(self) -> None:
        """计算扩展指标"""
        if not self.posts:
            return

        # 计算情绪范围
        sentiments = [p.get('sentiment', 0) for p in self.posts]
        self.min_sentiment = min(sentiments) if sentiments else 0.0
        self.max_sentiment = max(sentiments) if sentiments else 0.0
        self.sentiment_range = self.max_sentiment - self.min_sentiment

        # 计算情绪分布
        positive = sum(1 for s in sentiments if s > 0.3)
        negative = sum(1 for s in sentiments if s < -0.3)
        neutral = len(sentiments) - positive - negative

        total = len(sentiments)
        if total > 0:
            self.positive_ratio = positive / total
            self.negative_ratio = negative / total
            self.neutral_ratio = neutral / total

        # 计算数据质量分数
        self.data_quality_score = self._calculate_quality_score()

        # 计算置信度
        self.confidence_score = self._calculate_confidence()

    def _calculate_quality_score(self) -> float:
        """计算数据质量分数

        考虑因素：
        - 帖子数量（越多越好）
        - 情绪标准差（适中为好）
        - 时间跨度
        """
        if not self.posts:
            return 0.0

        score = 0.0

        # 帖子数量得分（目标：50+）
        post_score = min(1.0, len(self.posts) / 50.0)
        score += post_score * 0.4

        # 情绪标准差得分（0.2-0.5 为理想范围）
        std = self.sentiment_std
        if 0.2 <= std <= 0.5:
            std_score = 1.0
        elif std < 0.2:
            std_score = std / 0.2
        else:
            std_score = max(0, 1.0 - (std - 0.5) / 0.3)
        score += std_score * 0.3

        # 时间跨度得分
        if self.start_date and self.end_date:
            days = (self.end_date - self.start_date).days
            time_score = min(1.0, days / 7.0)  # 目标：7+ 天
            score += time_score * 0.3

        return score

    def _calculate_confidence(self) -> float:
        """计算整体置信度

        考虑因素：
        - 数据质量
        - 情绪一致性
        - 样本量
        """
        if not self.posts:
            return 0.0

        # 基础置信度 = 数据质量分数
        confidence = self.data_quality_score

        # 样本量调整
        sample_size = len(self.posts)
        if sample_size < 10:
            confidence *= 0.5
        elif sample_size < 30:
            confidence *= 0.8

        return confidence

    def get_latest_sentiment(self, n: int = 5) -> float:
        """获取最近 N 条帖子的平均情绪"""
        if not self.posts:
            return 0.0

        # 按时间排序
        sorted_posts = sorted(
            self.posts,
            key=lambda p: p.get('timestamp', datetime.min),
            reverse=True
        )

        latest = sorted_posts[:n]
        if not latest:
            return 0.0

        sentiments = [p.get('sentiment', 0) for p in latest]
        return np.mean(sentiments) if sentiments else 0.0

    def get_sentiment_at_date(self, date: datetime) -> Optional[float]:
        """获取指定日期的情绪分数"""
        date_str = date.strftime('%Y-%m-%d')
        return self.daily_sentiment.get(date_str)

    def is_bullish(self) -> bool:
        """判断是否看涨（正面）"""
        return self.avg_sentiment > 0.2 and self.positive_ratio > 0.4

    def is_bearish(self) -> bool:
        """判断是否看跌（负面）"""
        return self.avg_sentiment < -0.2 and self.negative_ratio > 0.4

    def is_neutral(self) -> bool:
        """判断是否中性"""
        return not self.is_bullish() and not self.is_bearish()
