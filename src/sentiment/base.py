"""情绪分析器基类"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any
import pandas as pd


class BaseSentimentAnalyzer(ABC):
    """情绪分析器抽象基类"""

    def __init__(self, config: Dict[str, Any] = None):
        """初始化分析器

        Args:
            config: 配置参数
        """
        self.config = config or {}
        self._initialize()

    @abstractmethod
    def _initialize(self) -> None:
        """初始化分析器资源（子类实现）"""
        pass

    @abstractmethod
    def analyze_title(self, title: str) -> float:
        """分析单个标题的情绪

        Args:
            title: 帖子标题

        Returns:
            情绪分数 (-1 到 +1)
        """
        pass

    def analyze_posts(self, posts: List[Dict]) -> List[Dict]:
        """批量分析帖子情绪

        Args:
            posts: 帖子列表，每个帖子包含 'title' 字段

        Returns:
            添加情绪分数的帖子列表
        """
        results = []

        for post in posts:
            sentiment_score = self.analyze_title(post.get('title', ''))

            # 标记情绪类别
            if sentiment_score > 0.3:
                sentiment_label = 'positive'
            elif sentiment_score < -0.3:
                sentiment_label = 'negative'
            else:
                sentiment_label = 'neutral'

            # 添加情绪信息
            post_with_sentiment = {
                **post,
                'sentiment_score': round(sentiment_score, 4),
                'sentiment_label': sentiment_label
            }

            results.append(post_with_sentiment)

        return results

    def get_analyzer_info(self) -> Dict[str, Any]:
        """获取分析器信息

        Returns:
            分析器元信息
        """
        return {
            'type': self.__class__.__name__,
            'config': self.config
        }
