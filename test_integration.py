# -*- coding: utf-8 -*-
"""
测试模块集成

验证现有模块是否可以正常导入和使用
"""

import sys
from pathlib import Path

# 添加 src 路径
project_root = Path(__file__).parent
src_path = project_root / 'src'
sys.path.insert(0, str(src_path))


def test_sentiment_analyzer():
    """测试情感分析器"""
    print("=" * 60)
    print("Test: Sentiment Analyzer")
    print("=" * 60)
    print()

    # 需要作为包导入
    import src.sentiment_analyzer as sa_module

    analyzer = sa_module.SentimentAnalyzer()

    # 测试用例
    test_cases = [
        ("大涨突破新高！", "positive"),
        ("暴跌跌停割肉", "negative"),
        ("今天天气不错", "neutral"),
        ("利好消息，业绩大增，涨停！", "positive"),
        ("利空消息，业绩下滑，跌停", "negative"),
    ]

    print("Test Cases:")
    print(f"{'Title':<30} {'Expected':<10} {'Actual':<10} {'Score'}")
    print("-" * 65)

    all_correct = True
    for title, expected in test_cases:
        score = analyzer.analyze_title(title)
        if score > 0.3:
            actual = "positive"
        elif score < -0.3:
            actual = "negative"
        else:
            actual = "neutral"

        status = "OK" if actual == expected else "FAIL"
        all_correct = all_correct and (actual == expected)

        print(f"{title:<30} {expected:<10} {actual:<10} {score:+.2f} [{status}]")

    print()
    return all_correct


def test_guba_source():
    """测试GubaDataSource"""
    print("=" * 60)
    print("Test: GubaDataSource")
    print("=" * 60)
    print()

    from src.data_sources.guba_source import GubaDataSource
    from datetime import datetime, timedelta

    # 创建数据源
    source = GubaDataSource(
        name="test_guba",
        config={
            'min_post_length': 10,
            'spam_keywords': ['广告', '加群']
        }
    )

    print(f"GubaDataSource created successfully")
    print(f"  Name: {source.name}")
    print(f"  Min post length: {source.min_post_length}")
    print(f"  Spam keywords: {source.spam_keywords}")
    print()

    # 检查数据可用性
    print("Checking data availability...")
    is_available = source.is_available()
    print(f"  Data available: {is_available}")

    if not is_available:
        print("  WARNING: No data file found, please run crawler first")
        return False
    print()

    # 尝试获取数据
    print("Fetching data...")
    try:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=7)

        data = source.fetch_data(
            symbol="000001",
            start_date=start_date,
            end_date=end_date
        )

        print(f"Data fetched successfully")
        print(f"  Post count: {len(data.posts)}")
        print(f"  Avg sentiment: {data.avg_sentiment:.3f}")
        print(f"  Sentiment std: {data.sentiment_std:.3f}")
        print(f"  Urgency score: {data.urgency_score:.3f}")
        print(f"  Total views: {data.total_views}")
        print(f"  Total replies: {data.total_replies}")
        print()

        # 显示话题分布
        if data.topic_distribution:
            print("  Topic distribution:")
            for topic, ratio in list(data.topic_distribution.items())[:5]:
                print(f"    - {topic}: {ratio:.1%}")

        return True

    except FileNotFoundError as e:
        print(f"ERROR: Data file not found: {e}")
        return False
    except Exception as e:
        print(f"ERROR: Failed to fetch data: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_new_architecture():
    """测试新架构模块"""
    print("=" * 60)
    print("Test: New Architecture Modules")
    print("=" * 60)
    print()

    try:
        from src.data_sources.guba_source import GubaDataSource
        from src.agents.retail_agent import RetailAgent
        from src.market.market_environment import MarketEnvironment
        from src.models.enums import AgentType, DecisionType

        print("All modules imported successfully")
        print(f"  GubaDataSource: {GubaDataSource}")
        print(f"  RetailAgent: {RetailAgent}")
        print(f"  MarketEnvironment: {MarketEnvironment}")
        print(f"  AgentType: {AgentType}")
        print(f"  DecisionType: {DecisionType}")
        print()

        return True

    except ImportError as e:
        print(f"ERROR: Failed to import modules: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主函数"""
    print()
    print("=" * 60)
    print("guba-sentiment Integration Test")
    print("=" * 60)
    print()

    results = {}

    # 1. 测试新架构模块
    results['new_arch'] = test_new_architecture()

    # 2. 测试情感分析器
    results['sentiment'] = test_sentiment_analyzer()

    # 3. 测试GubaDataSource
    results['guba_source'] = test_guba_source()

    # 总结
    print()
    print("=" * 60)
    print("Test Summary")
    print("=" * 60)
    for name, passed in results.items():
        status = "PASS" if passed else "FAIL"
        print(f"  {name}: {status}")
    print()

    all_passed = all(results.values())
    if all_passed:
        print("All tests PASSED")
    else:
        print("Some tests FAILED")

    return 0 if all_passed else 1


if __name__ == '__main__':
    sys.exit(main())
