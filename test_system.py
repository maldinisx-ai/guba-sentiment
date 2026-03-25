# -*- coding: utf-8 -*-
"""
System Test - RetailAgent and MarketEnvironment
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add project path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.agents import RetailAgent
from src.market import MarketEnvironment
from src.models.enums import AgentType, DecisionType
from src.factory import AgentFactory, DataSourceFactory
from src.config import ConfigLoader


def main():
    print("=" * 60)
    print("System Test - Retail Agent & Market Environment")
    print("=" * 60)
    print()

    # Setup
    print("Step 1: Setup system...")
    from src.data_sources.guba_source import GubaDataSource
    DataSourceFactory.register_source_class('guba', GubaDataSource)
    AgentFactory.register_agent_class(AgentType.RETAIL, RetailAgent)
    print("  [OK] System initialized")
    print()

    # Load config
    print("Step 2: Load config...")
    source_configs_list = ConfigLoader.load_source_configs(
        str(project_root / 'config' / 'source_configs.yaml')
    )
    agent_configs_list = ConfigLoader.load_agent_configs(
        str(project_root / 'config' / 'agent_configs.yaml')
    )
    print("  [OK] Configurations loaded")
    print()

    # Create agent
    print("Step 3: Create retail agent...")
    retail_config = None
    guba_config = None

    for cfg in agent_configs_list:
        if cfg.get('type') == 'retail' and cfg.get('enabled'):
            retail_config = cfg
            break

    for cfg in source_configs_list:
        if cfg.get('type') == 'guba' and cfg.get('enabled'):
            guba_config = cfg
            break

    if not retail_config or not guba_config:
        print("  [ERROR] Config not found")
        return 1

    data_source = DataSourceFactory.create_data_source(
        source_type='guba',
        name=guba_config['name'],
        config=guba_config['config']
    )

    agent = AgentFactory.create_agent(
        agent_type=AgentType.RETAIL,
        name=retail_config['name'],
        data_source=data_source,
        config=retail_config['config']
    )

    print(f"  [OK] Agent created: {agent.get_name()}")
    print(f"       Herd factor: {agent.herd_factor}")
    print(f"       Loss aversion: {agent.loss_aversion}")
    print(f"       Memory decay: {agent.memory_decay}")
    print()

    # Test single agent analysis
    print("Step 4: Test single agent analysis...")
    print("-" * 40)

    symbol = "000001"
    end_date = datetime.now()
    start_date = end_date - timedelta(days=7)

    print(f"  Symbol: {symbol}")
    print(f"  Date range: {start_date.date()} to {end_date.date()}")
    print()

    decision = agent.analyze(
        symbol=symbol,
        start_date=start_date,
        end_date=end_date,
        neighbors=None,
        current_price=None,
        purchase_price=None
    )

    print("=" * 40)
    print("Decision Result:")
    print("=" * 40)
    print(f"  Decision: {decision.decision.value.upper()}")
    print(f"  Confidence: {decision.confidence:.2%}")
    print()
    print(f"  Reason: {decision.reason}")
    print()

    # Test market environment
    print()
    print("Step 5: Test market environment...")
    print("-" * 40)

    market = MarketEnvironment(
        symbol=symbol,
        initial_price=10.0,
        price_volatility=0.03,
        volume_base=1000000
    )

    market.register_agent(agent)
    print(f"  [OK] Market created for {symbol}")
    print(f"  [OK] Agent registered")
    print()

    # Run simulation
    print("Step 6: Run multi-round simulation...")
    print("-" * 40)

    rounds = 2
    for i in range(rounds):
        result = market.run_round(
            start_date=start_date,
            end_date=end_date,
            enable_herd_effect=True
        )

        print(f"  Round {i+1}:")
        print(f"    Price: {result.market_state.current_price:.2f}")
        print(f"    Change: {result.market_state.price_change_pct():+.2%}")
        print(f"    Decision: {result.consensus.value if result.consensus else 'N/A'}")
        print(f"    Confidence: {result.avg_confidence:.2%}")
        print()

    # Generate report
    print("=" * 40)
    print("Market Report:")
    print("=" * 40)

    report = market.generate_report()

    if 'price_stats' in report:
        stats = report['price_stats']
        print(f"  Initial: {stats['initial']:.2f}")
        print(f"  Current: {stats['current']:.2f}")
        print(f"  Return: {stats['total_return']:+.2%}")

    print()
    print("=" * 60)
    print("All tests completed successfully!")
    print("=" * 60)

    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
