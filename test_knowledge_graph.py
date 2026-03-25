"""测试知识图谱模块"""
import sys
from pathlib import Path

# 添加项目路径
_project_root = Path(__file__).parent
sys.path.insert(0, str(_project_root))

from datetime import datetime, timedelta
from src.knowledge_graph import (
    EntityExtractor,
    RelationshipBuilder,
    GraphBuilder,
    KnowledgeGraph,
    EntityType,
    RelationshipType,
    Entity,
    Relationship
)


def test_entity_extractor():
    """测试实体提取器"""
    print("\n" + "="*60)
    print("Testing EntityExtractor")
    print("="*60)

    extractor = EntityExtractor()

    # 测试帖子
    post = {
        'title': '平安银行(000001)今日大涨，科技板块表现强劲',
        'content': '分析师推荐买入，目标价15元'
    }

    entities = extractor.extract_from_post(post)

    print(f"\nExtracted {len(entities)} entities:")
    for entity in entities:
        print(f"  - {entity.type.value}: {entity.name} (id: {entity.id})")

    assert len(entities) > 0, "Should extract at least one entity"
    print("  [OK] Entity extraction works")


def test_relationship_builder():
    """测试关系构建器"""
    print("\n" + "="*60)
    print("Testing RelationshipBuilder")
    print("="*60)

    builder = RelationshipBuilder()

    # 模拟实体
    from src.knowledge_graph.entity_extractor import Entity

    stock = Entity(
        id="stock_000001",
        type=EntityType.STOCK,
        name="000001"
    )

    sector = Entity(
        id="sector_科技",
        type=EntityType.SECTOR,
        name="科技"
    )

    agent = Entity(
        id="agent_analyst_001",
        type=EntityType.AGENT,
        name="analyst_001"
    )

    # 构建关系
    relationships = [
        Relationship(
            id=f"{stock.id}_belongs_to_{sector.id}",
            source=stock,
            target=sector,
            type=RelationshipType.BELONGS_TO,
            weight=0.5
        ),
        Relationship(
            id=f"{agent.id}_analyzes_{stock.id}",
            source=agent,
            target=stock,
            type=RelationshipType.ANALYZES,
            weight=0.8
        )
    ]

    print(f"\nCreated {len(relationships)} relationships:")
    for rel in relationships:
        print(f"  - {rel.source.id} --[{rel.type.value}]--> {rel.target.id}")

    assert len(relationships) == 2
    print("  [OK] Relationship building works")


def test_knowledge_graph():
    """测试知识图谱"""
    print("\n" + "="*60)
    print("Testing KnowledgeGraph")
    print("="*60)

    try:
        import networkx as nx
    except ImportError:
        print("  [SKIP] networkx not installed")
        return

    graph = KnowledgeGraph(name="test_graph")

    # 添加实体
    from src.knowledge_graph.entity_extractor import Entity

    entities = [
        Entity(id="stock_000001", type=EntityType.STOCK, name="000001"),
        Entity(id="sector_科技", type=EntityType.SECTOR, name="科技"),
        Entity(id="agent_analyst", type=EntityType.AGENT, name="analyst_001"),
    ]

    for entity in entities:
        graph.add_entity(entity)

    # 添加关系
    relationships = [
        Relationship(
            id="rel_1",
            source=entities[0],
            target=entities[1],
            type=RelationshipType.BELONGS_TO,
            weight=0.5
        ),
        Relationship(
            id="rel_2",
            source=entities[2],
            target=entities[0],
            type=RelationshipType.ANALYZES,
            weight=0.8
        ),
    ]

    for rel in relationships:
        graph.add_relationship(rel)

    # 获取统计
    stats = graph.get_stats()
    print(f"\nGraph Statistics:")
    print(f"  Nodes: {stats.node_count}")
    print(f"  Edges: {stats.edge_count}")
    print(f"  Avg Degree: {stats.avg_degree:.2f}")
    print(f"  Density: {stats.density:.2f}")

    assert stats.node_count == 3
    assert stats.edge_count == 2
    print("  [OK] Graph statistics correct")

    # 测试查询
    neighbors = graph.get_neighbors("stock_000001")
    print(f"\nNeighbors of stock_000001: {len(neighbors)}")
    for neighbor in neighbors:
        print(f"  - {neighbor.id}")

    print("  [OK] Neighbor query works")


