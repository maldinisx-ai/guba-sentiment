"""基于词典的情绪分析器"""
import re
import logging
from typing import Dict, Any
from .base import BaseSentimentAnalyzer

logger = logging.getLogger(__name__)


class DictionaryAnalyzer(BaseSentimentAnalyzer):
    """基于金融情绪词典的分析器（增强版）

    特点：
    - 移除正面和负面词典中的重复词
    - 添加否定词处理
    - 添加程度副词加权
    """

    def _initialize(self) -> None:
        """初始化情绪词典"""
        # 程度副词权重
        self.degree_modifiers = {
            '微': 0.5,      # 微涨
            '小': 0.7,      # 小涨
            '略': 0.8,      # 略涨
            '大': 1.3,      # 大涨
            '暴': 1.8,      # 暴涨
            '飞': 1.6,      # 飞涨
            '强': 1.4,      # 强涨
            '狂': 2.0,      # 疯涨
        }

        # 否定词
        self.negation_words = {
            '不', '没', '非', '无', '未', '别',
        }

        # 正面情绪词（股票相关）- 移除与负面的重复词
        self.positive_words = {
            # 涨价相关
            '涨', '暴涨', '大涨', '突破', '新高', '拉升', '飞涨',
            '封板', '涨停', '连板', '翻倍', '翻番', '收涨',
            # 利好相关
            '利好', '大利', '盈利', '净利', '大增', '激增',
            '回购', '增持', '买入', '推荐', '强推', '持有', '拿住',
            '牛', '牛市', '看多', '做多', '上涨', '上升', '反弹',
            # 优质相关
            '优质', '龙头', '领涨', '核心', '稀缺', '价值', '低估',
            # 资金相关
            '抄底', '加仓', '补仓', '满仓', '重仓',
            # 积极描述
            '强势', '强劲', '向好', '喜人', '亮眼', '优异', '出色',
            '稳健', '活跃', '火热', '抢筹', '发力',
        }

        # 负面情绪词 - 移除与正面的重复词
        self.negative_words = {
            # 下跌相关
            '跌', '暴跌', '大跌', '跳水', '崩盘', '闪崩', '破位', '跌破',
            '新低', '阴跌', '跌停', '收跌', '下挫',
            # 利空相关
            '利空', '减持', '抛售', '割肉', '止损', '跑路', '出货',
            '熊', '熊市', '看空', '做空', '回调', '调整',
            # 负面评价
            '垃圾', '烂', '坑', '骗局', '割韭菜', '套人', '陷阱', '雷',
            '高估', '泡沫', '完蛋', '凉凉',
            # 操作相关
            '被套', '深套', '解套', '套牢',
            # 消极描述
            '疲软', '低迷', '萎靡', '清淡', '冷清', '恐慌', '担忧',
        }

        # 创建正则表达式（按长度排序，优先匹配长词）
        self.positive_pattern = re.compile(
            '|'.join(sorted(self.positive_words, key=len, reverse=True))
        )
        self.negative_pattern = re.compile(
            '|'.join(sorted(self.negative_words, key=len, reverse=True))
        )
        self.negation_pattern = re.compile('|'.join(self.negation_words))
        self.degree_pattern = re.compile(
            '|'.join(sorted(self.degree_modifiers.keys(), key=len, reverse=True))
        )

        logger.info(
            f"DictionaryAnalyzer initialized: "
            f"{len(self.positive_words)} positive, "
            f"{len(self.negative_words)} negative, "
            f"{len(self.negation_words)} negation, "
            f"{len(self.degree_modifiers)} degree modifiers"
        )

    def analyze_title(self, title: str) -> float:
        """分析标题的情绪

        Args:
            title: 帖子标题

        Returns:
            情绪分数 (-1 到 +1)
        """
        if not title:
            return 0.0

        # 检测否定词
        has_negation = bool(self.negation_pattern.search(title))

        # 提取程度副词
        degree_matches = self.degree_pattern.findall(title)
        degree_weight = 1.0
        if degree_matches:
            # 使用最强的程度副词
            degree_weight = max(
                self.degree_modifiers.get(d, 1.0) for d in degree_matches
            )

        # 统计正面和负面词数量
        pos_matches = self.positive_pattern.findall(title)
        neg_matches = self.negative_pattern.findall(title)

        # 计算基础情绪分数
        pos_score = len(pos_matches) * degree_weight
        neg_score = len(neg_matches) * degree_weight

        # 应用否定词
        if has_negation:
            # 否定词反转情绪
            if pos_score > 0 and neg_score == 0:
                # "不涨" -> 负面
                neg_score = pos_score * 0.8
                pos_score = 0
            elif neg_score > 0 and pos_score == 0:
                # "不跌" -> 正面
                pos_score = neg_score * 0.8
                neg_score = 0

        # 计算净情绪分数
        if pos_score == 0 and neg_score == 0:
            return 0.0
        elif pos_score > 0 and neg_score == 0:
            # 只有正面情绪
            return min(0.8, 0.5 + pos_score * 0.1)
        elif neg_score > 0 and pos_score == 0:
            # 只有负面情绪
            return max(-0.8, -0.5 - neg_score * 0.1)
        else:
            # 混合情绪，按比例计算
            total = pos_score + neg_score
            net_score = (pos_score - neg_score) / total
            return net_score
