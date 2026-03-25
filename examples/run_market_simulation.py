"""
市场环境模拟示例

演示如何使用 MarketEnvironment 进行多智能体多轮模拟
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.market import MarketEnvironment
from src.agents import RetailAgent
from src.models.enums import AgentType, DecisionType
from src.factory import AgentFactory, DataSourceFactory
from src.config import ConfigLoader
import json


def setup_system():
    """初始化系统组件"""
    # 注册数据源
    from src.data_sources.guba_source import GubaDataSource
    DataSourceFactory.register_source_class('guba', GubaDataSource)

    # 注册智能体
    AgentFactory.register_agent_class(
        agent_type=AgentType.RETAIL,
        agent_class=RetailAgent
    )


def load_config():
    """加载配置"""
    source_configs = ConfigLoader.load_source_configs(
        str(project_root / 'config' / 'source_configs.yaml')
    )

    agent_configs = ConfigLoader.load_agent_configs(
        str(project_root / 'config' / 'agent_configs.yaml')
    )

    return source_configs, agent_configs


def create_multiple_retail_agents(count: int, source_configs, agent_configs):
    """创建多个散户智能体（模拟不同散户群体）"""
    agents = []

    # 获取guba配置
    guba_config = None
    for source_cfg in source_configs['data_sources']:
        if source_cfg.get('type') == 'guba' and source_cfg.get('enabled'):
            guba_config = source_cfg
            break

    if not guba_config:
        raise ValueError("No enabled guba data source found")

    # 获取散户配置
    retail_base_config = None
    for agent_cfg in agent_configs['agents']:
        if agent_cfg.get('type') == 'retail' and agent_cfg.get('enabled'):
            retail_base_config = agent_cfg
            break

    if not retail_base_config:
        raise ValueError("No enabled retail agent config found")

    # 创建数据源（所有智能体共享同一个数据源）
    data_source = DataSourceFactory.create_data_source(
        source_type='guba',
        name=guba_config['name'],
        config=guba_config['config']
    )

    # 创建多个智能体，每个有略微不同的参数
    import numpy as np

    for i in range(count):
        # 略微调整参数，模拟不同散户群体
        config = retail_base_config['config'].copy()

        # 羊群效应因子：0.3 - 0.7
        config['herd_factor'] = np.clip(
            config['herd_factor'] + np.random.uniform(-0.2, 0.2),
            0.0, 1.0
        )

        # 损失厌恶：1.8 - 2.7
        config['loss_aversion'] = np.clip(
            config['loss_aversion'] + np.random.uniform(-0.45, 0.45),
            1.0, 5.0
        )

        # 记忆衰减：0.85 - 0.95
        config['memory_decay'] = np.clip(
            config['memory_decay'] + np.random.uniform(-0.05, 0.05),
            0.0, 1.0
        )

        agent = AgentFactory.create_agent(
            agent_type=AgentType.RETAIL,
            name=f"retail_agent_{i+1}",
            data_source=data_source,
            config=config
        )

        agents.append(agent)

    return agents


def print_round_summary(result, round_num):
    """打印本轮摘要"""
    print(f"\n{'='*60}")
    print(f"Round {round_num} Summary")
    print(f"{'='*60}")

    state = result.market_state
    print(f"Price: {state.current_price:.2f} ({state.price_change_pct():+.2%})")
    print(f"Volume: {state.volume:,}")
    print(f"Participants: {state.participant_count}")
    print(f"  Buy: {state.buy_count} | Sell: {state.sell_count} | Hold: {state.hold_count}")
    print(f"Buy Pressure: {state.buy_pressure:.2f} | Sell Pressure: {state.sell_pressure:.2f}")
    print(f"\nConsensus: {result.consensus.value if result.consensus else 'N/A'} (strength: {result.consensus_strength:.2%})")
    print(f"Avg Confidence: {result.avg_confidence:.2%}")

    # 显示各智能体决策
    print(f"\n{'Agent':<20} {'Decision':<12} {'Confidence':<10} {'Reason'}")
    print("-" * 80)
    for decision in result.decisions:
        print(f"{decision.agent_name:<20} {decision.decision.value:<12} {decision.confidence:<10.2%} {decision.reason[:40]}...")


def main():
    """主函数"""
    print("=" * 60)
    print("多智能体市场模拟系统")
    print("=" * 60)
    print()

    try:
        # 1. 初始化系统
        print("Step 1: 初始化系统...")
        setup_system()
        print("✓ System initialized")

        # 2. 加载配置
        print("\nStep 2: 加载配置...")
        source_configs, agent_configs = load_config()
        print("✓ Configurations loaded")

        # 3. 创建多个散户智能体
        print("\nStep 3: 创建散户智能体...")
        agent_count = 5
        agents = create_multiple_retail_agents(agent_count, source_configs, agent_configs)
        print(f"✓ Created {len(agents)} retail agents")

        # 显示每个智能体的参数
        print("\nAgent Parameters:")
        for agent in agents:
            print(f"  {agent.name}:")
            print(f"    Herd factor: {agent.herd_factor:.3f}")
            print(f"    Loss aversion: {agent.loss_aversion:.3f}")
            print(f"    Memory decay: {agent.memory_decay:.3f}")

        # 4. 创建市场环境
        print("\nStep 4: 创建市场环境...")
        symbol = "000001"  # 平安银行
        initial_price = 10.0
        market = MarketEnvironment(
            symbol=symbol,
            initial_price=initial_price,
            price_volatility=0.03,  # 3% 日波动
            volume_base=1000000
        )
        print(f"✓ Market created for {symbol} at {initial_price}")

        # 5. 注册智能体
        print("\nStep 5: 注册智能体...")
        for agent in agents:
            market.register_agent(agent)
        print(f"✓ Registered {len(agents)} agents")

        # 6. 运行多轮模拟
        print("\nStep 6: 运行多轮模拟...")
        print("-" * 60)

        rounds = 3
        end_date = datetime.now()
        start_date = end_date - timedelta(days=7)

        for round_num in range(1, rounds + 1):
            result = market.run_round(
                start_date=start_date,
                end_date=end_date,
                enable_herd_effect=True
            )
            print_round_summary(result, round_num)

        # 7. 生成报告
        print("\n" + "=" * 60)
        print("Market Report")
        print("=" * 60)

        report = market.generate_report()

        print(f"\nSymbol: {report['symbol']}")
        print(f"Rounds: {report['rounds']}")

        if 'price_stats' in report:
            stats = report['price_stats']
            print(f"\nPrice Statistics:")
            print(f"  Initial: {stats['initial']:.2f}")
            print(f"  Current: {stats['current']:.2f}")
            print(f"  Min: {stats['min']:.2f}")
            print(f"  Max: {stats['max']:.2f}")
            print(f"  Mean: {stats['mean']:.2f}")
            print(f"  Std: {stats['std']:.2f}")
            print(f"  Total Return: {stats['total_return']:+.2%}")

        if 'volatility' in report:
            print(f"\nVolatility: {report['volatility']:.2%}")

        if 'consensus_distribution' in report:
            print(f"\nConsensus Distribution:")
            for decision_type, count in report['consensus_distribution'].items():
                if count > 0:
                    print(f"  {decision_type}: {count} rounds")

        # 8. 保存报告
        report_path = project_root / 'output' / f'market_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        report_path.parent.mkdir(exist_ok=True)

        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        print(f"\n✓ Report saved to {report_path}")

    except FileNotFoundError as e:
        print(f"❌ 数据文件未找到: {e}")
        print("   请确保已运行爬虫并生成数据文件")
    except Exception as e:
        print(f"❌ 错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
