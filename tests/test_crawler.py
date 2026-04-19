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


@pytest.fixture
def sync_crawler():
    """创建同步爬虫实例（不需要网络）"""
    return GubaCrawler()


@pytest.mark.asyncio
async def test_crawler_initialization():
    """测试爬虫初始化"""
    config = CrawlerConfig(stock_code="000001")
    crawler = GubaCrawler(config)

    assert crawler.config.stock_code == "000001"
    assert crawler.config.max_pages == 3


@pytest.mark.asyncio
@pytest.mark.skip(reason="Requires network access and async fixture setup")
async def test_fetch_single_page():
    """测试获取单页数据（需要网络访问）"""
    # 注意：此测试需要网络访问和完整的 async fixture 配置
    # 在 CI/CD 环境中通常会被跳过
    pass


@pytest.mark.asyncio
async def test_parse_html(sync_crawler):
    """测试HTML解析"""
    # 模拟HTML - 使用语义化类名以匹配解析器选择器
    mock_html = """
    <html>
        <body>
            <div class="articleh">
                <span class="l2">12</span>
                <span class="l3">
                    <a href="/news,000001,123456.html">测试标题</a>
                    <span>测试内容摘要</span>
                </span>
                <span class="author"><a>测试作者</a></span>
                <span class="l5 update">2024-01-01 12:00</span>
                <span class="l6 read">1.2万</span>
            </div>
        </body>
    </html>
    """

    posts = sync_crawler._parse_post_list(mock_html)

    assert len(posts) > 0
    assert posts[0].title == "测试标题"
    assert posts[0].author == "测试作者"


@pytest.mark.asyncio
async def test_number_parsing(sync_crawler):
    """测试数字解析"""
    assert sync_crawler._parse_number("1000") == 1000
    assert sync_crawler._parse_number("1.2万") == 12000
    assert sync_crawler._parse_number("0") == 0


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
async def test_save_to_json(tmp_path, sync_crawler):
    """测试JSON保存"""
    # 添加测试数据
    sync_crawler.posts = [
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
    sync_crawler.save_to_json(str(filename))

    # 验证文件存在
    assert filename.exists()

    # 验证内容
    content = filename.read_text(encoding='utf-8')
    data = json.loads(content)
    assert len(data) == 1
    assert data[0]['title'] == "测试"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
