"""测试分析师智能体"""
import sys
from pathlib import Path

# 添加项目路径
_project_root = Path(__file__).parent
sys.path.insert(0, str(_project_root))

from datetime import datetime, timedelta
from src.agents.analyst_agent import AnalystAgent, Rating, ResearchReport, MarketConsensus
from src.models.sentiment import EnrichedSentimentData
from src.models.enums import AgentType
from src.data_sources.base import DataSource


class MockDataSource(DataSource):
    """模拟数据源（用于测试）"""

    def __init__(self, sentiment_value=0.0):
        super().__init__("mock", {})
        self.sentiment_value = sentiment_value

    def _validate_config(self):
        pass

    def fetch_data(self, symbol, start_date, end_date):
        return EnrichedSentimentData(
            posts=[],
            avg_sentiment=self.sentiment_value,
            sentiment_std=0.3,
            topic_distribution={'利好消息': 0.3, '业绩增长': 0.2},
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


def test_analyst_agent():
    """测试分析师智能体"""
    print("\n" + "="*60)
    print("Testing AnalystAgent")
    print("="*60)

    # 测试不同风格的分析师
    test_cases = [
        ('balanced', 0.0, "平衡风格，中性情绪"),
        ('bullish', 0.5, "看涨风格，积极情绪"),
        ('bearish', -0.3, "看跌风格，消极情绪"),
    ]

    for style, sentiment, description in test_cases:
        print(f"\n{'='*60}")
        print(f"Test: {description}")
        print(f"{'='*60}")

        # 配置
        config = {
            'analyst_style': style,
            'influence_weight': 0.3,
            'strong_buy_threshold': 0.30,
            'buy_threshold': 0.15,
            'sell_threshold': -0.10,
            'strong_sell_threshold': -0.25,
            'report_frequency': 7,
        }

        # 创建模拟数据源
        data_source = MockDataSource(sentiment_value=sentiment)

        # 创建智能体
        agent = AnalystAgent(
            name=f'analyst_{style}',
            data_source=data_source,
            config=config
        )

        print(f"\nAgent Configuration:")
        print(f"  Name: {agent.name}")
        print(f"  Type: {agent.agent_type}")
        print(f"  Style: {agent.analyst_style}")
        print(f"  Influence Weight: {agent.influence_weight}")

        # 运行分析
        now = datetime.now()
        decision = agent.analyze(
            symbol='000001',
            start_date=now - timedelta(days=7),
            end_date=now,
            current_price=10.0
        )

        print(f"\nDecision Result:")
        print(f"  Decision: {decision.decision.value}")
        print(f"  Confidence: {decision.confidence*100:.1f}%")
        print(f"  Reason: {decision.reason}")

        # 获取报告历史
        history = agent.get_report_history('000001')
        if history:
            latest = history[-1]
            print(f"\nLatest Report:")
            print(f"  Rating: {latest.rating.value}")
            print(f"  Target Price: {latest.target_price:.2f}")
            print(f"  Upside: {latest.upside*100:.1f}%")
            print(f"  Key Points: {', '.join(latest.key_points[:2])}")
            print(f"  Risk Factors: {', '.join(latest.risk_factors) if latest.risk_factors else 'None'}")

        # 获取市场共识
        consensus = agent.get_consensus('000001')
        if consensus:
            print(f"\nMarket Consensus:")
            print(f"  Avg Rating: {consensus.avg_rating:.2f}/5")
            print(f"  Buy/Hold/Sell: {consensus.buy_count}/{consensus.hold_count}/{consensus.sell_count}")
            print(f"  Consensus Strength: {consensus.consensus_strength*100:.1f}%")

    # 测试发布频率逻辑
    print(f"\n{'='*60}")
    print("Testing Report Frequency Logic")
    print(f"{'='*60}")

    config = {
        'analyst_style': 'balanced',
        'influence_weight': 0.3,
        'report_frequency': 7,
    }

    agent = AnalystAgent(
        name='analyst_test',
        data_source=MockDataSource(),
        config=config
    )

    # 首次发布
    should_publish = agent.should_publish_report('000002')
    print(f"  First report needed: {should_publish}")

    # 模拟发布报告
    agent.analyze('000002', now - timedelta(days=8), now, 10.0)

    # 刚发布后，不需要立即发布
    should_publish = agent.should_publish_report('000002')
    print(f"  Just published, should wait: {not should_publish}")

    print("\n" + "="*60)
    print("All AnalystAgent tests completed!")
    print("="*60 + "\n")


if __name__ == "__main__":
    test_analyst_agent()
