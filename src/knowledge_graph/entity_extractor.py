"""实体提取器

从文本数据中提取关键实体，用于构建知识图谱。
"""
import re
import logging
from typing import List, Dict, Any, Optional, Set
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

logger = logging.getLogger(__name__)


class EntityType(str, Enum):
    """实体类型"""
    STOCK = "stock"           # 股票
    COMPANY = "company"       # 公司
    PERSON = "person"         # 人物（分析师、高管等）
    SECTOR = "sector"         # 行业
    EVENT = "event"           # 事件
    TOPIC = "topic"           # 话题
    ANALYST = "analyst"       # 分析师
    AGENT = "agent"           # 智能体
    SENTIMENT = "sentiment"   # 情绪


@dataclass
class Entity:
    """实体数据类"""
    id: str                   # 实体唯一ID
    type: EntityType          # 实体类型
    name: str                 # 实体名称
    aliases: List[str] = field(default_factory=list)  # 别名
    attributes: Dict[str, Any] = field(default_factory=dict)  # 属性
    confidence: float = 1.0    # 置信度
    source: str = ""           # 数据来源
    timestamp: datetime = field(default_factory=datetime.now)

    def add_attribute(self, key: str, value: Any) -> None:
        """添加属性"""
        self.attributes[key] = value

    def add_alias(self, alias: str) -> None:
        """添加别名"""
        if alias not in self.aliases:
            self.aliases.append(alias)

    def __hash__(self) -> int:
        return hash(self.id)

    def __eq__(self, other) -> bool:
        if not isinstance(other, Entity):
            return False
        return self.id == other.id


