"""爬虫测试"""

import pytest
import asyncio
from pathlib import Path
import json
import tempfile

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.crawler import GubaCrawler
from src.models import CrawlerConfig, GubaPost


@pytest.fixture
async def crawler():
    """创建爬虫实例"""
    config = CrawlerConfig(
        stock_code="000001",
        max_pages=1,
        debug_mode=True
    )
    crawler = GubaCrawler(config)
    await crawler.start()
    yield crawler
    await crawler.close()


@pytest.mark.asyncio
async def test_crawler_initialization():
    """测试爬虫初始化"""
    config = CrawlerConfig(stock_code="000001")
    crawler = GubaCrawler(config)

    assert crawler.config.stock_code == "000001"
    assert crawler.config.max_pages == 3


@pytest.mark.asyncio
async def test_fetch_single_page(crawler):
    """测试获取单页数据"""
    posts = await crawler.fetch_posts(max_pages=1)

    # 验证返回了数据
    assert isinstance(posts, list)
    # 注意：实际运行时会有数据，但测试环境可能无法访问网络


@pytest.mark.asyncio
async def test_parse_html():
    """测试HTML解析"""
    # 模拟HTML
    mock_html = """
    <html>
        <body>
            <div class="articleh">
                <span class="l2">12</span>
                <span class="l3">
                    <a href="/news,000001,123456.html">测试标题</a>
                    <span>测试内容摘要</span>
                </span>
                <span class="l4"><a>测试作者</a></span>
                <span class="l5">2024-01-01 12:00</span>
                <span class="l6">1.2万</span>
            </div>
        </body>
    </html>
    """

    crawler = GubaCrawler()
    posts = crawler._parse_post_list(mock_html)

    assert len(posts) > 0
    assert posts[0].title == "测试标题"
    assert posts[0].author == "测试作者"


@pytest.mark.asyncio
async def test_number_parsing():
    """测试数字解析"""
    crawler = GubaCrawler()

    assert crawler._parse_number("1000") == 1000
    assert crawler._parse_number("1.2万") == 12000
    assert crawler._parse_number("0") == 0


def test_guba_post_model():
    """测试数据模型"""
    post = GubaPost(
        post_id="123",
        title="测试",
        author="作者",
        content="内容",
        publish_time="2024-01-01",
        views=100,
        replies=10,
        url="http://test.com"
    )

    assert post.post_id == "123"
    assert post.views == 100

    # 测试序列化
    data_dict = post.to_dict()
    assert data_dict['post_id'] == "123"
    assert isinstance(data_dict, dict)


@pytest.mark.asyncio
async def test_save_to_json(tmp_path):
    """测试JSON保存"""
    config = CrawlerConfig(stock_code="000001")
    crawler = GubaCrawler(config)

    # 添加测试数据
    crawler.posts = [
        GubaPost(
            post_id="1",
            title="测试",
            author="作者",
            content="内容",
            publish_time="2024-01-01",
            views=100,
            replies=10,
            url="http://test.com"
        )
    ]

    # 保存到临时文件
    filename = tmp_path / "test.json"
    crawler.save_to_json(str(filename))

    # 验证文件存在
    assert filename.exists()

    # 验证内容
    content = filename.read_text(encoding='utf-8')
    data = json.loads(content)
    assert len(data) == 1
    assert data[0]['title'] == "测试"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
