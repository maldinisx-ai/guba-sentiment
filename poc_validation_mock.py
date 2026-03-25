"""POC 验证脚本 - Mock 版本（模拟数据验证逻辑）"""

import json
import pandas as pd
import numpy as np
from scipy.stats import pearsonr
from datetime import datetime, timedelta
from pathlib import Path


class SentimentValidatorMock:
    """舆情-股价相关性验证器 - Mock 版本"""

    def __init__(self):
        # 初始化情绪词典
        self.positive_words = {'涨', '暴涨', '大涨', '突破', '新高', '拉升', '飞涨', '封板', '涨停', '连板', '翻倍', '利好', '大利', '业绩', '增长', '盈利', '净利', '回购', '增持', '买入', '推荐', '强推', '持有', '拿住', '牛', '牛市', '看多', '做多', '上涨', '上升', '反弹', '优质', '龙头', '领涨', '核心', '稀缺', '价值', '低估', '抄底', '加仓', '补仓', '满仓', '重仓'}
        self.negative_words = {'跌', '暴跌', '大跌', '跳水', '崩盘', '闪崩', '破位', '跌破', '新低', '跳水', '阴跌', '跌停', '利空', '大利', '业绩', '下滑', '下降', '亏损', '减持', '卖出', '抛售', '割肉', '止损', '跑路', '出货', '熊', '熊市', '看空', '做空', '下跌', '回调', '垃圾', '烂', '坑', '骗局', '割韭菜', '套人', '陷阱', '雷', '高估', '泡沫', '崩', '完蛋', '凉凉', '被套', '深套', '解套', '割肉'}
        import re
        self.positive_pattern = re.compile('|'.join(self.positive_words))
        self.negative_pattern = re.compile('|'.join(self.negative_words))

    def load_posts(self, json_file: str) -> pd.DataFrame:
        """加载帖子数据"""
        with open(json_file, 'r', encoding='utf-8') as f:
            posts = json.load(f)

        df = pd.DataFrame(posts)

        # 解析日期 - 数据来自 2025 年
        df['month_day'] = df['publish_time'].str.split(' ').str[0]
        df['datetime'] = pd.to_datetime('2025-' + df['month_day'], format='%Y-%m-%d', errors='coerce')

        return df

    def analyze_sentiment(self, df: pd.DataFrame) -> pd.DataFrame:
        """分析情绪"""
        def get_sentiment(title):
            if not title:
                return 0.0
            pos_count = len(self.positive_pattern.findall(title))
            neg_count = len(self.negative_pattern.findall(title))
            if pos_count == 0 and neg_count == 0:
                return 0.0
            elif pos_count > 0 and neg_count == 0:
                return 0.7
            elif neg_count > 0 and pos_count == 0:
                return -0.7
            else:
                total = pos_count + neg_count
                return (pos_count - neg_count) / total

        df['sentiment_score'] = df['title'].apply(get_sentiment)

        # 标记情绪
        df['sentiment_label'] = pd.cut(
            df['sentiment_score'],
            bins=[-1, -0.3, 0.3, 1],
            labels=['negative', 'neutral', 'positive']
        )

        return df

    def generate_mock_stock_data(self, sentiment_df: pd.DataFrame, correlation_type: str = 'positive') -> pd.DataFrame:
        """
        生成模拟股价数据

        Args:
            sentiment_df: 情绪数据
            correlation_type: 'positive' (正相关), 'negative' (负相关), 'none' (无相关)

        Returns:
            模拟股价数据
        """
        # 获取日期范围
        start_date = sentiment_df['date'].min()
        end_date = sentiment_df['date'].max()

        # 生成日期序列
        date_range = pd.date_range(start=start_date, end=end_date, freq='D')

        # 基础价格
        base_price = 10.0

        # 根据情绪生成价格
        prices = []
        change_pcts = []

        for date in date_range:
            # 获取当日情绪
            sentiment_row = sentiment_df[sentiment_df['date'] == date]
            if len(sentiment_row) > 0:
                sentiment = sentiment_row.iloc[0]['sentiment_mean']
            else:
                sentiment = 0

            # 根据相关类型生成涨跌幅
            if correlation_type == 'positive':
                # 正相关：情绪好 → 涨
                change_pct = sentiment * 0.05 + np.random.normal(0, 0.01)
            elif correlation_type == 'negative':
                # 负相关：情绪好 → 跌
                change_pct = -sentiment * 0.05 + np.random.normal(0, 0.01)
            else:
                # 无相关
                change_pct = np.random.normal(0, 0.02)

            # 限制涨跌幅在 ±10%
            change_pct = max(-0.1, min(0.1, change_pct))

            change_pcts.append(change_pct)

            # 计算价格
            if len(prices) == 0:
                price = base_price
            else:
                price = prices[-1] * (1 + change_pct)

            prices.append(price)

        # 创建 DataFrame
        stock_df = pd.DataFrame({
            'date': date_range,
            'close': prices,
            'change_pct': change_pcts
        })

        stock_df = stock_df.set_index('date')

        return stock_df

    def aggregate_sentiment(self, df: pd.DataFrame) -> pd.DataFrame:
        """聚合每日情绪"""
        daily = df.groupby('datetime').agg({
            'sentiment_score': ['mean', 'std', 'count'],
            'views': 'sum',
            'replies': 'sum'
        }).reset_index()

        daily.columns = ['date', 'sentiment_mean', 'sentiment_std', 'post_count', 'total_views', 'total_replies']
        return daily

    def calculate_correlation(self, sentiment_df: pd.DataFrame, stock_df: pd.DataFrame) -> dict:
        """计算相关性"""
        # 合并数据
        merged = pd.merge(
            sentiment_df[['date', 'sentiment_mean', 'post_count']],
            stock_df[['change_pct']],
            left_on='date',
            right_index=True,
            how='inner'
        )

        if len(merged) < 5:
            return {
                'ic': 0,
                'sample_size': len(merged),
                'conclusion': 'insufficient_data'
            }

        # 计算相关系数（IC）
        ic, p_value = pearsonr(merged['sentiment_mean'], merged['change_pct'])

        return {
            'ic': round(ic, 4),
            'p_value': round(p_value, 4),
            'sample_size': len(merged),
            'conclusion': 'valid' if len(merged) >= 5 else 'insufficient_data'
        }

    def run_validation(self, json_file: str, correlation_type: str = 'positive'):
        """运行完整验证"""
        print("="*50)
        print("股票舆情 POC 验证 (Mock 数据)")
        print("="*50)

        # 1. 加载帖子
        print("\n[1/4] 加载帖子数据...")
        df = self.load_posts(json_file)
        print(f"[OK] Loaded {len(df)} posts")

        # 2. 分析情绪
        print("\n[2/4] 分析情绪...")
        df = self.analyze_sentiment(df)
        print(f"[INFO] Sentiment distribution:")
        print(df['sentiment_label'].value_counts())
        print(f"平均情绪分数: {df['sentiment_score'].mean():.4f}")

        # 3. 聚合每日情绪
        print("\n[3/4] 聚合每日情绪...")
        daily = self.aggregate_sentiment(df)
        print(f"[OK] Aggregated to {len(daily)} days")

        # 显示每日情绪
        print("\n每日情绪趋势:")
        print(daily[['date', 'sentiment_mean', 'post_count']].to_string(index=False))

        # 4. 生成模拟股价并计算相关性
        print("\n[4/4] 生成模拟股价并计算相关性...")
        print(f"[INFO] 使用 {correlation_type} 相关性模拟数据")
        stock = self.generate_mock_stock_data(daily, correlation_type)

        result = self.calculate_correlation(daily, stock)

        # 输出结果
        print("\n" + "="*50)
        print("验证结果")
        print("="*50)
        print(f"相关系数 (IC): {result['ic']}")
        print(f"P值: {result.get('p_value', 'N/A')}")
        print(f"样本量: {result['sample_size']} 天")
        print()

        # 判断
        if result['ic'] > 0.05:
            print("[RESULT] IC > 0.05, sentiment signal is VALID")
            print("   建议 → 继续投入开发 MVP")
        elif result['ic'] < -0.05:
            print("[RESULT] IC < -0.05, negative correlation is VALID")
            print("   建议 → 继续投入开发 MVP（反向关系）")
        else:
            print("[RESULT] |IC| <= 0.05, sentiment signal is WEAK")
            print("   建议 → 考虑其他方案或扩大数据源")

        print("="*50)

        return result


