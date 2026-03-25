"""基于 FinBERT 的情绪分析器

FinBERT: 预训练的金融领域 BERT 模型，专门用于金融文本情绪分析

论文: "FinBERT: A Pretrained Financial Language Model for Financial Text Mining"
模型: ProsusAI/finbert

依赖:
- transformers>=4.30.0
- torch>=2.0.0

使用示例:
    analyzer = FinBERTAnalyzer()
    score = analyzer.analyze_title("今日股价大涨，利好消息！")
    # score ≈ 0.95 (positive)
"""
import logging
from typing import Dict, Any, Optional
import numpy as np

try:
    from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False

try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

from .base import BaseSentimentAnalyzer

logger = logging.getLogger(__name__)


class FinBERTAnalyzer(BaseSentimentAnalyzer):
    """基于 FinBERT 的金融情绪分析器

    FinBERT 是在金融文本上微调的 BERT 模型，
    能够识别: Positive, Negative, Neutral 三种情绪
    """

    # FinBERT 模型标签映射
    LABEL_TO_SCORE = {
        'positive': 1.0,   # 完全正面
        'neutral': 0.0,    # 中性
        'negative': -1.0,  # 完全负面
    }

    def _initialize(self) -> None:
        """初始化 FinBERT 模型"""
        if not TRANSFORMERS_AVAILABLE:
            raise ImportError(
                "transformers is required for FinBERTAnalyzer. "
                "Install it with: pip install transformers"
            )

        if not TORCH_AVAILABLE:
            raise ImportError(
                "torch is required for FinBERTAnalyzer. "
                "Install it with: pip install torch"
            )

        # 模型配置
        self.model_name = self.config.get(
            'model_name',
            'ProsusAI/finbert'  # 默认使用官方 FinBERT 模型
        )
        self.device = self.config.get('device', -1)  # -1: CPU, 0+: GPU
        self.batch_size = self.config.get('batch_size', 32)

        # 初始化模型
        logger.info(f"Loading FinBERT model: {self.model_name}")
        self._load_model()
        logger.info("FinBERT model loaded successfully")

    def _load_model(self) -> None:
        """加载 FinBERT 模型和分词器"""
        # 创建情感分析 pipeline
        # return_all_scores=True 返回所有类别的概率
        self.classifier = pipeline(
            'sentiment-analysis',
            model=self.model_name,
            tokenizer=self.model_name,
            device=self.device,
            return_all_scores=True,
            top_k=None  # 返回所有类别
        )

    def analyze_title(self, title: str) -> float:
        """分析标题的情绪

        Args:
            title: 帖子标题

        Returns:
            情绪分数 (-1 到 +1)
        """
        if not title or not title.strip():
            return 0.0

        # 截断过长的文本（FinBERT 最大长度 512）
        text = title[:512]

        try:
            # 获取预测结果
            results = self.classifier(text)[0]

            # 计算加权情绪分数
            sentiment_score = 0.0
            for result in results:
                label = result['label']
                score = result['score']
                sentiment_score += self.LABEL_TO_SCORE[label] * score

            return sentiment_score

        except Exception as e:
            logger.error(f"FinBERT analysis failed: {e}")
            # 降级：返回中性分数
            return 0.0

    def analyze_posts(self, posts: list, batch_size: Optional[int] = None) -> list:
        """批量分析帖子情绪（优化版）

        Args:
            posts: 帖子列表
            batch_size: 批处理大小

        Returns:
            添加情绪分数的帖子列表
        """
        if not posts:
            return []

        batch_size = batch_size or self.batch_size
        results = []

        # 准备文本
        texts = [post.get('title', '')[:512] for post in posts]

        # 批量预测
        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i:i + batch_size]

            try:
                batch_results = self.classifier(batch_texts)

                for post, predictions in zip(posts[i:i + batch_size], batch_results):
                    # 计算加权情绪分数
                    sentiment_score = 0.0
                    for pred in predictions:
                        label = pred['label']
                        score = pred['score']
                        sentiment_score += self.LABEL_TO_SCORE[label] * score

                    # 标记情绪类别
                    if sentiment_score > 0.3:
                        sentiment_label = 'positive'
                    elif sentiment_score < -0.3:
                        sentiment_label = 'negative'
                    else:
                        sentiment_label = 'neutral'

                    # 添加情绪信息
                    results.append({
                        **post,
                        'sentiment_score': round(sentiment_score, 4),
                        'sentiment_label': sentiment_label
                    })

            except Exception as e:
                logger.error(f"Batch analysis failed: {e}")
                # 降级：逐个分析
                for post in posts[i:i + batch_size]:
                    sentiment_score = self.analyze_title(post.get('title', ''))

                    if sentiment_score > 0.3:
                        sentiment_label = 'positive'
                    elif sentiment_score < -0.3:
                        sentiment_label = 'negative'
                    else:
                        sentiment_label = 'neutral'

                    results.append({
                        **post,
                        'sentiment_score': round(sentiment_score, 4),
                        'sentiment_label': sentiment_label
                    })

        return results

    def get_analyzer_info(self) -> Dict[str, Any]:
        """获取分析器信息"""
        info = super().get_analyzer_info()
        info.update({
            'model_name': self.model_name,
            'device': 'GPU' if self.device >= 0 else 'CPU',
            'batch_size': self.batch_size
        })
        return info


def check_dependencies() -> bool:
    """检查 FinBERT 依赖是否已安装

    Returns:
        True 如果依赖已安装
    """
    return TRANSFORMERS_AVAILABLE and TORCH_AVAILABLE


def get_install_command() -> str:
    """获取安装 FinBERT 依赖的命令

    Returns:
        pip 安装命令
    """
    commands = []
    if not TRANSFORMERS_AVAILABLE:
        commands.append("transformers>=4.30.0")
    if not TORCH_AVAILABLE:
        # 根据 CPU/GPU 给出不同的安装建议
        commands.append("torch")

    if commands:
        return f"pip install {' '.join(commands)}"
    return ""
