"""关系构建器

构建实体之间的关系，用于知识图谱。
"""
import logging
from typing import List, Dict, Any, Optional, Set
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from .entity_extractor import Entity, EntityType

logger = logging.getLogger(__name__)


class RelationshipType(str, Enum):
    """关系类型"""
    # 智能体关系
    INFLUENCES = "influences"         # 影响
    FOLLOWED_BY = "followed_by"       # 被跟随
    SIMILAR_TO = "similar_to"         # 相似

    # 股票关系
    BELONGS_TO = "belongs_to"         # 属于（行业）
    CORRELATED_WITH = "correlated_with" # 相关
    COMPETES_WITH = "competes_with"   # 竞争

    # 人物关系
    WORKS_FOR = "works_for"           # 任职于
    ANALYZES = "analyzes"             # 覆盖
    RECOMMENDS = "recommends"         # 推荐

    # 事件关系
    TRIGGERED_BY = "triggered_by"     # 由...触发
    CAUSED_BY = "caused_by"           # 由...导致

    # 情绪关系
    INDICATES = "indicates"           # 表明
    REFLECTS = "reflects"             # 反映


@dataclass
class Relationship:
    """关系数据类"""
    id: str                   # 关系唯一ID
    source: Entity            # 源实体
    target: Entity            # 目标实体
    type: RelationshipType    # 关系类型
    weight: float = 1.0       # 关系权重
    attributes: Dict[str, Any] = field(default_factory=dict)  # 属性
    timestamp: datetime = field(default_factory=datetime.now)

    def __hash__(self) -> int:
        return hash(self.id)

    def __eq__(self, other) -> bool:
        if not isinstance(other, Relationship):
            return False
        return self.id == other.id

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'source_id': self.source.id,
            'target_id': self.target.id,
            'type': self.type.value,
            'weight': self.weight,
            'attributes': self.attributes,
            'timestamp': self.timestamp.isoformat()
        }


