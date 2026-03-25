"""股价数据获取模块 - 使用 baostock"""

import baostock as bs
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional


class StockDataFetcher:
    """股价数据获取器 - 使用 baostock (免费、稳定)"""

    def __init__(self):
        self.logged_in = False

    def _ensure_login(self):
        """确保已登录"""
        if not self.logged_in:
            lg = bs.login()
            if lg.error_code != '0':
                raise RuntimeError(f'baostock 登录失败: {lg.error_msg}')
            self.logged_in = True

    def _convert_code(self, stock_code: str) -> str:
        """
        转换股票代码为 baostock 格式

        Args:
            stock_code: 如 '000001'

        Returns:
            如 'sz.000001' 或 'sh.600000'
        """
        # 沪市：6开头
        # 深市：0/3开头
        if stock_code.startswith('6'):
            return f'sh.{stock_code}'
        else:
            return f'sz.{stock_code}'

    def get_stock_hist(
        self,
        stock_code: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        period: str = 'daily'
    ) -> pd.DataFrame:
        """
        获取股票历史数据

        Args:
            stock_code: 股票代码，如 '000001'
            start_date: 开始日期，格式 '2025-03-01'
            end_date: 结束日期，格式 '2025-03-18'
            period: 周期，默认 'daily'

        Returns:
            DataFrame with columns: date, open, high, low, close, volume, amount, change_pct
        """
        self._ensure_login()

        # 默认日期范围：最近60天
        if end_date is None:
            end_date = datetime.now().strftime('%Y-%m-%d')
        if start_date is None:
            start = datetime.now() - timedelta(days=60)
            start_date = start.strftime('%Y-%m-%d')

        # 转换代码格式
        bs_code = self._convert_code(stock_code)

        # 查询参数
        fields = 'date,code,open,high,low,close,volume,amount,pctChg'

        try:
            # 获取数据
            rs = bs.query_history_k_data_plus(
                bs_code,
                fields,
                start_date=start_date,
                end_date=end_date,
                frequency='d',  # 日K
                adjustflag='2'  # 不复权
            )

            if rs.error_code != '0':
                print(f'[WARNING] 查询失败: {rs.error_msg}')
                return pd.DataFrame()

            # 解析数据
            data_list = []
            while (rs.error_code == '0') & rs.next():
                data_list.append(rs.get_row_data())

            if not data_list:
                print(f'[WARNING] No data returned for {stock_code}')
                return pd.DataFrame()

            # 创建 DataFrame
            df = pd.DataFrame(data_list, columns=rs.fields)

            # 转换数据类型
            df['date'] = pd.to_datetime(df['date'])
            for col in ['open', 'high', 'low', 'close', 'volume', 'amount', 'pctChg']:
                df[col] = pd.to_numeric(df[col], errors='coerce')

            # 重命名列以保持兼容性
            df = df.rename(columns={'pctChg': 'change_pct'})
            df = df.set_index('date')

            return df[['open', 'high', 'low', 'close', 'volume', 'amount', 'change_pct']]

        except Exception as e:
            print(f'[ERROR] 获取数据失败: {e}')
            import traceback
            traceback.print_exc()
            return pd.DataFrame()

    def logout(self):
        """登出"""
        if self.logged_in:
            bs.logout()
            self.logged_in = False

    def __del__(self):
        """析构时自动登出"""
        self.logout()


# 测试代码
if __name__ == '__main__':
    fetcher = StockDataFetcher()

    # 测试获取平安银行数据
    print('测试获取平安银行(000001)股价数据...')
    df = fetcher.get_stock_hist('000001', start_date='2025-03-01', end_date='2025-03-18')

    if not df.empty:
        print(f'\n成功获取 {len(df)} 条数据')
        print('\n完整数据:')
        print(df[['close', 'change_pct']])
    else:
        print('获取数据失败')

    fetcher.logout()
