# guba-sentiment

基于MiroFish架构的多智能体股票情感分析系统。

## 架构概览

```
guba-sentiment/
├── src/
│   ├── agents/              # 智能体模块
│   │   ├── base.py          # Agent抽象基类
│   │   └── retail_agent.py  # 散户智能体（行为金融学版）
│   ├── data_sources/        # 数据源模块
│   │   ├── base.py          # DataSource抽象基类
│   │   └── guba_source.py   # 股吧数据源（增强版）
│   ├── market/              # 市场环境模块
│   │   └── market_environment.py  # OASIS风格市场环境
│   ├── models/              # 数据模型
│   │   ├── enums.py         # 枚举类型
│   │   ├── decision.py      # 决策模型
│   │   └── sentiment.py     # 情感模型
│   ├── factory/             # 工厂模块
│   │   ├── agent_factory.py # 智能体工厂
│   │   └── source_factory.py# 数据源工厂
│   ├── crawler.py           # 股吧爬虫
│   ├── sentiment_analyzer.py # 情感分析器
│   └── stock_data.py        # 股价数据获取
├── config/                  # 配置文件
│   ├── agent_configs.yaml   # 智能体配置
│   └── source_configs.yaml  # 数据源配置
└── examples/                # 示例脚本
```

## 核心特性

### 1. 行为金融学模型

- **羊群效应 (Herd Factor)**: 智能体感知邻居决策并调整自身行为
- **损失厌恶 (Loss Aversion)**: 亏损时负面情绪放大（系数2.25）
- **记忆衰减 (Memory Decay)**: 历史情绪按艾宾浩斯曲线衰减

### 2. 数据去噪与增强

- 最小长度过滤
- 股票相关性检查
- 水贴识别
- 话题关键词提取
- 紧急度计算

### 3. OASIS风格市场环境

- 多智能体协调
- 市场状态管理
- 买卖压力计算
- 价格出清机制

## 快速开始

### 1. 运行系统测试

```bash
python test_system.py
```

### 2. 运行集成测试

```bash
python test_integration.py
```

### 3. 使用示例

```python
from src.agents import RetailAgent
from src.market import MarketEnvironment
from src.factory import AgentFactory, DataSourceFactory
from src.models.enums import AgentType

# 注册组件
from src.data_sources.guba_source import GubaDataSource
DataSourceFactory.register_source_class('guba', GubaDataSource)
AgentFactory.register_agent_class(AgentType.RETAIL, RetailAgent)

# 创建智能体
agent = AgentFactory.create_agent(...)

# 创建市场环境
market = MarketEnvironment(symbol="000001", initial_price=10.0)
market.register_agent(agent)

# 运行模拟
result = market.run_round(start_date, end_date)
```

## 配置

### 智能体配置 (config/agent_configs.yaml)

```yaml
agents:
  - name: "retail_agent_primary"
    type: "retail"
    enabled: true
    config:
      # 行为金融学参数
      herd_factor: 0.5        # 羊群效应强度
      loss_aversion: 2.25     # 损失厌恶系数
      memory_decay: 0.9       # 记忆衰减率
      # 决策阈值
      sentiment_threshold_buy: 0.6
      sentiment_threshold_sell: -0.4
```

### 数据源配置 (config/source_configs.yaml)

```yaml
data_sources:
  - name: "guba_enhanced"
    type: "guba"
    enabled: true
    config:
      # 去噪参数
      min_post_length: 10
      spam_keywords: ["广告", "加群"]
```

## 扩展性

### 添加新智能体

1. 创建新类继承 `Agent`
2. 实现 `_validate_config()` 和 `analyze()` 方法
3. 使用 `AgentFactory.register_agent_class()` 注册

### 添加新数据源

1. 创建新类继承 `DataSource`
2. 实现 `fetch_data()` 和 `is_available()` 方法
3. 使用 `DataSourceFactory.register_source_class()` 注册

## 待实现功能

- [ ] 机构智能体 (InstituteAgent)
- [ ] 分析师智能体 (AnalystAgent)
- [ ] FinBERT情感模型集成
- [ ] GraphRAG知识图谱
- [ ] Web UI界面

## 参考

- MiroFish: 多智能体AI预测引擎
- OASIS: Open AI Social Interaction Simulator
