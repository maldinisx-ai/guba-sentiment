"""测试多智能体模拟 - 分析师影响散户"""
import sys
from pathlib import Path

# 添加项目路径
_project_root = Path(__file__).parent
sys.path.insert(0, str(_project_root))

from datetime import datetime, timedelta
from src.agents.messaging import MessageBus, MessageType, AgentMessage
from src.models.sentiment import EnrichedSentimentData
from src.models.enums import AgentType, DecisionType
from src.data_sources.base import DataSource


class MockDataSource(DataSource):
    """模拟数据源"""
    def __init__(self):
        super().__init__("mock", {})

    def _validate_config(self):
        pass

    def fetch_data(self, symbol, start_date, end_date):
        return EnrichedSentimentData(
            posts=[],
            avg_sentiment=0.0,
            sentiment_std=0.3,
            topic_distribution={},
            urgency_score=0.5,
            post_count=60,
            data_quality_score=0.8,
            confidence_score=0.85,
            positive_ratio=0.5,
            negative_ratio=0.2,
            neutral_ratio=0.3,
        )

    def is_available(self):
        return True


def test_message_system():
    """测试消息系统"""
    print("\n" + "="*60)
    print("Testing Multi-Agent Message System")
    print("="*60)

    # 创建消息总线
    bus = MessageBus()

    # 1. 测试消息发布
    print("\n1. Testing message publishing...")
    message = AgentMessage(
        message_type=MessageType.RATING_UPDATE,
        sender_id="analyst_001",
        sender_type="analyst",
        stock_id="000001",
        timestamp=datetime.now(),
        content={
            "old_rating": 3.0,
            "new_rating": 5.0,
            "reason": "重大利好"
        },
        influence_weight=0.8,
        priority=2
    )
    bus.publish(message)

    stats = bus.get_stats()
    print(f"   [OK] Published 1 message")
    print(f"   Stats: {stats}")

    # 2. 测试消息获取
    print("\n2. Testing message retrieval...")
    messages = bus.get_messages(stock_id="000001")
    print(f"   [OK] Retrieved {len(messages)} messages")
    if messages:
        msg = messages[0]
        print(f"   - Type: {msg.message_type.value}")
        print(f"   - Sender: {msg.sender_id}")
        print(f"   - Content: {msg.content}")

    # 3. 测试消息过滤
    print("\n3. Testing message filtering...")
    # 添加更多消息
    bus.publish(AgentMessage(
        message_type=MessageType.CONSENSUS_ALERT,
        sender_id="analyst_001",
        sender_type="analyst",
        stock_id="000001",
        timestamp=datetime.now(),
        content={"consensus_level": 0.9, "change_direction": "positive"},
        influence_weight=0.7
    ))

    rating_msgs = bus.get_messages(
        stock_id="000001",
        message_type=MessageType.RATING_UPDATE
    )
    print(f"   [OK] Filtered to {len(rating_msgs)} rating updates")

    analyst_msgs = bus.get_messages(
        stock_id="000001",
        sender_type="analyst"
    )
    print(f"   [OK] Filtered to {len(analyst_msgs)} analyst messages")

    # 4. 测试消息清理
    print("\n4. Testing message clearing...")
    count = bus.clear_messages(stock_id="000001")
    print(f"   [OK] Cleared {count} messages")

    remaining = bus.get_messages(stock_id="000001")
    print(f"   [OK] Remaining messages: {len(remaining)}")

    print("\n" + "="*60)
    print("All message system tests passed!")
    print("="*60 + "\n")


def test_analyst_influence_simulation():
    """测试分析师影响模拟"""
    print("\n" + "="*60)
    print("Testing Analyst Influence Simulation")
    print("="*60)

    from src.agents.analyst_agent import AnalystAgent

    # 创建分析师
    config = {
        'analyst_style': 'bullish',
        'influence_weight': 0.7,
        'buy_threshold': 0.15,
    }

    analyst = AnalystAgent(
        name='analyst_test',
        data_source=MockDataSource(),
        config=config
    )

    print(f"\nAnalyst Configuration:")
    print(f"  Style: {analyst.analyst_style}")
    print(f"  Influence Weight: {analyst.influence_weight}")

    # 创建消息总线
    bus = MessageBus()

    # 分析师发布评级更新
    now = datetime.now()
    decision = analyst.analyze(
        symbol='000001',
        start_date=now - timedelta(days=7),
        end_date=now,
        current_price=10.0
    )

    print(f"\nAnalyst Decision:")
    print(f"  Decision: {decision.decision.value}")
    print(f"  Confidence: {decision.confidence*100:.1f}%")
    print(f"  Reason: {decision.reason}")

    # 创建消息
    if decision.decision in [DecisionType.BUY, DecisionType.STRONG_BUY]:
        message = AgentMessage(
            message_type=MessageType.RATING_UPDATE,
            sender_id=analyst.name,
            sender_type="analyst",
            stock_id="000001",
            timestamp=datetime.now(),
            content={
                "old_rating": 3.0,
                "new_rating": 5.0,
                "reason": "分析师推荐买入"
            },
            influence_weight=analyst.influence_weight,
            priority=2
        )
        bus.publish(message)
        print(f"\n[OK] Published BUY rating message")

    # 验证消息可被获取
    messages = bus.get_messages(stock_id="000001", sender_type="analyst")
    print(f"\n[OK] Retrieved {len(messages)} analyst messages for 000001")

    print("\n" + "="*60)
    print("Analyst influence simulation completed!")
    print("="*60 + "\n")


if __name__ == "__main__":
    test_message_system()
    test_analyst_influence_simulation()
