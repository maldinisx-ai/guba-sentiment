"""简单的 Web UI - MiroFish 多智能体模拟系统

基于 Flask 的可视化界面，展示：
- 智能体状态
- 市场环境
- 情绪分析
- 知识图谱
"""
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
_project_root = Path(__file__).parent.parent
if str(_project_root) not in sys.path:
    sys.path.append(str(_project_root))

from flask import Flask, render_template, jsonify, request
import json
from datetime import datetime

# 导入项目模块
from src.config import load_config
from src.factory.source_factory import DataSourceFactory
from src.factory.agent_factory import AgentFactory
from src.market.market_environment import MarketEnvironment
from src.models.enums import AgentType, DecisionType

app = Flask(__name__)
app.config['JSON_AS_ASCII'] = False

# 全局状态
config = None
market_env = None
simulation_running = False


@app.route('/')
def index():
    """首页"""
    return render_template('index.html')


@app.route('/api/status')
def get_status():
    """获取系统状态"""
    return jsonify({
        'status': 'running' if simulation_running else 'idle',
        'timestamp': datetime.now().isoformat(),
        'agents': len(market_env.get_agents()) if market_env else 0,
        'symbol': market_env.symbol if market_env else None
    })


@app.route('/api/market')
def get_market_state():
    """获取市场状态"""
    if not market_env:
        return jsonify({'error': 'Market not initialized'}), 404

    state = market_env.current_state
    return jsonify({
        'symbol': state.symbol,
        'current_price': state.current_price,
        'price_change': state.current_price - state.previous_price,
        'price_change_pct': state.price_change_pct(),
        'volume': state.volume,
        'timestamp': state.timestamp.isoformat()
    })


@app.route('/api/agents')
def get_agents():
    """获取智能体列表"""
    if not market_env:
        return jsonify({'agents': []})

    agents = []
    for agent in market_env.get_agents():
        agent_info = {
            'id': agent.get_name(),
            'type': agent.get_type().value,
            'name': agent.get_name(),
        }
        agents.append(agent_info)

    return jsonify({'agents': agents})


@app.route('/api/stocks')
def get_stocks():
    """获取股票列表"""
    if not market_env:
        return jsonify({'stocks': []})

    # MarketEnvironment 是单股票的
    stocks = [{
        'id': market_env.symbol,
        'name': market_env.symbol,
        'price': market_env.current_state.current_price
    }]

    return jsonify({'stocks': stocks})


@app.route('/api/simulate', methods=['POST'])
def run_simulation():
    """运行一轮模拟"""
    global simulation_running

    if not market_env:
        return jsonify({'error': 'System not initialized'}), 400

    try:
        from datetime import datetime, timedelta

        # 获取参数
        data = request.get_json() or {}
        rounds = data.get('rounds', 1)

        results = []
        for i in range(rounds):
            start_date = datetime.now() - timedelta(days=1)
            end_date = datetime.now()
            result = market_env.run_round(start_date=start_date, end_date=end_date)
            results.append({
                'round': i + 1,
                'price': result.market_state.current_price,
                'volume': result.market_state.volume,
                'num_decisions': len(result.decisions)
            })

        simulation_running = True

        return jsonify({
            'success': True,
            'rounds': rounds,
            'results': results
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/knowledge-graph')
def get_knowledge_graph():
    """获取知识图谱数据"""
    try:
        from src.knowledge_graph import GraphBuilder

        # 获取最近决策
        decisions = []
        if market_env:
            for agent in market_env.get_agents():
                if hasattr(agent, '_last_decision'):
                    decisions.append(agent._last_decision)

        # 构建图谱
        builder = GraphBuilder()
        graph = builder.build_from_agents(decisions)

        # 导出数据
        graph_data = graph.export_to_dict()

        return jsonify(graph_data)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


def initialize_system():
    """初始化系统"""
    global config, market_env

    # 加载配置
    config_loader = load_config()
    config = config_loader

    # 注册数据源类
    from src.data_sources.guba_source import GubaDataSource
    DataSourceFactory.register_source_class('guba_enhanced', GubaDataSource)

    # 注册智能体类
    from src.agents.retail_agent import RetailAgent
    from src.agents.institute_agent import InstituteAgent
    from src.agents.analyst_agent import AnalystAgent
    AgentFactory.register_agent_class(AgentType.RETAIL, RetailAgent)
    AgentFactory.register_agent_class(AgentType.INSTITUTE, InstituteAgent)
    AgentFactory.register_agent_class(AgentType.ANALYST, AnalystAgent)

    # 创建市场环境 (单股票)
    market_env = MarketEnvironment(
        symbol='000001',
        initial_price=10.0,
        price_volatility=0.02
    )

    # 创建并注册智能体
    source_factory = DataSourceFactory()
    agent_factory = AgentFactory()

    try:
        # 创建智能体
        agent_configs = config_loader.load_agent_configs()

        for agent_config in agent_configs:
            if not agent_config.get('enabled', False):
                continue

            agent_type = AgentType(agent_config['type'])
            data_source = source_factory.create_data_source(
                source_type='guba_enhanced',
                name='guba',
                config=agent_config.get('config', {})
            )

            agent = agent_factory.create_agent(
                agent_type=agent_type,
                name=agent_config['name'],
                data_source=data_source,
                config=agent_config.get('config', {})
            )

            market_env.register_agent(agent)

    except Exception as e:
        print(f"Warning: Some agents failed to initialize: {e}")

    print("System initialized successfully")


if __name__ == '__main__':
    initialize_system()
    print("Starting Web UI server...")
    print("Open http://localhost:5000 in your browser")
    app.run(host='0.0.0.0', port=5000, debug=True)