class RelationshipBuilder:
    """关系构建器

    从实体数据和交互数据中构建关系。
    """

    def __init__(self, config: Dict[str, Any] = None):
        """初始化关系构建器

        Args:
            config: 配置参数
        """
        self.config = config or {}
        self._built_relationships: Set[Relationship] = set()

        logger.info("RelationshipBuilder initialized")

    def build_from_posts(
        self,
        posts: List[Dict[str, Any]],
        entities: List[Entity]
    ) -> List[Relationship]:
        """从帖子数据构建关系

        Args:
            posts: 帖子列表
            entities: 实体列表

        Returns:
            关系列表
        """
        relationships = []

        # 按类型分组实体
        entities_by_type = self._group_entities_by_type(entities)

        # 构建股票-行业关系
        relationships.extend(self._build_stock_sector_relations(
            entities_by_type.get(EntityType.STOCK, []),
            entities_by_type.get(EntityType.SECTOR, [])
        ))

        # 构建股票-事件关系
        relationships.extend(self._build_stock_event_relations(
            entities_by_type.get(EntityType.STOCK, []),
            entities_by_type.get(EntityType.EVENT, [])
        ))

        # 构建话题-情绪关系
        relationships.extend(self._build_topic_sentiment_relations(
            entities_by_type.get(EntityType.TOPIC, []),
            entities_by_type.get(EntityType.SENTIMENT, [])
        ))

        # 去重并缓存
        unique_relationships = self._deduplicate_relationships(relationships)
        self._built_relationships.update(unique_relationships)

        logger.debug(f"Built {len(unique_relationships)} relationships from posts")
        return unique_relationships

    def build_from_agents(
        self,
        agent_decisions: List[Any],
        entities: List[Entity]
    ) -> List[Relationship]:
        """从智能体决策构建关系

        Args:
            agent_decisions: 决策列表
            entities: 实体列表

        Returns:
            关系列表
        """
        relationships = []

        # 按类型分组实体
        entities_by_type = self._group_entities_by_type(entities)

        # 构建智能体-股票关系
        relationships.extend(self._build_agent_stock_relations(
            agent_decisions,
            entities_by_type.get(EntityType.AGENT, []),
            entities_by_type.get(EntityType.STOCK, [])
        ))

        # 构建智能体间影响关系
        relationships.extend(self._build_agent_influence_relations(
            entities_by_type.get(EntityType.AGENT, [])
        ))

        # 去重并缓存
        unique_relationships = self._deduplicate_relationships(relationships)
        self._built_relationships.update(unique_relationships)

        logger.debug(f"Built {len(unique_relationships)} relationships from agents")
        return unique_relationships

    def _group_entities_by_type(self, entities: List[Entity]) -> Dict[EntityType, List[Entity]]:
        """按类型分组实体"""
        grouped = {}
        for entity in entities:
            if entity.type not in grouped:
                grouped[entity.type] = []
            grouped[entity.type].append(entity)
        return grouped

    def _build_stock_sector_relations(
        self,
        stocks: List[Entity],
        sectors: List[Entity]
    ) -> List[Relationship]:
        """构建股票-行业关系"""
        relationships = []

        for stock in stocks:
            for sector in sectors:
                # 简化：所有股票都与所有行业建立关系
                # 实际应该根据文本共现来判断
                relationship = Relationship(
                    id=f"{stock.id}_belongs_to_{sector.id}",
                    source=stock,
                    target=sector,
                    type=RelationshipType.BELONGS_TO,
                    weight=0.5
                )
                relationships.append(relationship)

        return relationships

    def _build_stock_event_relations(
        self,
        stocks: List[Entity],
        events: List[Entity]
    ) -> List[Relationship]:
        """构建股票-事件关系"""
        relationships = []

        for stock in stocks:
            for event in events:
                relationship = Relationship(
                    id=f"{stock.id}_triggered_by_{event.id}",
                    source=stock,
                    target=event,
                    type=RelationshipType.TRIGGERED_BY,
                    weight=0.7
                )
                relationships.append(relationship)

        return relationships

    def _build_topic_sentiment_relations(
        self,
        topics: List[Entity],
        sentiments: List[Entity]
    ) -> List[Relationship]:
        """构建话题-情绪关系"""
        relationships = []

        for topic in topics:
            for sentiment in sentiments:
                relationship = Relationship(
                    id=f"{topic.id}_indicates_{sentiment.id}",
                    source=topic,
                    target=sentiment,
                    type=RelationshipType.INDICATES,
                    weight=0.6
                )
                relationships.append(relationship)

        return relationships

    def _build_agent_stock_relations(
        self,
        decisions: List[Any],
        agents: List[Entity],
        stocks: List[Entity]
    ) -> List[Relationship]:
        """构建智能体-股票关系"""
        relationships = []

        # 创建智能体和股票的映射
        agent_map = {agent.name: agent for agent in agents}
        stock_map = {stock.name: stock for stock in stocks}

        for decision in decisions:
            agent_name = getattr(decision, 'agent_name', '')
            symbol = getattr(decision, 'symbol', None) or getattr(decision, 'stock_id', None)

            if agent_name in agent_map and symbol in stock_map:
                agent = agent_map[agent_name]
                stock = stock_map[symbol]

                # 根据决策类型确定关系
                decision_type = str(getattr(decision, 'decision', 'HOLD'))
                if 'BUY' in decision_type.upper():
                    rel_type = RelationshipType.RECOMMENDS
                    weight = 0.8
                elif 'SELL' in decision_type.upper():
                    rel_type = RelationshipType.RECOMMENDS
                    weight = -0.8
                else:
                    rel_type = RelationshipType.ANALYZES
                    weight = 0.5

                relationship = Relationship(
                    id=f"{agent.id}_analyzes_{stock.id}",
                    source=agent,
                    target=stock,
                    type=rel_type,
                    weight=weight
                )
                relationships.append(relationship)

        return relationships

    def _build_agent_influence_relations(
        self,
        agents: List[Entity]
    ) -> List[Relationship]:
        """构建智能体间影响关系"""
        relationships = []

        # 简化：分析师智能体影响其他智能体
        analyst_agents = [a for a in agents if 'analyst' in a.id.lower()]
        other_agents = [a for a in agents if 'analyst' not in a.id.lower()]

        for analyst in analyst_agents:
            for other in other_agents:
                relationship = Relationship(
                    id=f"{analyst.id}_influences_{other.id}",
                    source=analyst,
                    target=other,
                    type=RelationshipType.INFLUENCES,
                    weight=0.7
                )
                relationships.append(relationship)

        return relationships

    def _deduplicate_relationships(self, relationships: List[Relationship]) -> List[Relationship]:
        """去重关系"""
        seen = set()
        unique = []

        for rel in relationships:
            if rel.id not in seen:
                seen.add(rel.id)
                unique.append(rel)

        return unique

    def get_all_relationships(self) -> List[Relationship]:
        """获取所有已构建的关系"""
        return list(self._built_relationships)

    def clear(self) -> None:
        """清空已构建的关系"""
        self._built_relationships.clear()
        logger.debug("Cleared all relationships")
