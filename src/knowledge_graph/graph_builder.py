"""图谱构建器

整合实体提取和关系构建，生成完整的知识图谱。
"""
import logging
from typing import List, Dict, Any, Optional, Set, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict

try:
    import networkx as nx
    NETWORKX_AVAILABLE = True
except ImportError:
    NETWORKX_AVAILABLE = False

from .entity_extractor import EntityExtractor, Entity, EntityType
from .relationship_builder import RelationshipBuilder, Relationship, RelationshipType

logger = logging.getLogger(__name__)


@dataclass
class GraphStats:
    """图谱统计信息"""
    node_count: int = 0
    edge_count: int = 0
    entity_type_counts: Dict[str, int] = field(default_factory=dict)
    relationship_type_counts: Dict[str, int] = field(default_factory=dict)
    avg_degree: float = 0.0
    density: float = 0.0


class KnowledgeGraph:
    """知识图谱

    使用 NetworkX 存储和管理实体及其关系。
    支持图谱查询、分析和可视化。
    """

    def __init__(self, name: str = "knowledge_graph"):
        """初始化知识图谱

        Args:
            name: 图谱名称
        """
        self.name = name

        if not NETWORKX_AVAILABLE:
            raise ImportError(
                "networkx is required for KnowledgeGraph. "
                "Install it with: pip install networkx"
            )

        # 使用 NetworkX DiGraph（有向图）
        self._graph = nx.DiGraph()
        self._entity_index: Dict[str, Entity] = {}
        self._relationship_index: Dict[str, Relationship] = {}

        logger.info(f"KnowledgeGraph '{name}' initialized")

    def add_entity(self, entity: Entity) -> None:
        """添加实体到图谱

        Args:
            entity: 实体对象
        """
        if entity.id in self._entity_index:
            # 实体已存在，更新属性
            existing = self._entity_index[entity.id]
            existing.attributes.update(entity.attributes)
            return

        # 添加到图谱
        self._graph.add_node(
            entity.id,
            entity_type=entity.type.value,
            name=entity.name,
            **entity.attributes
        )

        # 索引实体
        self._entity_index[entity.id] = entity

        logger.debug(f"Added entity: {entity.id} ({entity.type.value})")

    def add_relationship(self, relationship: Relationship) -> None:
        """添加关系到图谱

        Args:
            relationship: 关系对象
        """
        # 确保源实体和目标实体存在
        if relationship.source.id not in self._entity_index:
            self.add_entity(relationship.source)
        if relationship.target.id not in self._entity_index:
            self.add_entity(relationship.target)

        # 添加边
        self._graph.add_edge(
            relationship.source.id,
            relationship.target.id,
            relationship_type=relationship.type.value,
            weight=relationship.weight,
            **relationship.attributes
        )

        # 索引关系
        self._relationship_index[relationship.id] = relationship

        logger.debug(f"Added relationship: {relationship.id}")

    def get_entity(self, entity_id: str) -> Optional[Entity]:
        """获取实体

        Args:
            entity_id: 实体ID

        Returns:
            实体对象，不存在返回 None
        """
        return self._entity_index.get(entity_id)

    def get_relationship(self, relationship_id: str) -> Optional[Relationship]:
        """获取关系

        Args:
            relationship_id: 关系ID

        Returns:
            关系对象，不存在返回 None
        """
        return self._relationship_index.get(relationship_id)

    def get_neighbors(
        self,
        entity_id: str,
        relationship_type: Optional[RelationshipType] = None,
        direction: str = "out"
    ) -> List[Entity]:
        """获取邻居实体

        Args:
            entity_id: 实体ID
            relationship_type: 关系类型过滤
            direction: 方向 ("out" | "in" | "both")

        Returns:
            邻居实体列表
        """
        if entity_id not in self._entity_index:
            return []

        neighbors = []

        if direction in ["out", "both"]:
            # 获取出边
            for _, target_id, edge_data in self._graph.out_edges(entity_id, data=True):
                if relationship_type is None or edge_data.get('relationship_type') == relationship_type.value:
                    neighbor = self._entity_index.get(target_id)
                    if neighbor:
                        neighbors.append(neighbor)

        if direction in ["in", "both"]:
            # 获取入边
            for source_id, _, edge_data in self._graph.in_edges(entity_id, data=True):
                if relationship_type is None or edge_data.get('relationship_type') == relationship_type.value:
                    neighbor = self._entity_index.get(source_id)
                    if neighbor:
                        neighbors.append(neighbor)

        return neighbors

    def find_shortest_path(
        self,
        source_id: str,
        target_id: str
    ) -> Optional[List[Entity]]:
        """查找最短路径

        Args:
            source_id: 源实体ID
            target_id: 目标实体ID

        Returns:
            路径上的实体列表，不存在路径返回 None
        """
        try:
            path_ids = nx.shortest_path(self._graph, source_id, target_id)
            return [self._entity_index[eid] for eid in path_ids]
        except nx.NetworkXNoPath:
            return None

    def find_entities_by_type(self, entity_type: EntityType) -> List[Entity]:
        """按类型查找实体

        Args:
            entity_type: 实体类型

        Returns:
            实体列表
        """
        return [
            entity for entity in self._entity_index.values()
            if entity.type == entity_type
        ]

    def find_connected_components(self) -> List[List[Entity]]:
        """查找连通分量

        Returns:
            连通分量列表，每个分量是一个实体列表
        """
        components = []
        for component_ids in nx.weakly_connected_components(self._graph):
            component = [
                self._entity_index[eid]
                for eid in component_ids
                if eid in self._entity_index
            ]
            if component:
                components.append(component)
        return components

    def calculate_centrality(
        self,
        centrality_type: str = "degree"
    ) -> Dict[str, float]:
        """计算中心性指标

        Args:
            centrality_type: 中心性类型 ("degree" | "betweenness" | "closeness" | "pagerank")

        Returns:
            实体ID到中心性值的映射
        """
        if centrality_type == "degree":
            centrality = nx.degree_centrality(self._graph)
        elif centrality_type == "betweenness":
            centrality = nx.betweenness_centrality(self._graph)
        elif centrality_type == "closeness":
            centrality = nx.closeness_centrality(self._graph)
        elif centrality_type == "pagerank":
            centrality = nx.pagerank(self._graph)
        else:
            raise ValueError(f"Unknown centrality type: {centrality_type}")

        return centrality

    def get_stats(self) -> GraphStats:
        """获取图谱统计信息

        Returns:
            图谱统计对象
        """
        stats = GraphStats()

        stats.node_count = self._graph.number_of_nodes()
        stats.edge_count = self._graph.number_of_edges()

        # 实体类型统计
        for entity in self._entity_index.values():
            type_name = entity.type.value
            stats.entity_type_counts[type_name] = stats.entity_type_counts.get(type_name, 0) + 1

        # 关系类型统计
        for rel in self._relationship_index.values():
            type_name = rel.type.value
            stats.relationship_type_counts[type_name] = stats.relationship_type_counts.get(type_name, 0) + 1

        # 平均度数
        if stats.node_count > 0:
            degrees = [self._graph.degree(n) for n in self._graph.nodes()]
            stats.avg_degree = sum(degrees) / stats.node_count

        # 密度
        stats.density = nx.density(self._graph)

        return stats

    def export_to_dict(self) -> Dict[str, Any]:
        """导出为字典格式

        Returns:
            包含节点和边的字典
        """
        return {
            "name": self.name,
            "nodes": [
                {
                    "id": entity.id,
                    "type": entity.type.value,
                    "name": entity.name,
                    "attributes": entity.attributes
                }
                for entity in self._entity_index.values()
            ],
            "edges": [
                rel.to_dict()
                for rel in self._relationship_index.values()
            ],
            "stats": self.get_stats().__dict__
        }

    def visualize(self, output_path: Optional[str] = None) -> None:
        """可视化图谱

        Args:
            output_path: 输出文件路径（可选）
        """
        try:
            import matplotlib.pyplot as plt
            import matplotlib
            matplotlib.use('Agg')  # 非交互式后端
        except ImportError:
            logger.error("matplotlib is required for visualization")
            return

        # 创建图形
        plt.figure(figsize=(12, 8))

        # 使用 spring 布局
        pos = nx.spring_layout(self._graph)

        # 按类型着色
        color_map = {
            EntityType.STOCK: '#FF6B6B',
            EntityType.COMPANY: '#4ECDC4',
            EntityType.PERSON: '#45B7D1',
            EntityType.SECTOR: '#FFA07A',
            EntityType.EVENT: '#98D8C8',
            EntityType.TOPIC: '#F7DC6F',
            EntityType.ANALYST: '#BB8FCE',
            EntityType.AGENT: '#85C1E2',
            EntityType.SENTIMENT: '#F8B739',
        }

        colors = []
        for node in self._graph.nodes():
            entity = self._entity_index.get(node)
            if entity:
                colors.append(color_map.get(entity.type, '#CCCCCC'))
            else:
                colors.append('#CCCCCC')

        # 绘制节点
        nx.draw_networkx_nodes(
            self._graph, pos,
            node_color=colors,
            node_size=500,
            alpha=0.8
        )

        # 绘制边
        nx.draw_networkx_edges(
            self._graph, pos,
            edge_color='#999999',
            width=1,
            alpha=0.5,
            arrows=True,
            arrowsize=20
        )

        # 绘制标签
        labels = {node: self._entity_index.get(node, node).name for node in self._graph.nodes()}
        nx.draw_networkx_labels(self._graph, pos, labels, font_size=8)

        plt.title(f"Knowledge Graph: {self.name}")
        plt.axis('off')

        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            logger.info(f"Graph visualization saved to {output_path}")
        else:
            plt.show()

        plt.close()


