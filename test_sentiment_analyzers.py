"""测试新的情绪分析器模块"""
import sys
from pathlib import Path

# 添加项目路径
_project_root = Path(__file__).parent
sys.path.insert(0, str(_project_root))

from src.sentiment import create_sentiment_analyzer, list_available_analyzers, get_analyzer_info


def test_dictionary_analyzer():
    """测试词典分析器"""
    print("\n" + "="*60)
    print("Testing Dictionary Analyzer")
    print("="*60)

    analyzer = create_sentiment_analyzer('dictionary')

    # 测试用例
    test_cases = [
        ("今日股价大涨，利好消息！", "positive"),
        ("业绩不及预期，股价跌停", "negative"),
        ("维持观望态度", "neutral"),
        ("不涨反跌，太糟糕了", "negative"),  # 否定 + 负面
        ("没有下跌，稳住了", "positive"),    # 否定 + 负面 -> 正面
        ("暴涨！", "positive"),
        ("微跌", "negative"),
    ]

    print("\nTest Cases:")
    print(f"{'Title':<30} {'Expected':<10} {'Actual':<10} {'Score':>10}")
    print("-" * 65)

    for title, expected in test_cases:
        score = analyzer.analyze_title(title)
        if score > 0.3:
            actual = "positive"
        elif score < -0.3:
            actual = "negative"
        else:
            actual = "neutral"

        status = "[OK]" if actual == expected else "[FAIL]"
        print(f"{title[:30]:<30} {expected:<10} {actual:<10} {score:>10.4f} {status}")


def test_finbert_analyzer():
    """测试 FinBERT 分析器"""
    print("\n" + "="*60)
    print("Testing FinBERT Analyzer")
    print("="*60)

    # 检查依赖
    info = get_analyzer_info('finbert')

    if not info.get('available'):
        print(f"\nFinBERT not available: {info.get('error', 'Unknown error')}")
        install_cmd = info.get('install_command', '')
        if install_cmd:
            print(f"Install with: {install_cmd}")
        return

    if not info.get('dependencies_installed'):
        print(f"\nFinBERT dependencies incomplete.")
        install_cmd = info.get('install_command', '')
        print(f"Install with: {install_cmd}")
        return

    # 创建分析器
    try:
        analyzer = create_sentiment_analyzer('finbert', {'device': -1})  # CPU

        # 测试用例
        test_cases = [
            ("The company reported strong earnings.", "positive"),
            ("Stock prices plummeted due to poor guidance.", "negative"),
            ("Market remains stable.", "neutral"),
        ]

        print("\nTest Cases:")
        print(f"{'Title':<50} {'Expected':<10} {'Actual':<10} {'Score':>10}")
        print("-" * 85)

        for title, expected in test_cases:
            score = analyzer.analyze_title(title)
            if score > 0.3:
                actual = "positive"
            elif score < -0.3:
                actual = "negative"
            else:
                actual = "neutral"

            status = "[OK]" if actual == expected else "[FAIL]"
            print(f"{title[:50]:<50} {expected:<10} {actual:<10} {score:>10.4f} {status}")

    except Exception as e:
        print(f"\nError testing FinBERT: {e}")


def test_chinese_finbert():
    """测试 FinBERT 对中文的处理"""
    print("\n" + "="*60)
    print("Testing FinBERT with Chinese Text")
    print("="*60)

    info = get_analyzer_info('finbert')

    if not info.get('available') or not info.get('dependencies_installed'):
        print("\nFinBERT not available or incomplete dependencies")
        return

    try:
        analyzer = create_sentiment_analyzer('finbert')

        # 中文测试用例
        test_cases = [
            "今日股价大涨",
            "业绩不及预期",
            "市场波动较大",
        ]

        print("\nChinese Test Cases (FinBERT may not work well with Chinese):")
        print(f"{'Title':<30} {'Score':>10} {'Label':<10}")
        print("-" * 55)

        for title in test_cases:
            score = analyzer.analyze_title(title)
            if score > 0.3:
                label = "positive"
            elif score < -0.3:
                label = "negative"
            else:
                label = "neutral"
            print(f"{title[:30]:<30} {score:>10.4f} {label:<10}")

    except Exception as e:
        print(f"\nError: {e}")


def main():
    """主函数"""
    print("\n" + "="*60)
    print("Sentiment Analyzer Module Test")
    print("="*60)

    # 列出可用的分析器
    print("\nAvailable analyzers:")
    for analyzer_type in list_available_analyzers():
        info = get_analyzer_info(analyzer_type)
        print(f"  - {analyzer_type}: {info.get('class', 'Unknown')}")

    # 测试词典分析器
    test_dictionary_analyzer()

    # 测试 FinBERT 分析器（如果可用）
    test_finbert_analyzer()

    # 测试 FinBERT 中文支持
    test_chinese_finbert()

    print("\n" + "="*60)
    print("Test Summary")
    print("="*60)
    print("\nRecommendations:")
    print("  1. For Chinese text: Use 'dictionary' analyzer")
    print("  2. For English text: Use 'finbert' analyzer (more accurate)")
    print("  3. To enable FinBERT: pip install -r requirements-finbert.txt")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
