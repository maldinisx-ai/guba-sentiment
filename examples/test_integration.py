"""
测试模块集成

验证现有模块（crawler, sentiment_analyzer, stock_data）是否可以正常导入和使用
"""

import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / 'src'))


def test_imports():
    """测试模块导入"""
    print("=" * 60)
    print("测试模块导入")
    print("=" * 60)
    print()

    # 1. 测试 crawler 导入
    print("1. 测试 crawler 模块...")
    try:
        from crawler import GubaCrawler, CrawlerConfig
        print("   ✓ crawler 模块导入成功")
        print(f"   - GubaCrawler: {GubaCrawler}")
        print(f"   - CrawlerConfig: {CrawlerConfig}")
    except ImportError as e:
        print(f"   ✗ crawler 模块导入失败: {e}")
        return False
    print()

    # 2. 测试 sentiment_analyzer 导入
    print("2. 测试 sentiment_analyzer 模块...")
    try:
        from sentiment_analyzer import SentimentAnalyzer
        print("   ✓ sentiment_analyzer 模块导入成功")
        print(f"   - SentimentAnalyzer: {SentimentAnalyzer}")
    except ImportError as e:
        print(f"   ✗ sentiment_analyzer 模块导入失败: {e}")
        return False
    print()

    # 3. 测试 stock_data 导入
    print("3. 测试 stock_data 模块...")
    try:
        from stock_data import StockDataFetcher
        print("   ✓ stock_data 模块导入成功")
        print(f"   - StockDataFetcher: {StockDataFetcher}")
    except ImportError as e:
        print(f"   ✗ stock_data 模块导入失败: {e}")
        return False
    print()

    # 4. 测试新架构模块导入
    print("4. 测试新架构模块...")
    try:
        from src.data_sources.guba_source import GubaDataSource
        from src.agents.retail_agent import RetailAgent
        from src.market.market_environment import MarketEnvironment
        print("   ✓ 新架构模块导入成功")
        print(f"   - GubaDataSource: {GubaDataSource}")
        print(f"   - RetailAgent: {RetailAgent}")
        print(f"   - MarketEnvironment: {MarketEnvironment}")
    except ImportError as e:
        print(f"   ✗ 新架构模块导入失败: {e}")
        return False
    print()

    return True


def test_sentiment_analyzer():
    """测试情感分析器"""
    print("=" * 60)
    print("测试情感分析器")
    print("=" * 60)
    print()

    from sentiment_analyzer import SentimentAnalyzer

    analyzer = SentimentAnalyzer()

    # 测试用例
    test_cases = [
        ("大涨突破新高！", "positive"),
        ("暴跌跌停割肉", "negative"),
        ("今天天气不错", "neutral"),
        ("利好消息，业绩大增，涨停！", "positive"),
        ("利空消息，业绩下滑，跌停", "negative"),
    ]

    print("测试用例:")
    print(f"{'标题':<30} {'预期':<10} {'实际':<10} {'分数'}")
    print("-" * 60)

    all_correct = True
    for title, expected in test_cases:
        score = analyzer.analyze_title(title)
        if score > 0.3:
            actual = "positive"
        elif score < -0.3:
            actual = "negative"
        else:
            actual = "neutral"

        status = "✓" if actual == expected else "✗"
        all_correct = all_correct and (actual == expected)

        print(f"{title:<30} {expected:<10} {actual:<10} {score:+.2f} {status}")

    print()
    return all_correct


def test_guba_source():
    """测试GubaDataSource"""
    print("=" * 60)
    print("测试 GubaDataSource")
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

    print(f"✓ GubaDataSource 创建成功")
    print(f"  - Name: {source.name}")
    print(f"  - Min post length: {source.min_post_length}")
    print(f"  - Spam keywords: {source.spam_keywords}")
    print()

    # 检查数据可用性
    print("检查数据可用性...")
    is_available = source.is_available()
    print(f"  数据可用: {is_available}")

    if not is_available:
        print("  ⚠ 未找到数据文件，请先运行爬虫")
        return False
    print()

    # 尝试获取数据
    print("尝试获取数据...")
    try:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=7)

        data = source.fetch_data(
            symbol="000001",
            start_date=start_date,
            end_date=end_date
        )

        print(f"✓ 数据获取成功")
        print(f"  - 帖子数量: {len(data.posts)}")
        print(f"  - 平均情感: {data.avg_sentiment:.3f}")
        print(f"  - 情感标准差: {data.sentiment_std:.3f}")
        print(f"  - 紧急度分数: {data.urgency_score:.3f}")
        print(f"  - 总阅读数: {data.total_views}")
        print(f"  - 总回复数: {data.total_replies}")
        print()

        # 显示话题分布
        if data.topic_distribution:
            print("  话题分布:")
            for topic, ratio in list(data.topic_distribution.items())[:5]:
                print(f"    - {topic}: {ratio:.1%}")

        return True

    except FileNotFoundError as e:
        print(f"✗ 数据文件未找到: {e}")
        return False
    except Exception as e:
        print(f"✗ 获取数据失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主函数"""
    print()
    print("=" * 60)
    print("guba-sentiment 集成测试")
    print("=" * 60)
    print()

    # 1. 测试导入
    if not test_imports():
        print("\n❌ 模块导入测试失败")
        return

    print("✓ 所有模块导入测试通过")
    print()

    # 2. 测试情感分析器
    if not test_sentiment_analyzer():
        print("\n⚠ 情感分析器测试有部分失败")
    else:
        print("✓ 情感分析器测试通过")
    print()

    # 3. 测试GubaDataSource
    if not test_guba_source():
        print("\n⚠ GubaDataSource 测试未完全通过（可能需要先运行爬虫）")
    else:
        print("✓ GubaDataSource 测试通过")
    print()

    print("=" * 60)
    print("测试完成")
    print("=" * 60)


if __name__ == '__main__':
    main()