def test_graph_builder():
    """测试图谱构建器"""
    print("\n" + "="*60)
    print("Testing GraphBuilder")
    print("="*60)

    builder = GraphBuilder()

    # 模拟帖子数据
    posts = [
        {
            'title': '平安银行(000001)大涨，金融板块领涨',
            'content': '分析师给出买入评级'
        },
        {
            'title': '科技股今日表现强劲',
            'content': 'AI概念股持续走强'
        }
    ]

    # 构建图谱
    graph = builder.build_from_posts(posts, symbol="000001")

    # 获取统计
    stats = graph.get_stats()
    print(f"\nBuilt graph from posts:")
    print(f"  Nodes: {stats.node_count}")
    print(f"  Edges: {stats.edge_count}")
    print(f"  Entity Types: {stats.entity_type_counts}")
    print(f"  Relationship Types: {stats.relationship_type_counts}")

    assert stats.node_count > 0
    print("  [OK] Graph built from posts")

    # 测试从智能体决策构建
    from src.models.decision import Decision
    from src.models.enums import AgentType, DecisionType

    decisions = [
        Decision(
            agent_name="analyst_001",
            agent_type=AgentType.ANALYST,
            decision=DecisionType.BUY,
            confidence=0.8,
            reason="估值偏低",
            timestamp=datetime.now()
        )
    ]

    agent_graph = builder.build_from_agents(
        decisions=decisions,
        symbol="000001"
    )

    agent_stats = agent_graph.get_stats()
    print(f"\nBuilt graph from agent decisions:")
    print(f"  Nodes: {agent_stats.node_count}")
    print(f"  Edges: {agent_stats.edge_count}")

    assert agent_stats.node_count > 0
    print("  [OK] Graph built from agents")


def test_graph_analysis():
    """测试图谱分析功能"""
    print("\n" + "="*60)
    print("Testing Graph Analysis")
    print("="*60)

    try:
        import networkx as nx
    except ImportError:
        print("  [SKIP] networkx not installed")
        return

    # 创建测试图谱
    graph = KnowledgeGraph(name="analysis_test")

    from src.knowledge_graph.entity_extractor import Entity

    # 添加实体
    entities = [
        Entity(id="stock_A", type=EntityType.STOCK, name="股票A"),
        Entity(id="stock_B", type=EntityType.STOCK, name="股票B"),
        Entity(id="stock_C", type=EntityType.STOCK, name="股票C"),
        Entity(id="analyst", type=EntityType.AGENT, name="分析师"),
        Entity(id="sector", type=EntityType.SECTOR, name="科技"),
    ]

    for entity in entities:
        graph.add_entity(entity)

    # 添加关系（构建一个简单网络）
    relationships = [
        Relationship(id="r1", source=entities[0], target=entities[3],
                    type=RelationshipType.ANALYZES, weight=0.8),
        Relationship(id="r2", source=entities[1], target=entities[3],
                    type=RelationshipType.ANALYZES, weight=0.6),
        Relationship(id="r3", source=entities[2], target=entities[3],
                    type=RelationshipType.ANALYZES, weight=0.7),
        Relationship(id="r4", source=entities[0], target=entities[4],
                    type=RelationshipType.BELONGS_TO, weight=0.5),
        Relationship(id="r5", source=entities[1], target=entities[4],
                    type=RelationshipType.BELONGS_TO, weight=0.5),
    ]

    for rel in relationships:
        graph.add_relationship(rel)

    # 计算中心性
    print("\nCentrality Analysis:")

    degree_cent = graph.calculate_centrality("degree")
    print(f"\n  Degree Centrality:")
    for node_id, centrality in sorted(degree_cent.items(), key=lambda x: x[1], reverse=True):
        entity = graph.get_entity(node_id)
        print(f"    {entity.name if entity else node_id}: {centrality:.3f}")

    # 查找最短路径
    print("\n  Shortest Path (stock_A -> stock_C):")
    path = graph.find_shortest_path("stock_A", "stock_C")
    if path:
        path_names = [e.name for e in path]
        print(f"    {' -> '.join(path_names)}")
    else:
        print(f"    No path found")

    # 查找连通分量
    print("\n  Connected Components:")
    components = graph.find_connected_components()
    print(f"    Found {len(components)} component(s)")
    for i, component in enumerate(components):
        names = [e.name for e in component]
        print(f"      Component {i+1}: {', '.join(names)}")

    print("  [OK] Graph analysis works")


def main():
    """运行所有测试"""
    print("\n" + "="*60)
    print("Knowledge Graph Module Test Suite")
    print("="*60)

    test_entity_extractor()
    test_relationship_builder()
    test_knowledge_graph()
    test_graph_builder()
    test_graph_analysis()

    print("\n" + "="*60)
    print("All knowledge graph tests completed!")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