class GraphBuilder:
    """图谱构建器

    整合实体提取和关系构建，生成完整的知识图谱。
    """

    def __init__(self, config: Dict[str, Any] = None):
        """初始化图谱构建器

        Args:
            config: 配置参数
        """
        self.config = config or {}

        # 初始化组件
        self.entity_extractor = EntityExtractor(
            self.config.get('entity_extractor', {})
        )
        self.relationship_builder = RelationshipBuilder(
            self.config.get('relationship_builder', {})
        )

        logger.info("GraphBuilder initialized")

    def build_from_posts(
        self,
        posts: List[Dict[str, Any]],
        symbol: str
    ) -> KnowledgeGraph:
        """从帖子数据构建知识图谱

        Args:
            posts: 帖子列表
            symbol: 股票代码

        Returns:
            知识图谱对象
        """
        graph = KnowledgeGraph(name=f"graph_{symbol}")

        # 1. 提取实体
        all_entities = []
        for post in posts:
            entities = self.entity_extractor.extract_from_post(post)
            all_entities.extend(entities)

        # 2. 构建关系
        relationships = self.relationship_builder.build_from_posts(
            posts, all_entities
        )

        # 3. 添加到图谱
        for entity in all_entities:
            graph.add_entity(entity)

        for relationship in relationships:
            graph.add_relationship(relationship)

        # 4. 输出统计
        stats = graph.get_stats()
        logger.info(
            f"Built graph '{graph.name}': "
            f"{stats.node_count} nodes, {stats.edge_count} edges"
        )

        return graph

    def build_from_agents(
        self,
        decisions: List[Any],
        sentiment_data: Any = None,
        symbol: str = None
    ) -> KnowledgeGraph:
        """从智能体决策构建知识图谱

        Args:
            decisions: 决策列表
            sentiment_data: 情绪数据
            symbol: 股票代码

        Returns:
            知识图谱对象
        """
        graph = KnowledgeGraph(name=f"agent_graph_{symbol or 'multi'}")

        # 1. 提取实体
        all_entities = []

        # 从决策中提取
        for decision in decisions:
            entities = self.entity_extractor.extract_from_decision(decision)
            all_entities.extend(entities)

        # 从情绪数据中提取
        if sentiment_data and symbol:
            entities = self.entity_extractor.extract_from_sentiment_data(
                sentiment_data, symbol
            )
            all_entities.extend(entities)

        # 2. 构建关系
        relationships = self.relationship_builder.build_from_agents(
            decisions, all_entities
        )

        # 3. 添加到图谱
        for entity in all_entities:
            graph.add_entity(entity)

        for relationship in relationships:
            graph.add_relationship(relationship)

        # 4. 输出统计
        stats = graph.get_stats()
        logger.info(
            f"Built agent graph '{graph.name}': "
            f"{stats.node_count} nodes, {stats.edge_count} edges"
        )

        return graph

    def update_graph(
        self,
        graph: KnowledgeGraph,
        new_posts: List[Dict[str, Any]] = None,
        new_decisions: List[Any] = None
    ) -> None:
        """更新现有图谱

        Args:
            graph: 现有图谱
            new_posts: 新帖子数据
            new_decisions: 新决策数据
        """
        if new_posts:
            # 提取新实体
            for post in new_posts:
                entities = self.entity_extractor.extract_from_post(post)
                for entity in entities:
                    graph.add_entity(entity)

        if new_decisions:
            # 提取新实体和关系
            entities = []
            for decision in new_decisions:
                entities.extend(self.entity_extractor.extract_from_decision(decision))

            relationships = self.relationship_builder.build_from_agents(
                new_decisions, entities
            )

            for entity in entities:
                graph.add_entity(entity)

            for relationship in relationships:
                graph.add_relationship(relationship)

        logger.info(f"Updated graph '{graph.name}'")
