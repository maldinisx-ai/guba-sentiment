"""完整 POC 验证脚本 - 舆情与股价相关性"""

import json
import pandas as pd
import re
from scipy.stats import pearsonr
from datetime import datetime, timedelta
from pathlib import Path
import sys
sys.path.insert(0, 'src')
from stock_data import StockDataFetcher


class SentimentValidator:
    """舆情-股价相关性验证器"""

    def __init__(self):
        # 初始化情绪词典
        self.positive_words = {'涨', '暴涨', '大涨', '突破', '新高', '拉升', '飞涨', '封板', '涨停', '连板', '翻倍', '利好', '大利', '业绩', '增长', '盈利', '净利', '回购', '增持', '买入', '推荐', '强推', '持有', '拿住', '牛', '牛市', '看多', '做多', '上涨', '上升', '反弹', '优质', '龙头', '领涨', '核心', '稀缺', '价值', '低估', '抄底', '加仓', '补仓', '满仓', '重仓'}
        self.negative_words = {'跌', '暴跌', '大跌', '跳水', '崩盘', '闪崩', '破位', '跌破', '新低', '跳水', '阴跌', '跌停', '利空', '大利', '业绩', '下滑', '下降', '亏损', '减持', '卖出', '抛售', '割肉', '止损', '跑路', '出货', '熊', '熊市', '看空', '做空', '下跌', '回调', '垃圾', '烂', '坑', '骗局', '割韭菜', '套人', '陷阱', '雷', '高估', '泡沫', '崩', '完蛋', '凉凉', '被套', '深套', '解套', '割肉'}
        self.positive_pattern = re.compile('|'.join(self.positive_words))
        self.negative_pattern = re.compile('|'.join(self.negative_words))
        # 初始化股价数据获取器
        self.stock_fetcher = StockDataFetcher()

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

    def get_stock_data(self, stock_code: str, start_date: str, end_date: str) -> pd.DataFrame:
        """获取股价数据 - 使用 baostock"""
        # 计算日期范围（最近60天）
        end = datetime.now().strftime('%Y-%m-%d')
        start = (datetime.now() - timedelta(days=60)).strftime('%Y-%m-%d')

        try:
            print(f"[INFO] Fetching stock data from {start} to {end}...")
            # 使用 baostock 获取数据
            stock = self.stock_fetcher.get_stock_hist(
                stock_code=stock_code,
                start_date=start,
                end_date=end
            )

            if stock.empty:
                print(f"[WARNING] No stock data returned for {stock_code}")
                return pd.DataFrame()

            # 只保留需要的列
            stock = stock[['close', 'change_pct']].copy()
            print(f"[OK] Got {len(stock)} days of stock data")
            return stock
        except Exception as e:
            print(f"[ERROR] 获取股价数据失败: {e}")
            import traceback
            traceback.print_exc()
            return pd.DataFrame()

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

    def run_validation(self, json_file: str, stock_code: str = '000001'):
        """运行完整验证"""
        print("="*50)
        print("股票舆情 POC 验证")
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

        # 4. 获取股价并计算相关性
        print("\n[4/4] 获取股价并计算相关性...")

        # 获取情绪数据的日期范围
        min_date = daily['date'].min()
        max_date = daily['date'].max()
        start_date = min_date.strftime('%Y-%m-%d')
        end_date = (max_date + timedelta(days=5)).strftime('%Y-%m-%d')

        print(f"[INFO] Sentiment date range: {start_date} to {end_date}")

        # 获取对应日期范围的股价数据
        stock = self.stock_fetcher.get_stock_hist(
            stock_code=stock_code,
            start_date=start_date,
            end_date=end_date
        )

        if stock.empty:
            print("[WARNING] Cannot get stock data, skipping correlation")
            return

        result = self.calculate_correlation(daily, stock)

        # 输出结果
        print("\n" + "="*50)
        print("验证结果")
        print("="*50)
        print(f"股票代码: {stock_code}")
        print(f"相关系数 (IC): {result['ic']}")
        if 'p_value' in result:
            print(f"P值: {result['p_value']}")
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
    validator = SentimentValidator()

    json_file = 'data/guba_000001_20260318.json'
    stock_code = '000001'

    result = validator.run_validation(json_file, stock_code)

    # 保存结果
    output_file = 'data/validation_result.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"\n结果已保存到: {output_file}")


if __name__ == "__main__":
    main()
