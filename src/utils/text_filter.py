"""文本处理工具模块 - 去噪和内容质量检测

包含常用的文本处理、去噪、内容质量检测函数
"""
import re
import logging
from typing import Set
from ..constants import (
    MIN_POST_LENGTH,
    EMOJI_THRESHOLD_RATIO,
    MEANINGFUL_CHARS_RATIO,
    MAX_TEXT_TRUNCATE
)

logger = logging.getLogger(__name__)


class TextQualityFilter:
    """文本质量过滤器"""

    def __init__(self, spam_keywords: Set[str] = None):
        """
        初始化过滤器

        Args:
            spam_keywords: 垃圾关键词集合
        """
        self.spam_keywords = spam_keywords or set()
        # 编译正则表达式（避免重复编译）
        self.emoji_pattern = re.compile(
            r'[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF\U0001F680-\U0001F6FF\U0001F1E0-\U0001F1FF]'
        )
        self.url_pattern = re.compile(
            r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        )
        self.short_link_pattern = re.compile(
            r'(t\.cn|bit\.ly|goo\.gl|j\.mp)\S+'
        )
        self.repeat_char_pattern = re.compile(r'(.)\1{5,}')
        self.repeat_phrase_pattern = re.compile(r'(.{2,})\1{3,}')
        self.meaningful_char_pattern = re.compile(r'[\u4e00-\u9fffa-zA-Z0-9]')
        self.chinese_word_pattern = re.compile(r'[\u4e00-\u9fff]{2,4}')

    def is_too_short(self, title: str, content: str = '') -> bool:
        """检查文本是否过短"""
        return len(title) + len(content) < MIN_POST_LENGTH

    def is_empty_title(self, title: str) -> bool:
        """检查标题是否为空"""
        return not title or title.strip() == ''

    def has_excessive_repeats(self, text: str) -> bool:
        """检测过度重复的字符"""
        return bool(
            self.repeat_char_pattern.search(text) or
            self.repeat_phrase_pattern.search(text)
        )

    def has_urls(self, text: str) -> bool:
        """检测是否包含 URL"""
        return bool(
            self.url_pattern.search(text) or
            self.short_link_pattern.search(text)
        )

    def is_garbage(self, text: str) -> bool:
        """检测垃圾内容（纯数字/符号）"""
        if not text:
            return True

        text_stripped = text.strip().replace(' ', '')

        # 纯数字
        if text_stripped.isdigit():
            return True

        # 纯符号（非中文/英文/数字的字符占比过高）
        meaningful_chars = self.meaningful_char_pattern.findall(text_stripped)
        if len(meaningful_chars) < len(text_stripped) * MEANINGFUL_CHARS_RATIO:
            return True

        return False

    def is_low_quality(self, text: str) -> bool:
        """检测低质量内容"""
        if not text:
            return True

        text_stripped = text.strip()

        # 纯表情符号
        emoji_matches = self.emoji_pattern.findall(text_stripped)
        if emoji_matches:
            emoji_count = len(emoji_matches)
            if emoji_count > len(text_stripped) * EMOJI_THRESHOLD_RATIO:
                return True

        # 单字符标题
        if len(text_stripped) < 3:
            return True

        # 无意义重复
        if len(set(text_stripped)) < 3:
            return True

        return False

    def is_spam(self, text: str) -> bool:
        """识别水贴"""
        text_lower = text.lower()

        # 检查配置的垃圾关键词
        if any(keyword in text_lower for keyword in self.spam_keywords):
            return True

        # 扩展的垃圾内容模式
        spam_patterns = [
            r'加群',
            r'QQ群',
            r'微信群',
            r'带你',
            r'指导',
            r'内幕',
            r'消息',
            r'老师',
            r'股神',
            r'必涨',
            r'涨停板',
            r'暴富',
            r'稳赚',
        ]

        for pattern in spam_patterns:
            if re.search(pattern, text):
                return True

        return False

    def is_stock_related(self, text: str) -> bool:
        """检查是否与股票相关"""
        stock_keywords = {
            '股票', '股价', '涨停', '跌停', '大盘', '财报', '业绩',
            '买入', '卖出', '持仓', '割肉', '抄底',
            '板块', '个股', '指数', '成交量', '换手率', '市盈率',
            '市净率', '净资产', '净利润', '营收', '分红', '配股',
            '复牌', '停牌', '上市', 'IPO', '增发', '回购',
            '元', '万', '亿', '点', '涨', '跌', '横盘',
            '建仓', '平仓', '补仓', '减仓', '加仓', '空仓',
            '多', '空', '做多', '做空', '看多', '看空',
            '均线', 'MACD', 'KDJ', 'RSI', '布林', '趋势',
        }
        text_lower = text.lower()
        return any(keyword in text_lower for keyword in stock_keywords)

    def extract_topic(self, title: str, max_topics: int = 5) -> str:
        """提取话题关键词"""
        words = self.chinese_word_pattern.findall(title)

        # 过滤常见停用词
        stopwords = {'的', '了', '是', '在', '有', '和', '与', '对'}
        words = [w for w in words if w not in stopwords and len(w) >= 2]

        return ', '.join(words[:max_topics]) if words else title[:10]


def truncate_text(text: str, max_length: int = MAX_TEXT_TRUNCATE) -> str:
    """截断文本到指定长度"""
    return text[:max_length] if text else ''


def calculate_hash(text: str) -> int:
    """计算文本哈希值（用于去重）"""
    return hash(text.strip())