"""完整爬虫测试"""
import asyncio
import json
from src import GubaCrawler, CrawlerConfig

async def test():
    config = CrawlerConfig(stock_code='000001', max_pages=1, debug_mode=True)

    async with GubaCrawler(config) as crawler:
        print('[INFO] Starting crawl...')
        posts = await crawler.fetch_posts()

        print(f'[INFO] Total posts fetched: {len(posts)}')

        # 显示前3条
        for i, post in enumerate(posts[:3], 1):
            print(f'\n[Post {i}]')
            print(f'  Title: {post.title[:50]}...' if len(post.title) > 50 else f'  Title: {post.title}')
            print(f'  Author: {post.author}')
            print(f'  Views: {post.views}, Replies: {post.replies}')
            print(f'  URL: {post.url}')

        # 保存到JSON
        filename = crawler.save_to_json()
        print(f'\n[INFO] Saved to: {filename}')

if __name__ == "__main__":
    asyncio.run(test())