class EntityExtractor:
    """实体提取器

    从文本数据中提取实体，支持：
    - 股票代码提取
    - 公司名称提取
    - 人物姓名提取
    - 行业关键词提取
    - 事件关键词提取
    """

    # 股票代码模式（6位数字）
    STOCK_PATTERN = re.compile(r'\b[0-9]{6}\b')

    # 公司关键词
    COMPANY_KEYWORDS = {
        '公司', '集团', '股份', '有限', '科技', '实业',
        '银行', '证券', '保险', '基金', '投资'
    }

    # 行业关键词
    SECTOR_KEYWORDS = {
        '科技', '金融', '医疗', '医药', '消费', '制造',
        '能源', '材料', '工业', '地产', '通信', '传媒'
    }

    # 事件关键词
    EVENT_KEYWORDS = {
        '财报', '业绩', '重组', '并购', '分红', '配股',
        '涨停', '跌停', '停牌', '复牌', 'IPO', '增发',
        '回购', '增持', '减持', '解禁', '分红'
    }

    # 人物称谓
    PERSON_TITLES = {
        '分析师', '经理', '总监', '董事长', 'CEO',
        '首席', '主管', '负责人'
    }

    def __init__(self, config: Dict[str, Any] = None):
        """初始化实体提取器

        Args:
            config: 配置参数
        """
        self.config = config or {}

        # 自定义词典
        self.stock_names: Dict[str, str] = self.config.get('stock_names', {})
        self.company_names: Set[str] = set(self.config.get('company_names', []))
        self.person_names: Set[str] = set(self.config.get('person_names', []))

        logger.info("EntityExtractor initialized")

    def extract_from_post(self, post: Dict[str, Any]) -> List[Entity]:
        """从帖子中提取实体

        Args:
            post: 帖子数据，包含 title, content 等字段

        Returns:
            提取的实体列表
        """
        entities = []

        title = post.get('title', '')
        content = post.get('content', '')
        full_text = f"{title} {content}"

        # 提取股票代码
        entities.extend(self._extract_stocks(full_text))

        # 提取公司名称
        entities.extend(self._extract_companies(full_text))

        # 提取行业
        entities.extend(self._extract_sectors(full_text))

        # 提取事件
        entities.extend(self._extract_events(full_text))

        # 去重
        unique_entities = self._deduplicate_entities(entities)

        logger.debug(f"Extracted {len(unique_entities)} entities from post")
        return unique_entities

    def extract_from_decision(self, decision: Any) -> List[Entity]:
        """从智能体决策中提取实体

        Args:
            decision: 决策对象

        Returns:
            提取的实体列表
        """
        entities = []

        # 提取智能体实体
        agent_name = getattr(decision, 'agent_name', '')
        if agent_name:
            entity = Entity(
                id=f"agent_{agent_name}",
                type=EntityType.AGENT,
                name=agent_name,
                attributes={
                    'decision_type': str(getattr(decision, 'decision', 'HOLD')),
                    'confidence': float(getattr(decision, 'confidence', 0.0)),
                },
                source="decision"
            )
            entities.append(entity)

        # 提取股票实体
        symbol = getattr(decision, 'symbol', None) or getattr(decision, 'stock_id', None)
        if symbol:
            entity = Entity(
                id=f"stock_{symbol}",
                type=EntityType.STOCK,
                name=symbol,
                source="decision"
            )
            entities.append(entity)

        return entities

    def _extract_stocks(self, text: str) -> List[Entity]:
        """提取股票代码"""
        entities = []
        matches = self.STOCK_PATTERN.findall(text)

        for code in set(matches):  # 去重
            entity = Entity(
                id=f"stock_{code}",
                type=EntityType.STOCK,
                name=code,
                aliases=self._get_stock_aliases(code),
                source="text_extraction"
            )
            entities.append(entity)

        return entities

    def _extract_companies(self, text: str) -> List[Entity]:
        """提取公司名称"""
        entities = []

        # 简单规则：包含公司关键词的短语
        words = text.split()
        for i, word in enumerate(words):
            if any(kw in word for kw in self.COMPANY_KEYWORDS):
                # 提取公司名称（前后2个词）
                start = max(0, i - 2)
                end = min(len(words), i + 3)
                company_name = ' '.join(words[start:end])

                entity = Entity(
                    id=f"company_{hash(company_name)}",
                    type=EntityType.COMPANY,
                    name=company_name,
                    source="text_extraction"
                )
                entities.append(entity)
                break  # 每个文本只提取一个主要公司

        return entities

    def _extract_sectors(self, text: str) -> List[Entity]:
        """提取行业关键词"""
        entities = []

        for sector in self.SECTOR_KEYWORDS:
            if sector in text:
                entity = Entity(
                    id=f"sector_{sector}",
                    type=EntityType.SECTOR,
                    name=sector,
                    source="text_extraction"
                )
                entities.append(entity)

        return entities

    def _extract_events(self, text: str) -> List[Entity]:
        """提取事件关键词"""
        entities = []

        for event in self.EVENT_KEYWORDS:
            if event in text:
                entity = Entity(
                    id=f"event_{event}",
                    type=EntityType.EVENT,
                    name=event,
                    source="text_extraction"
                )
                entities.append(entity)

        return entities

    def _get_stock_aliases(self, code: str) -> List[str]:
        """获取股票别名"""
        aliases = []

        # 从配置中查找股票名称
        if code in self.stock_names:
            aliases.append(self.stock_names[code])

        return aliases

    def _deduplicate_entities(self, entities: List[Entity]) -> List[Entity]:
        """去重实体"""
        seen = set()
        unique = []

        for entity in entities:
            if entity.id not in seen:
                seen.add(entity.id)
                unique.append(entity)

        return unique

    def extract_from_sentiment_data(
        self,
        sentiment_data: Any,
        symbol: str
    ) -> List[Entity]:
        """从情绪数据中提取实体

        Args:
            sentiment_data: 情绪数据对象
            symbol: 股票代码

        Returns:
            提取的实体列表
        """
        entities = []

        # 提取股票实体
        entities.append(Entity(
            id=f"stock_{symbol}",
            type=EntityType.STOCK,
            name=symbol,
            source="sentiment_data"
        ))

        # 提取话题实体
        if hasattr(sentiment_data, 'topic_distribution'):
            for topic in sentiment_data.topic_distribution.keys():
                entity = Entity(
                    id=f"topic_{hash(topic)}",
                    type=EntityType.TOPIC,
                    name=topic,
                    source="sentiment_data"
                )
                entities.append(entity)

        # 提取情绪实体
        if hasattr(sentiment_data, 'avg_sentiment'):
            sentiment_value = sentiment_data.avg_sentiment
            if sentiment_value > 0.3:
                sentiment_label = "positive"
            elif sentiment_value < -0.3:
                sentiment_label = "negative"
            else:
                sentiment_label = "neutral"

            entity = Entity(
                id=f"sentiment_{symbol}_{sentiment_label}",
                type=EntityType.SENTIMENT,
                name=f"{symbol}_{sentiment_label}",
                attributes={
                    'value': sentiment_value,
                    'label': sentiment_label
                },
                source="sentiment_data"
            )
            entities.append(entity)

        return entities
