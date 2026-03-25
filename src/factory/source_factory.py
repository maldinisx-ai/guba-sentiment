"""数据源工厂"""

from typing import Dict, Type
import logging

from ..data_sources.base import DataSource

logger = logging.getLogger(__name__)


class DataSourceFactory:
    """数据源工厂"""

    _source_classes: Dict[str, Type[DataSource]] = {}

    @classmethod
    def register_source_class(cls, source_type: str, source_class: Type[DataSource]) -> None:
        """
        注册新的数据源类

        Args:
            source_type: 数据源类型
            source_class: 数据源类
        """
        cls._source_classes[source_type] = source_class
        logger.info(f"Registered data source class: {source_type} -> {source_class.__name__}")

    @classmethod
    def create_data_source(cls, source_type: str, name: str, config: Dict) -> DataSource:
        """
        创建数据源实例

        Args:
            source_type: 数据源类型
            name: 数据源名称
            config: 配置字典

        Returns:
            DataSource: 数据源实例
        """
        if source_type not in cls._source_classes:
            raise ValueError(f"Unknown data source type: {source_type}")

        source_class = cls._source_classes[source_type]
        try:
            data_source = source_class(name=name, config=config)
            logger.info(f"Created data source: {name} (type: {source_type})")
            return data_source
        except Exception as e:
            logger.error(f"Failed to create data source {name}: {e}")
            raise
