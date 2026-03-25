"""股吧数据源 - 增强版（情感分析+去噪+结构化）"""

import json
import logging
import numpy as np
from datetime import datetime
from typing import List, Dict, Any
from pathlib import Path
from collections import Counter, defaultdict

from .base import DataSource
from ..models.sentiment import EnrichedSentimentData
from ..models.enums import AgentType
from ..crawler import GubaCrawler, CrawlerConfig
from ..sentiment import create_sentiment_analyzer
from ..utils.text_filter import TextQualityFilter, calculate_hash
from ..constants import DATA_DIR

logger = logging.getLogger(__name__)


class GubaDataSource(DataSource):
    """股吧数据源 - 增强版"""

    def __init__(self, name: str, config: Dict[str, Any]):
        super().__init__(name, config)

        # 初始化情感分析器（支持配置选择类型）
        sentiment_type = config.get('sentiment_analyzer', 'dictionary')
        sentiment_config = config.get('sentiment_config', {})
        self.sentiment_analyzer = create_sentiment_analyzer(
            analyzer_type=sentiment_type,
            config=sentiment_config
        )

        # 初始化文本过滤器
        spam_keywords = set(config.get('spam_keywords', []))
        self.text_filter = TextQualityFilter(spam_keywords=spam_keywords)

        # 去噪参数
        self.min_post_length = config.get('min_post_length', 10)

    def _validate_config(self) -> None:
        """验证配置参数"""
        # 验证 min_post_length
        min_length = self.config.get('min_post_length', 10)
        if not isinstance(min_length, int) or min_length < 0:
            raise ValueError(
                f"min_post_length must be a non-negative integer, got {min_length}"
            )

        # 验证 spam_keywords
        spam_keywords = self.config.get('spam_keywords', [])
        if not isinstance(spam_keywords, list):
            raise ValueError(
                f"spam_keywords must be a list, got {type(spam_keywords).__name__}"
            )

    def fetch_data(self, symbol: str, start_date, end_date) -> EnrichedSentimentData:
        """
        获取并增强情绪数据

        Args:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            EnrichedSentimentData: 增强情绪数据
        """
        try:
            logger.info(f"Fetching Guba data for {symbol} from {start_date} to {end_date}")

            # 1. 使用现有爬虫获取帖子（从 JSON 文件）
            posts = self._load_posts_from_json(symbol)

            # 2. 去噪过滤
            filtered_posts = self._filter_noise(posts)

            # 3. 情感分析和结构化
            enriched_posts = self._enrich_posts(filtered_posts)

            # 4. 聚合统计
            return self._aggregate_data(enriched_posts)

        except Exception as e:
            logger.error(f"Error fetching Guba data: {e}")
            raise

    def is_available(self) -> bool:
        """检查数据源是否可用"""
        return DATA_DIR.exists() and list(DATA_DIR.glob("guba_*.json"))

    def _load_posts_from_json(self, symbol: str) -> List[Dict]:
        """从 JSON 文件加载帖子（使用现有爬虫数据）"""
        json_files = list(DATA_DIR.glob(f"guba_{symbol}_*.json"))

        if not json_files:
            raise FileNotFoundError(f"No data file found for symbol {symbol}")

        # 使用最新的文件
        json_file = max(json_files, key=lambda p: p.stat().st_mtime)
        logger.info(f"Loading data from {json_file}")

        with open(json_file, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _filter_noise(self, posts: List[Dict]) -> List[Dict]:
        """
        去噪：过滤低质量帖子（增强版）
        """
        filtered = []
        seen_titles = set()

        for post in posts:
            title = post.get('title', '')
            content = post.get('content', '')
            full_text = title + content

            # 1. 最小长度检查
            if self.text_filter.is_too_short(title, content):
                continue

            # 2. 空标题检测
            if self.text_filter.is_empty_title(title):
                continue

            # 3. 重复内容检测（标题去重）
            title_hash = calculate_hash(title)
            if title_hash in seen_titles:
                continue
            seen_titles.add(title_hash)

            # 4. 垃圾内容检测
            if self.text_filter.is_garbage(title):
                continue

            # 5. 过度重复字符检测
            if self.text_filter.has_excessive_repeats(title):
                continue

            # 6. URL/链接过滤
            if self.text_filter.has_urls(title):
                continue

            # 7. 低质量内容检测
            if self.text_filter.is_low_quality(title):
                continue

            # 8. 股票相关性检查
            if not self.text_filter.is_stock_related(full_text):
                continue

            # 9. 水贴识别
            if self.text_filter.is_spam(full_text):
                continue

            filtered.append(post)

        logger.info(f"Filtered {len(filtered)}/{len(posts)} posts")
        return filtered

    def _enrich_posts(self, posts: List[Dict]) -> List[Dict[str, Any]]:
        """
        情感分析并结构化

        Returns:
            结构化帖子列表，每个包含：
            - timestamp: datetime
            - sentiment: float (-1 到 +1)
            - topic: str (关键词)
            - urgency: float (0-1)
            - views: int
            - replies: int
        """
        enriched = []

        for post in posts:
            try:
                # 解析时间
                publish_time = post.get('publish_time', '')
                timestamp = self._parse_timestamp(publish_time)

                # 情感分析
                title = post.get('title', '')
                sentiment_score = self.sentiment_analyzer.analyze_title(title)

                # 提取话题关键词
                topic = self._extract_topic(title)

                # 计算紧急程度（基于阅读数和回复数）
                views = post.get('views', 0)
                replies = post.get('replies', 0)
                urgency = self._calc_urgency(views, replies)

                enriched.append({
                    'timestamp': timestamp,
                    'sentiment': sentiment_score,
                    'topic': topic,
                    'urgency': urgency,
                    'views': views,
                    'replies': replies,
                    'title': title,
                    'author': post.get('author', '')
                })

            except Exception as e:
                logger.warning(f"Error enriching post: {e}")
                continue

        return enriched

    def _parse_timestamp(self, publish_time: str) -> datetime:
        """
        解析时间戳

        处理格式: "03-18 10:51"
        年份推断逻辑: 如果月份大于当前月份，说明是去年的数据
        """
        try:
            # 格式: "03-18 10:51"
            date_part, time_part = publish_time.split(' ')
            month, day = map(int, date_part.split('-'))
            hour, minute = map(int, time_part.split(':'))

            # 年份推断
            now = datetime.now()
            year = now.year

            # 如果月份大于当前月份，说明是去年的数据
            if month > now.month:
                year -= 1

            return datetime(year, month, day, hour, minute)
        except Exception as e:
            logger.warning(f"Error parsing timestamp '{publish_time}': {e}")
            return datetime.now()

    def _extract_topic(self, title: str) -> str:
        """提取话题关键词"""
        return self.text_filter.extract_topic(title)

    def _calc_urgency(self, views: int, replies: int) -> float:
        """
        计算紧急程度 (0-1)

        基于：
        - 阅读数：越高越紧急
        - 回复数：越高越紧急
        """
        # 归一化（简单实现）
        urgency = min(0.3, 0.01 * views) + min(0.7, 0.02 * replies)
        return min(urgency, 1.0)

    def _aggregate_data(self, posts: List[Dict]) -> EnrichedSentimentData:
        """聚合数据（增强版）"""
        if not posts:
            return EnrichedSentimentData(
                posts=[],
                avg_sentiment=0.0,
                sentiment_std=0.0,
                topic_distribution={},
                urgency_score=0.0
            )

        # 计算统计数据
        sentiments = [p['sentiment'] for p in posts]
        urgencies = [p['urgency'] for p in posts]
        total_views = sum(p['views'] for p in posts)
        total_replies = sum(p['replies'] for p in posts)

        # 话题分布
        topic_dist = self._calc_topic_distribution(posts)

        # 计算时间范围
        timestamps = [p.get('timestamp') for p in posts if p.get('timestamp')]
        start_date = min(timestamps) if timestamps else None
        end_date = max(timestamps) if timestamps else None

        # 计算每日情绪
        daily_sentiment = self._calc_daily_sentiment(posts)

        # 创建数据对象
        data = EnrichedSentimentData(
            posts=posts,
            avg_sentiment=np.mean(sentiments) if sentiments else 0.0,
            sentiment_std=np.std(sentiments) if len(sentiments) > 1 else 0.0,
            topic_distribution=topic_dist,
            urgency_score=np.mean(urgencies) if urgencies else 0.0,
            total_views=total_views,
            total_replies=total_replies,
            post_count=len(posts),
            start_date=start_date,
            end_date=end_date,
            daily_sentiment=daily_sentiment,
            analyzer_type=self.config.get('sentiment_analyzer', 'dictionary')
        )

        # 计算扩展指标
        data.calculate_extended_metrics()

        # 计算时间序列数据
        data.time_series = self._calc_time_series(posts)

        return data

    def _calc_daily_sentiment(self, posts: List[Dict]) -> Dict[str, float]:
        """计算每日平均情绪"""
        daily_data = defaultdict(list)
        for post in posts:
            timestamp = post.get('timestamp')
            if timestamp:
                date_key = timestamp.strftime('%Y-%m-%d')
                daily_data[date_key].append(post.get('sentiment', 0))

        return {
            date: np.mean(sentiments)
            for date, sentiments in daily_data.items()
        }

    def _calc_time_series(self, posts: List[Dict]) -> List:
        """计算时间序列情绪数据"""
        from ..models.sentiment import TimeSeriesSentiment
        from collections import defaultdict

        # 按日期分组
        daily_data = defaultdict(lambda: {
            'sentiments': [],
            'urgencies': [],
            'timestamps': []
        })

        for post in posts:
            timestamp = post.get('timestamp')
            if timestamp:
                date_key = timestamp.replace(hour=0, minute=0, second=0, microsecond=0)
                daily_data[date_key]['sentiments'].append(post.get('sentiment', 0))
                daily_data[date_key]['urgencies'].append(post.get('urgency', 0))
                daily_data[date_key]['timestamps'].append(timestamp)

        # 构建时间序列
        time_series = []
        for date in sorted(daily_data.keys()):
            data = daily_data[date]
            sentiments = data['sentiments']

            ts = TimeSeriesSentiment(
                timestamp=date,
                avg_sentiment=np.mean(sentiments) if sentiments else 0.0,
                post_count=len(sentiments),
                sentiment_std=np.std(sentiments) if len(sentiments) > 1 else 0.0,
                max_sentiment=max(sentiments) if sentiments else 0.0,
                min_sentiment=min(sentiments) if sentiments else 0.0,
                urgency_avg=np.mean(data['urgencies']) if data['urgencies'] else 0.0
            )
            time_series.append(ts)

        return time_series

    def _calc_topic_distribution(self, posts: List[Dict]) -> Dict[str, float]:
        """计算话题分布"""
        from collections import Counter

        topics = [p['topic'] for p in posts]
        counter = Counter(topics)

        # 返回前 5 个话题
        total = sum(counter.values())
        return {topic: count/total for topic, count in counter.most_common(5)}
