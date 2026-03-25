"""测试机构投资者智能体"""
import sys
from pathlib import Path

# 添加项目路径
_project_root = Path(__file__).parent
sys.path.insert(0, str(_project_root))

from datetime import datetime, timedelta
from src.agents.institute_agent import InstituteAgent, FinancialMetrics, ValuationResult
from src.models.sentiment import EnrichedSentimentData
from src.models.enums import AgentType
from src.data_sources.base import DataSource


class MockDataSource(DataSource):
    """模拟数据源（用于测试）"""

    def __init__(self):
        super().__init__("mock", {})

    def _validate_config(self):
        pass

    def fetch_data(self, symbol, start_date, end_date):
        return EnrichedSentimentData(
            posts=[],
            avg_sentiment=0.0,
            sentiment_std=0.0,
            topic_distribution={},
            urgency_score=0.0,
            post_count=0,
        )

    def is_available(self):
        return True


def test_institute_agent():
    """测试机构智能体"""
    print("\n" + "="*60)
    print("Testing InstituteAgent")
    print("="*60)

    # 配置
    config = {
        'discount_rate': 0.10,
        'growth_rate': 0.05,
        'buy_threshold': 0.20,
        'sell_threshold': -0.15,
        'holding_period': 90,
    }

    # 创建模拟数据源
    data_source = MockDataSource()

    # 创建智能体
    agent = InstituteAgent(
        name='institute_primary',
        data_source=data_source,
        config=config
    )

    print(f"\nAgent Configuration:")
    print(f"  Name: {agent.name}")
    print(f"  Type: {agent.agent_type}")
    print(f"  Discount Rate: {agent.discount_rate*100}%")
    print(f"  Growth Rate: {agent.growth_rate*100}%")
    print(f"  Buy Threshold: {agent.buy_threshold*100}%")
    print(f"  Sell Threshold: {agent.sell_threshold*100}%")
    print(f"  Holding Period: {agent.holding_period} days")

    # 模拟情绪数据（机构智能体不敏感）
    sentiment_data = EnrichedSentimentData(
        posts=[],
        avg_sentiment=0.0,
        sentiment_std=0.0,
        topic_distribution={},
        urgency_score=0.0,
        post_count=0,
    )

    # 测试用例：不同股价下的决策
    test_cases = [
        (10.0, "当前价格接近内在价值"),
        (8.0,  "价格低估，应买入"),
        (15.0, "价格高估，应卖出"),
    ]

    print("\n" + "-"*60)
    print("Test Cases:")
    print("-"*60)

    now = datetime.now()
    for price, description in test_cases:
        print(f"\nPrice: {price:.2f} - {description}")

        decision = agent.analyze(
            symbol='000001',
            start_date=now - timedelta(days=7),
            end_date=now,
            current_price=price
        )

        print(f"  Decision: {decision.decision.value}")
        print(f"  Confidence: {decision.confidence*100:.1f}%")
        print(f"  Reason: {decision.reason}")

        # 获取估值历史
        history = agent.get_valuation_history('000001')
        if history:
            latest = history[-1]
            print(f"  Intrinsic Value: {latest['intrinsic_value']:.2f}")
            print(f"  Upside: {latest['upside']*100:.1f}%")

    # 测试调仓判断
    print("\n" + "-"*60)
    print("Testing Rebalance Logic:")
    print("-"*60)

    # 持仓 30 天 - 不应调仓
    should_rebalance_30 = agent.should_rebalance('000001', 10.0, 30)
    print(f"  Holding 30 days @ 10.0: Rebalance = {should_rebalance_30}")

    # 持仓 100 天 - 可能调仓
    should_rebalance_100 = agent.should_rebalance('000001', 10.0, 100)
    print(f"  Holding 100 days @ 10.0: Rebalance = {should_rebalance_100}")

    # 持仓 30 天但价格偏离 30%
    should_rebalance_deviate = agent.should_rebalance('000001', 15.0, 30)
    print(f"  Holding 30 days @ 15.0 (30% deviation): Rebalance = {should_rebalance_deviate}")

    print("\n" + "="*60)
    print("All InstituteAgent tests completed!")
    print("="*60 + "\n")


if __name__ == "__main__":
    test_institute_agent()