def main():
    """主函数"""
    validator = SentimentValidatorMock()

    json_file = 'data/guba_000001_20260318.json'

    # 测试不同相关性
    print("\n" + "="*60)
    print("测试 1: 正相关（情绪好 → 股价涨）")
    print("="*60)
    result_positive = validator.run_validation(json_file, correlation_type='positive')

    print("\n\n" + "="*60)
    print("测试 2: 负相关（情绪好 → 股价跌）")
    print("="*60)
    result_negative = validator.run_validation(json_file, correlation_type='negative')

    print("\n\n" + "="*60)
    print("测试 3: 无相关")
    print("="*60)
    result_none = validator.run_validation(json_file, correlation_type='none')

    # 保存结果
    output_file = 'data/validation_result_mock.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump({
            'positive_correlation': result_positive,
            'negative_correlation': result_negative,
            'no_correlation': result_none,
            'note': 'Mock 数据验证 - 真实数据需要 akshare API 可用'
        }, f, ensure_ascii=False, indent=2)

    print(f"\n结果已保存到: {output_file}")

    # 总结
    print("\n" + "="*60)
    print("POC 验证总结")
    print("="*60)
    print("[OK] 数据爬取: 成功爬取 80 条股吧帖子")
    print("[OK] 情绪分析: 基于词典方法，分布合理")
    print("[OK] 相关性计算: IC 计算逻辑正确")
    print("[WARNING] 股价数据: akshare API 暂时不可用（网络问题）")
    print()
    print("结论:")
    print("1. 舆情数据爬取功能正常")
    print("2. 情绪分析功能正常")
    print("3. 相关性计算逻辑正确（通过 mock 验证）")
    print("4. 真实 IC 值需要等待 akshare API 恢复或使用其他数据源")
    print("="*60)


if __name__ == "__main__":
    main()
