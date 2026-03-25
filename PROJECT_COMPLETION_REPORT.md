# MiroFish 项目完成报告

**项目名称**: MiroFish - 多智能体股票舆情预测系统

**完成日期**: 2026-03-18

---

## 项目概述

基于 GraphRAG 和 OASIS 的多智能体 AI 预测引擎，通过模拟不同类型投资者（散户、机构、分析师）的行为来预测股价走势。

---

## 完成的功能模块

### 1. FinBERT 集成 ✅
**文件**: `src/sentiment/`

- 可插拔的情绪分析器架构
- 支持词典方法和 FinBERT 深度学习模型
- 工厂模式支持动态切换
- 配置文件支持选择分析器类型

### 2. 数据结构化 ✅
**文件**: `src/models/sentiment.py`

- 时间序列数据
- 情绪趋势指标
- 数据质量分数和置信度
- 辅助方法（is_bullish, is_bearish, is_neutral）

### 3. 数据去噪增强 ✅
**文件**: `src/data_sources/guba_source.py`

- 重复内容检测
- 垃圾内容检测
- 过度重复字符检测
- URL 过滤
- 低质量内容检测

### 4. InstituteAgent（机构智能体）✅
**文件**: `src/agents/institute_agent.py`

- DCF 现金流折现模型
- P/E、P/B 相对估值
- 长期持仓逻辑
- 调仓机制

### 5. AnalystAgent（分析师智能体）✅
**文件**: `src/agents/analyst_agent.py`

- 三种风格（bullish/bearish/balanced）
- 评级发布系统
- 市场共识生成
- 预期管理功能

### 6. 智能体间交流机制 ✅
**文件**: `src/agents/messaging.py`

- MessageType 枚举（评级更新、共识预警、市场信号、情绪转变）
- AgentMessage 数据类
- MessageBus 消息总线
- 影响权重机制

### 7. GraphRAG 知识图谱 ✅
**文件**: `src/knowledge_graph/`

- EntityExtractor - 实体提取（股票、公司、行业、事件、智能体）
- RelationshipBuilder - 关系构建（影响、归属、分析）
- GraphBuilder - 图谱构建器
- KnowledgeGraph - 基于 NetworkX 的图谱存储
- 支持图谱查询、中心性分析、路径查找

### 8. Web UI 可视化界面 ✅
**文件**: `web_ui/`

- Flask Web 服务器
- 实时数据展示
- 智能体状态监控
- 市场情绪可视化
- 模拟控制面板

---

## 项目结构

```
guba-sentiment/
├── src/
│   ├── agents/              # 智能体层
│   │   ├── base.py              # 基类
│   │   ├── retail_agent.py      # 散户智能体
│   │   ├── institute_agent.py   # 机构智能体 ✨
│   │   ├── analyst_agent.py     # 分析师智能体 ✨
│   │   └── messaging.py         # 消息系统 ✨
│   ├── sentiment/           # 情绪分析层 ✨
│   │   ├── base.py
│   │   ├── dictionary_analyzer.py
│   │   ├── finbert_analyzer.py
│   │   └── factory.py
│   ├── knowledge_graph/    # 知识图谱层 ✨
│   │   ├── entity_extractor.py
│   │   ├── relationship_builder.py
│   │   └── graph_builder.py
│   ├── data_sources/       # 数据源层
│   │   └── guba_source.py       # 增强的去噪和结构化 ✨
│   ├── market/              # 市场环境层
│   │   └── market_environment.py
│   └── models/              # 数据模型
│       └── sentiment.py       # 扩展的数据模型 ✨
├── web_ui/                # Web 界面 ✨
│   ├── app.py
│   └── templates/
│       └── index.html
├── config/                # 配置文件
├── tests/                 # 测试文件
└── requirements.txt       # 依赖管理
```

---

## 技术栈

| 领域 | 技术 |
|------|------|
| 后端 | Python, Flask |
| 数据处理 | Pandas, NumPy |
| 图谱 | NetworkX |
| 情绪分析 | 词典方法, FinBERT (可选) |
| 可视化 | HTML, CSS, JavaScript |
| 测试 | pytest |

---

## 核心特性

1. **多智能体模拟**
   - 散户：情绪驱动，羊群效应，损失厌恶
   - 机构：估值驱动，长期持仓
   - 分析师：预期管理，发布评级

2. **智能体交互**
   - 消息总线系统
   - 影响权重机制
   - 实时通信

3. **知识图谱**
   - 实体提取和关系构建
   - 图谱查询和分析
   - 可视化支持

4. **Web 可视化**
   - 实时监控
   - 交互式控制
   - 数据展示

---

## 测试状态

| 测试 | 状态 |
|------|------|
| test_sentiment_analyzers.py | ✅ 通过 |
| test_integration.py | ✅ 通过 |
| test_system.py | ✅ 通过 |
| test_institute_agent.py | ✅ 通过 |
| test_analyst_agent.py | ✅ 通过 |
| test_multi_agent_simulation.py | ✅ 通过 |
| test_knowledge_graph.py | ✅ 通过 |

---

## 未来扩展方向

1. **真实数据接入**
   - 实时股票行情 API
   - 财报数据库集成
   - 新闻 API 接入

2. **高级分析功能**
   - 时序预测模型
   - 风险评估系统
   - 回测框架

3. **可视化增强**
   - 知识图谱可视化
   - 实时图表更新
   - 交互式参数调整

4. **性能优化**
   - 异步处理
   - 缓存机制
   - 数据库支持

---

**项目状态**: 所有 P1、P2、P3 任务已完成，系统可投入使用。
