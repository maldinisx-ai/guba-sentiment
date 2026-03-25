"""东方财富股吧爬虫"""

import asyncio
import aiohttp
import random
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Optional
from bs4 import BeautifulSoup

from .models.crawler import GubaPost, CrawlerConfig
from .anti_detection import get_stealth_headers
from .constants import GUBA_BASE_URL, DEBUG_DIR, DATA_DIR


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class GubaCrawler:
    """东方财富股吧爬虫类"""

    def __init__(self, config: Optional[CrawlerConfig] = None):
        """
        初始化爬虫

        Args:
            config: 爬虫配置，默认使用CrawlerConfig()
        """
        self.config = config or CrawlerConfig()
        self.session: Optional[aiohttp.ClientSession] = None
        self.posts: List[GubaPost] = []

        # 创建必要的目录
        DATA_DIR.mkdir(exist_ok=True)
        DEBUG_DIR.mkdir(exist_ok=True)

    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器退出"""
        await self.close()

    async def start(self):
        """启动爬虫，创建会话"""
        if self.session is None:
            # 验证超时配置
            timeout_value = self.config.timeout
            if timeout_value <= 0:
                raise ValueError(f"timeout must be positive, got {timeout_value}")
            timeout = aiohttp.ClientTimeout(total=timeout_value)
            self.session = aiohttp.ClientSession(timeout=timeout)
            logger.info("爬虫会话已创建")

    async def close(self):
        """关闭爬虫，清理资源"""
        if self.session and not self.session.closed:
            await self.session.close()
            logger.info("爬虫会话已关闭")

    async def _random_delay(self):
        """随机延迟，避免被封"""
        delay = random.uniform(*self.config.delay_range)
        logger.debug(f"延迟 {delay:.2f} 秒")
        await asyncio.sleep(delay)

    async def _fetch_page(self, page: int) -> Optional[str]:
        """
        获取指定页的HTML内容

        Args:
            page: 页码

        Returns:
            HTML文本，失败返回None
        """
        url = f"{GUBA_BASE_URL},{self.config.stock_code}_{page}.html"

        for attempt in range(self.config.max_retries):
            try:
                headers = get_stealth_headers()

                async with self.session.get(url, headers=headers) as response:
                    if response.status == 200:
                        html = await response.text()
                        logger.info(f"成功获取第 {page} 页 (尝试 {attempt + 1})")

                        # 调试模式下保存HTML
                        if self.config.debug_mode:
                            self._save_debug_html(page, html)

                        return html
                    else:
                        logger.warning(f"HTTP {response.status} - 第 {page} 页")

            except asyncio.TimeoutError:
                logger.error(f"请求超时 - 第 {page} 页 (尝试 {attempt + 1})")
            except aiohttp.ClientError as e:
                logger.error(f"请求错误 - 第 {page} 页: {e}")
            except Exception as e:
                logger.error(f"未知错误 - 第 {page} 页: {e}")

            if attempt < self.config.max_retries - 1:
                await asyncio.sleep(2 ** attempt)  # 指数退避

        logger.error(f"获取第 {page} 页失败，已达最大重试次数")
        return None

    def _save_debug_html(self, page: int, html: str):
        """保存调试HTML文件"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = DEBUG_DIR / f"{self.config.stock_code}_page{page}_{timestamp}.html"
        filename.write_text(html, encoding='utf-8')
        logger.debug(f"调试HTML已保存: {filename}")

    def _parse_post_list(self, html: str) -> List[GubaPost]:
        """
        解析帖子列表HTML

        Args:
            html: HTML文本

        Returns:
            帖子列表
        """
        soup = BeautifulSoup(html, 'lxml')
        posts = []

        # 股吧帖子列表的实际CSS选择器（基于实际页面结构）
        # 优先级：列表视图 > 表格视图
        post_items = (soup.select('div.listitem') or
                     soup.select('div.articleh') or
                     soup.select('tbody tr'))

        for item in post_items:
            try:
                # 提取帖子ID和链接
                link_tag = item.select_one('a[href*=","]')
                if not link_tag:
                    link_tag = item.select_one('a')

                if not link_tag:
                    continue

                post_url = link_tag.get('href', '')
                # 从URL提取帖子ID: /news,000001,123456.html
                if ',' in post_url:
                    post_id = post_url.split(',')[-1].split('.')[0]
                else:
                    post_id = post_url.split('/')[-1].split('.')[0] if post_url else ''

                # 提取标题
                title_tag = item.select_one('.title') or item.select_one('span[class*="title"]')
                title = title_tag.get_text(strip=True) if title_tag else '无标题'
                if not title or title == '无标题':
                    title = link_tag.get_text(strip=True)

                # 提取作者
                author_tag = item.select_one('.author') or item.select_one('span[class*="author"]')
                author = author_tag.get_text(strip=True) if author_tag else '匿名'

                # 提取发布时间
                time_tag = item.select_one('.update') or item.select_one('span[class*="time"]')
                publish_time = time_tag.get_text(strip=True) if time_tag else ''

                # 提取阅读数和回复数
                read_tag = item.select_one('.read') or item.select_one('span[class*="read"]')
                reply_tag = item.select_one('.reply') or item.select_one('span[class*="reply"]')

                views = self._parse_number(read_tag.get_text(strip=True) if read_tag else '0')
                replies = self._parse_number(reply_tag.get_text(strip=True) if reply_tag else '0')

                # 提取内容摘要
                content_tag = item.select_one('.content') or item.select_one('span[class*="summary"]')
                content = content_tag.get_text(strip=True) if content_tag else ''

                post = GubaPost(
                    post_id=post_id,
                    title=title,
                    author=author,
                    content=content[:200] if len(content) > 200 else content,  # 限制长度
                    publish_time=publish_time,
                    views=views,
                    replies=replies,
                    url=f"https://guba.eastmoney.com{post_url}" if post_url else ''
                )

                posts.append(post)

            except (AttributeError, KeyError, ValueError, IndexError) as e:
                # 预期的解析错误：单个帖子解析失败，跳过继续
                logger.debug(f"解析单个帖子时出错: {e}")
                continue
            except Exception as e:
                # 未预期的严重错误：记录并重新抛出
                logger.error(f"解析帖子列表时发生严重错误: {e}")
                raise

        logger.info(f"成功解析 {len(posts)} 条帖子")
        return posts

    @staticmethod
    def _parse_number(text: str) -> int:
        """解析数字，处理'万'等单位"""
        if not text:
            return 0

        text = text.strip().replace(',', '')

        if '万' in text:
            return int(float(text.replace('万', '')) * 10000)

        try:
            return int(text)
        except ValueError:
            return 0

    async def fetch_posts(self, stock_code: Optional[str] = None, max_pages: Optional[int] = None) -> List[GubaPost]:
        """
        获取帖子列表

        Args:
            stock_code: 股票代码，覆盖配置
            max_pages: 最大页数，覆盖配置

        Returns:
            帖子列表
        """
        if stock_code:
            self.config.stock_code = stock_code
        if max_pages:
            self.config.max_pages = max_pages

        logger.info(f"开始爬取 {self.config.stock_code}，共 {self.config.max_pages} 页")

        all_posts = []

        for page in range(1, self.config.max_pages + 1):
            html = await self._fetch_page(page)

            if html:
                posts = self._parse_post_list(html)
                all_posts.extend(posts)
            else:
                logger.warning(f"第 {page} 页获取失败，停止爬取")
                break

            # 延迟避免封禁
            if page < self.config.max_pages:
                await self._random_delay()

        self.posts = all_posts
        logger.info(f"爬取完成，共获取 {len(all_posts)} 条帖子")

        return all_posts

    def save_to_json(self, filename: Optional[str] = None) -> str:
        """
        保存为JSON文件

        Args:
            filename: 自定义文件名

        Returns:
            保存的文件路径
        """
        if not self.posts:
            logger.warning("没有数据可保存")
            return ""

        if filename is None:
            date_str = datetime.now().strftime("%Y%m%d")
            filename = DATA_DIR / f"guba_{self.config.stock_code}_{date_str}.json"
        else:
            filename = Path(filename)

        # 转换为字典列表
        data = [post.to_dict() for post in self.posts]

        # 保存文件
        filename.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding='utf-8'
        )

        logger.info(f"数据已保存到: {filename}")
        return str(filename)


async def main():
    """主函数示例"""
    config = CrawlerConfig(
        stock_code="000001",
        max_pages=3,
        debug_mode=True
    )

    async with GubaCrawler(config) as crawler:
        posts = await crawler.fetch_posts()
        crawler.save_to_json()

        # 打印前3条
        for post in posts[:3]:
            print(f"{post.title} - {post.author} ({post.views}阅读)")


if __name__ == "__main__":
    asyncio.run(main())
