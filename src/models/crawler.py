"""爬虫数据模型定义"""

from dataclasses import dataclass, asdict
from typing import Optional
from datetime import datetime
import json


@dataclass
class GubaPost:
    """股吧帖子数据模型"""
    post_id: str           # 帖子ID
    title: str             # 标题
    author: str            # 作者
    content: str           # 内容摘要
    publish_time: str      # 发布时间
    views: int             # 阅读数
    replies: int           # 回复数
    url: str               # 帖子链接

    def to_dict(self) -> dict:
        """转换为字典"""
        return asdict(self)

    def to_json(self) -> str:
        """转换为JSON字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)


@dataclass
class CrawlerConfig:
    """爬虫配置"""
    stock_code: str = "000001"      # 股票代码
    max_pages: int = 3              # 最大爬取页数
    delay_range: tuple = (1, 3)     # 请求延迟范围(秒)
    debug_mode: bool = False        # 调试模式
    timeout: int = 30               # 请求超时时间
    max_retries: int = 3            # 最大重试次数

    # 反爬虫配置
    user_agent: Optional[str] = None  # 自定义User-Agent
    use_proxy: bool = False           # 是否使用代理
