"""情绪分析模块

支持多种情绪分析方法：
- dictionary: 基于词典的规则方法
- finbert: 基于 FinBERT 深度学习模型
"""

from .base import BaseSentimentAnalyzer
from .dictionary_analyzer import DictionaryAnalyzer
from .factory import (
    create_sentiment_analyzer,
    list_available_analyzers,
    get_analyzer_info
)

__all__ = [
    'BaseSentimentAnalyzer',
    'DictionaryAnalyzer',
    'create_sentiment_analyzer',
    'list_available_analyzers',
    'get_analyzer_info',
]

# FinBERT analyzer will be available when dependencies are installed
try:
    from .finbert_analyzer import FinBERTAnalyzer
    __all__.append('FinBERTAnalyzer')
except ImportError:
    pass
