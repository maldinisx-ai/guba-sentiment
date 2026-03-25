"""
散户智能体运行示例

演示如何使用 RetailAgent 进行股票情感分析和决策
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.agents import RetailAgent
from src.models.enums import DecisionType, AgentType
from src.factory import AgentFactory, DataSourceFactory
from src.config import ConfigLoader


def setup_system():
    """初始化系统组件"""
    # 1. 注册数据源
    from src.data_sources.guba_source import GubaDataSource
    DataSourceFactory.register_source_class('guba', GubaDataSource)

    # 2. 注册智能体
    AgentFactory.register_agent_class(
        agent_type=AgentType.RETAIL,
        agent_class=RetailAgent
    )

    print("✓ System initialized")
    print()


def load_config():
    """加载配置"""
    # 加载数据源配置
    source_configs = ConfigLoader.load_source_configs(
        str(project_root / 'config' / 'source_configs.yaml')
    )

    # 加载智能体配置
    agent_configs = ConfigLoader.load_agent_configs(
        str(project_root / 'config' / 'agent_configs.yaml')
    )

    return source_configs, agent_configs


def create_retail_agent(source_configs, agent_configs):
    """创建散户智能体"""
    # 找到启用的散户智能体配置
    retail_config = None
    guba_config = None

    for agent_cfg in agent_configs['agents']:
        if agent_cfg.get('type') == 'retail' and agent_cfg.get('enabled'):
            retail_config = agent_cfg
            break

    for source_cfg in source_configs['data_sources']:
        if source_cfg.get('type') == 'guba' and source_cfg.get('enabled'):
            guba_config = source_cfg
            break

    if not retail_config:
        raise ValueError("No enabled retail agent found in config")

    if not guba_config:
        raise ValueError("No enabled guba data source found in config")

    # 创建数据源
    data_source = DataSourceFactory.create_data_source(
        source_type='guba',
        name=guba_config['name'],
        config=guba_config['config']
    )

    # 创建智能体
    agent = AgentFactory.create_agent(
        agent_type=AgentType.RETAIL,
        name=retail_config['name'],
        data_source=data_source,
        config=retail_config['config']
    )

    return agent


def main():
    """主函数"""
    print("=" * 60)
    print("散户智能体分析系统")
    print("=" * 60)
    print()

    try:
        # 1. 初始化系统
        print("Step 1: 初始化系统...")
        setup_system()

        # 2. 加载配置
        print("Step 2: 加载配置...")
        source_configs, agent_configs = load_config()
        print("✓ Configurations loaded")
        print()

        # 3. 创建智能体
        print("Step 3: 创建散户智能体...")
        agent = create_retail_agent(source_configs, agent_configs)
        print(f"✓ Agent created: {agent.get_name()}")
        print(f"  - Agent type: {agent.get_type().value}")
        print(f"  - Herd factor: {agent.herd_factor}")
        print(f"  - Loss aversion: {agent.loss_aversion}")
        print(f"  - Memory decay: {agent.memory_decay}")
        print()

        # 4. 执行分析
        print("Step 4: 执行情感分析...")
        print("-" * 40)

        # 分析参数
        symbol = "000001"  # 平安银行
        end_date = datetime.now()
        start_date = end_date - timedelta(days=7)

        print(f"Stock: {symbol}")
        print(f"Date range: {start_date.date()} to {end_date.date()}")
        print()

        # 执行分析
        decision = agent.analyze(
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
            neighbors=None,  # 无邻居智能体
            current_price=None,
            purchase_price=None
        )

        # 5. 输出决策
        print("=" * 40)
        print("分析结果")
        print("=" * 40)
        print(f"决策: {decision.decision.value.upper()}")
        print(f"置信度: {decision.confidence:.2%}")
        print()
        print("原因:")
        print(f"  {decision.reason}")
        print()
        print("元数据:")
        for key, value in decision.metadata.items():
            if key != 'topic_distribution':
                print(f"  {key}: {value}")
        print()

        # 6. 显示话题分布
        if decision.metadata.get('topic_distribution'):
            print("话题分布:")
            for topic, ratio in decision.metadata['topic_distribution'].items():
                print(f"  - {topic}: {ratio:.1%}")
        print()

    except FileNotFoundError as e:
        print(f"❌ 数据文件未找到: {e}")
        print("   请确保已运行爬虫并生成数据文件")
    except Exception as e:
        print(f"❌ 错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
