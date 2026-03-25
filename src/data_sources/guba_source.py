"""股吧数据源 - 增强版（情感分析+去噪+结构化）"""

import re
import logging
import numpy as np
from datetime import datetime
from typing import List, Dict, Any
from pathlib import Path

from .base import DataSource
from ..models.sentiment import EnrichedSentimentData, PostInfo
from ..models.enums import AgentType

# 集成现有模块
# 注意：这是临时的导入方式。建议将项目作为可安装包（使用 pip install -e .）
# TODO: 移除 sys.path 操作，使用相对导入或项目安装
import sys
_project_root = str(Path(__file__).parent.parent.parent)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)
    logger.warning(
        "Using sys.path manipulation for imports. "
        "Consider installing the project as a package (pip install -e .)"
    )
from src.crawler import GubaCrawler, CrawlerConfig
from src.sentiment import create_sentiment_analyzer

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

        # 去噪参数
        self.min_post_length = config.get('min_post_length', 10)
        self.spam_keywords = set(config.get('spam_keywords', []))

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
        # 检查是否有数据文件
        data_dir = Path("data")
        return data_dir.exists() and list(data_dir.glob("guba_*.json"))

    def _load_posts_from_json(self, symbol: str) -> List[Dict]:
        """从 JSON 文件加载帖子（使用现有爬虫数据）"""
        # 查找数据文件
        data_dir = Path("data")
        json_files = list(data_dir.glob(f"guba_{symbol}_*.json"))

        if not json_files:
            raise FileNotFoundError(f"No data file found for symbol {symbol}")

        # 使用最新的文件
        json_file = max(json_files, key=lambda p: p.stat().st_mtime)
        logger.info(f"Loading data from {json_file}")

        import json
        with open(json_file, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _filter_noise(self, posts: List[Dict]) -> List[Dict]:
        """
        去噪：过滤低质量帖子（增强版）

        过滤规则：
        1. 最小长度检查
        2. 股票相关性检查
        3. 水贴识别
        4. 重复内容检测
        5. 纯数字/符号检测
        6. 过度重复字符检测
        7. URL/链接过滤
        8. 低质量内容检测
        """
        filtered = []
        seen_titles = set()  # 用于去重

        for post in posts:
            title = post.get('title', '')
            content = post.get('content', '')
            full_text = title + content

            # 1. 最小长度
            if len(title) + len(content) < self.min_post_length:
                continue

            # 2. 空标题检测
            if not title or title.strip() == '':
                continue

            # 3. 重复内容检测（标题去重）
            title_hash = hash(title.strip())
            if title_hash in seen_titles:
                continue
            seen_titles.add(title_hash)

            # 4. 纯数字/符号检测
            if self._is_garbage(title):
                continue

            # 5. 过度重复字符检测
            if self._has_excessive_repeats(title):
                continue

            # 6. URL/链接过滤
            if self._has_urls(title):
                continue

            # 7. 低质量内容检测
            if self._is_low_quality(title):
                continue

            # 8. 股票相关性检查（简单关键词检查）
            if not self._is_stock_related(full_text):
                continue

            # 9. 水贴识别
            if self._is_spam(full_text):
                continue

            filtered.append(post)

        logger.info(f"Filtered {len(filtered)}/{len(posts)} posts")
        return filtered

    def _is_stock_related(self, text: str) -> bool:
        """检查是否与股票相关"""
        # 扩展的股票相关关键词
        stock_keywords = {
            # 基础词汇
            '股票', '股价', '涨停', '跌停', '大盘', '财报', '业绩',
            '买入', '卖出', '持仓', '割肉', '抄底',
            # 扩展词汇
            '板块', '个股', '指数', '成交量', '换手率', '市盈率',
            '市净率', '净资产', '净利润', '营收', '分红', '配股',
            '复牌', '停牌', '上市', 'IPO', '增发', '回购',
            # 价格相关
            '元', '万', '亿', '点', '涨', '跌', '横盘',
            # 操作相关
            '建仓', '平仓', '补仓', '减仓', '加仓', '空仓',
            '多', '空', '做多', '做空', '看多', '看空',
            # 技术分析
            '均线', 'MACD', 'KDJ', 'RSI', '布林', '趋势',
        }
        text_lower = text.lower()
        return any(keyword in text_lower for keyword in stock_keywords)

    def _is_spam(self, text: str) -> bool:
        """识别水贴"""
        text_lower = text.lower()

        # 检查配置的垃圾关键词
        if any(keyword in text_lower for keyword in self.spam_keywords):
            return True

        # 扩展的垃圾内容模式
        spam_patterns = [
            # 广告类
            r'加群',
            r'QQ群',
            r'微信群',
            r'带你',
            r'指导',
            r'内幕',
            r'消息',
            # 诈骗类
            r'老师',
            r'股神',
            r'必涨',
            r'涨停板',
            r'暴富',
            r'稳赚',
        ]

        import re
        for pattern in spam_patterns:
            if re.search(pattern, text):
                return True

        return False

    def _is_garbage(self, text: str) -> bool:
        """检测垃圾内容（纯数字/符号）"""
        if not text:
            return True

        # 移除空格后检查
        text_stripped = text.strip().replace(' ', '')

        # 纯数字
        if text_stripped.isdigit():
            return True

        # 纯符号（非中文/英文/数字的字符占比过高）
        import re
        meaningful_chars = re.findall(r'[\u4e00-\u9fffa-zA-Z0-9]', text_stripped)
        if len(meaningful_chars) < len(text_stripped) * 0.3:
            return True

        return False

    def _has_excessive_repeats(self, text: str) -> bool:
        """检测过度重复的字符"""
        import re

        # 检测连续重复字符（如 "啊啊啊啊啊"、"！！！！！！"）
        if re.search(r'(.)\1{5,}', text):
            return True

        # 检测重复的短语（如 "涨涨涨涨涨"）
        if re.search(r'(.{2,})\1{3,}', text):
            return True

        return False

    def _has_urls(self, text: str) -> bool:
        """检测是否包含 URL"""
        import re

        # URL 模式
        url_pattern = re.compile(
            r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        )

        # 短链接模式
        short_link_pattern = re.compile(
            r'(t\.cn|bit\.ly|goo\.gl|j\.mp)\S+'
        )

        return bool(url_pattern.search(text) or short_link_pattern.search(text))

    def _is_low_quality(self, text: str) -> bool:
        """检测低质量内容"""
        if not text:
            return True

        text_stripped = text.strip()

        # 纯表情符号
        import re
        emoji_pattern = re.compile(
            r'[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF\U0001F680-\U0001F6FF\U0001F1E0-\U0001F1FF]'
        )
        if emoji_pattern.findall(text_stripped):
            emoji_count = len(emoji_pattern.findall(text_stripped))
            # 如果表情符号占比超过 50%
            if emoji_count > len(text_stripped) * 0.5:
                return True

        # 单字符标题
        if len(text_stripped) < 3:
            return True

        # 无意义重复（如 "..."、"。。。"）
        if len(set(text_stripped)) < 3:
            return True

        return False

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
        """提取话题关键词（简单实现）"""
        # 提取中文词汇作为话题
        chinese_pattern = re.compile(r'[\u4e00-\u9fff]{2,4}')
        words = chinese_pattern.findall(title)

        # 过滤常见停用词
        stopwords = {'的', '了', '是', '在', '有', '和', '与', '对'}
        words = [w for w in words if w not in stopwords and len(w) >= 2]

        return ', '.join(words[:5]) if words else title[:10]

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
        import numpy as np
        from datetime import datetime
        from collections import defaultdict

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
        from collections import defaultdict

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
