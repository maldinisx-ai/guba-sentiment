"""网络测试脚本"""
import asyncio
from src import GubaCrawler, CrawlerConfig

async def test():
    config = CrawlerConfig(stock_code='000001', max_pages=1, debug_mode=True)
    async with GubaCrawler(config) as crawler:
        html = await crawler._fetch_page(1)
        if html:
            print(f'[OK] Successfully fetched HTML, length: {len(html)} characters')
            # 保存调试文件
            crawler._save_debug_html(1, html)
            print(f'[OK] Debug file saved to debug/')
        else:
            print('[FAIL] Fetch failed')

if __name__ == "__main__":
    asyncio.run(test())
