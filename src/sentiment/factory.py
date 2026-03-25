"""情绪分析器工厂"""
import logging
from typing import Dict, Any

from .base import BaseSentimentAnalyzer
from .dictionary_analyzer import DictionaryAnalyzer

logger = logging.getLogger(__name__)

# 延迟导入 FinBERT（避免依赖问题）
_finbert_available = False
try:
    from .finbert_analyzer import FinBERTAnalyzer, check_dependencies
    _finbert_available = True
except ImportError:
    FinBERTAnalyzer = None
    check_dependencies = None


# 分析器注册表
_ANALYZER_REGISTRY: Dict[str, type] = {
    'dictionary': DictionaryAnalyzer,
}

if _finbert_available:
    _ANALYZER_REGISTRY['finbert'] = FinBERTAnalyzer


def create_sentiment_analyzer(
    analyzer_type: str = 'dictionary',
    config: Dict[str, Any] = None
) -> BaseSentimentAnalyzer:
    """创建情绪分析器

    Args:
        analyzer_type: 分析器类型 ('dictionary', 'finbert')
        config: 配置参数

    Returns:
        情绪分析器实例

    Raises:
        ValueError: 不支持的分析器类型

    Examples:
        >>> analyzer = create_sentiment_analyzer('dictionary')
        >>> analyzer = create_sentiment_analyzer('finbert', {'device': 0})
    """
    analyzer_type = analyzer_type.lower()

    if analyzer_type not in _ANALYZER_REGISTRY:
        available = ', '.join(_ANALYZER_REGISTRY.keys())
        raise ValueError(
            f"Unsupported analyzer type: {analyzer_type}. "
            f"Available: {available}"
        )

    analyzer_class = _ANALYZER_REGISTRY[analyzer_type]

    # FinBERT 特殊处理
    if analyzer_type == 'finbert':
        if not _finbert_available:
            logger.error(
                "FinBERT dependencies not installed. "
                "Install with: pip install transformers torch"
            )
            # 降级到词典方法
            logger.warning("Falling back to dictionary analyzer")
            analyzer_class = DictionaryAnalyzer
        else:
            if check_dependencies and not check_dependencies():
                logger.warning("FinBERT dependencies incomplete, falling back to dictionary")
                analyzer_class = DictionaryAnalyzer

    logger.info(f"Creating {analyzer_class.__name__}")
    return analyzer_class(config=config)


def list_available_analyzers() -> list:
    """列出所有可用的分析器类型

    Returns:
        分析器类型列表
    """
    return list(_ANALYZER_REGISTRY.keys())


def get_analyzer_info(analyzer_type: str) -> Dict[str, Any]:
    """获取分析器信息

    Args:
        analyzer_type: 分析器类型

    Returns:
        分析器信息字典
    """
    analyzer_type = analyzer_type.lower()

    if analyzer_type not in _ANALYZER_REGISTRY:
        return {'error': f'Unknown analyzer type: {analyzer_type}'}

    analyzer_class = _ANALYZER_REGISTRY[analyzer_type]

    info = {
        'type': analyzer_type,
        'class': analyzer_class.__name__,
        'available': True,
    }

    # FinBERT 特殊信息
    if analyzer_type == 'finbert':
        if _finbert_available and check_dependencies:
            info['dependencies_installed'] = check_dependencies()
            if not info['dependencies_installed']:
                info['install_command'] = "pip install transformers torch"
        else:
            info['available'] = False
            info['install_command'] = "pip install transformers torch"

    return info
