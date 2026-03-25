"""东方财富股吧爬虫包"""

from .crawler import GubaCrawler
from .models import GubaPost, CrawlerConfig
from .anti_detection import get_stealth_headers

__all__ = [
    'GubaCrawler',
    'GubaPost',
    'CrawlerConfig',
    'get_stealth_headers'
]

__version__ = '1.0.0'
