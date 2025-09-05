from flask import Flask, render_template, request, jsonify, redirect, url_for
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
import os
from datetime import datetime, timezone, timedelta
import time

# 导入新的数据库模型和数据服务
from models import db, User
from data_service import data_service

# 导入OKX API模块
try:
    from okx_api import OKXAPI, format_okx_balance_data
    OKX_AVAILABLE = True
except ImportError:
    OKX_AVAILABLE = False
    print("警告: OKX API模块未找到，将使用模拟数据")

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here-change-in-production'

# 北京时间时区
BEIJING_TZ = timezone(timedelta(hours=8))

def get_beijing_time():
    """获取北京时间"""
    return datetime.now(BEIJING_TZ)

def format_beijing_time(dt=None, format_str='%Y-%m-%d %H:%M:%S'):
    """格式化北京时间为字符串"""
    if dt is None:
        dt = get_beijing_time()
    elif dt.tzinfo is None:
        # 如果没有时区信息，假设是UTC时间
        dt = dt.replace(tzinfo=timezone.utc)
    
    # 转换为北京时间
    beijing_dt = dt.astimezone(BEIJING_TZ)
    return beijing_dt.strftime(format_str)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:////Users/bingo/PycharmProjects/bingovisualization/data/db/trading_system.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# 初始化数据库扩展
db.init_app(app)

# 在应用上下文中初始化数据库
with app.app_context():
    try:
        db.create_all()
        print("✅ 数据库初始化完成")
    except Exception as e:
        print(f"⚠️  数据库初始化警告: {e}")

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# 管理员权限检查装饰器
def admin_required(f):
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin:
            return jsonify({'success': False, 'message': '需要管理员权限'}), 403
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        user = data_service.get_user_by_username(username)
        if user and user.check_password(password):
            login_user(user)
            data_service.update_user_last_login(user.id)
            
            # 记录登录日志
            try:
                data_service.log_system_event(
                    'AUTH', 'INFO', f'用户 {username} 登录成功',
                    user_id=user.id,
                    ip_address=request.remote_addr
                )
            except Exception as log_error:
                print(f"⚠️  登录日志记录失败: {log_error}")
                # 日志记录失败不影响主要功能
            
            return jsonify({'success': True, 'redirect': url_for('dashboard')})
        else:
            return jsonify({'success': False, 'message': '用户名或密码错误'})
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    # 记录登出日志
    try:
        data_service.log_system_event(
            'AUTH', 'INFO', f'用户 {current_user.username} 登出',
            user_id=current_user.id,
            ip_address=request.remote_addr
        )
    except Exception as log_error:
        print(f"⚠️  登出日志记录失败: {log_error}")
        # 日志记录失败不影响主要功能
    
    logout_user()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html')

@app.route('/assets')
@login_required
def assets():
    """资产信息页面"""
    # 管理员不能访问交易页面
    if current_user.is_admin:
        return redirect(url_for('dashboard'))
    return render_template('assets.html')

@app.route('/positions')
@login_required
def positions():
    """仓位信息页面"""
    # 管理员不能访问交易页面
    if current_user.is_admin:
        return redirect(url_for('dashboard'))
    return render_template('positions.html')

@app.route('/quantitative')
@login_required
def quantitative():
    """量化信息页面"""
    # 管理员不能访问交易页面
    if current_user.is_admin:
        return redirect(url_for('dashboard'))
    return render_template('quantitative.html')

@app.route('/grid-strategy')
@login_required
def grid_strategy():
    """网格策略页面"""
    if current_user.is_admin:
        return redirect(url_for('dashboard'))
    return render_template('grid_strategy.html')

@app.route('/api/account-info')
@login_required
def get_account_info():
    user = current_user
    api_info = user.get_api_info()
    
    # 获取用户统计数据
    try:
        statistics = data_service.get_user_statistics(user.id)
    except Exception as e:
        print(f"⚠️  获取用户统计数据失败: {e}")
        statistics = {}  # 使用空统计数据，不影响主要功能
    
    return jsonify({
        'username': user.username,
        'apiInfo': api_info,
        'createdAt': user.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        'lastLogin': user.last_login.strftime('%Y-%m-%d %H:%M:%S') if user.last_login else '从未登录',
        'statistics': statistics
    })

@app.route('/api/assets-data')
@login_required
def get_assets_data():
    """获取真实或模拟的资产数据"""
    start_time = time.time()
    
    try:
        if OKX_AVAILABLE:
            # 获取用户的API信息
            user = current_user
            api_info = user.get_api_info()
            
            # 创建OKX API客户端
            okx = OKXAPI(
                api_key=api_info['apiKey'],
                secret_key=api_info['secretKey'],
                passphrase=api_info.get('passphrase', ''),
                sandbox=False
            )
            
            # 获取真实账户余额、风险状态、配置信息和持仓信息
            balance_response = okx.get_account_balance()
            risk_response = okx.get_account_risk_state()
            config_response = okx.get_account_config()
            positions_response = okx.get_account_positions()
            
            if 'error' in balance_response:
                # API调用失败，记录错误日志
                try:
                    data_service.log_api_call(
                        user_id=user.id,
                        endpoint='/api/v5/account/balance',
                        method='GET',
                        status_code=500,
                        error_message=balance_response['error'],
                        ip_address=request.remote_addr
                    )
                except Exception as log_error:
                    print(f"⚠️  错误日志记录失败: {log_error}")
                    # 日志记录失败不影响主要功能
                
                # 返回错误信息
                return jsonify({
                    'success': False,
                    'error': balance_response['error'],
                    'message': '获取真实数据失败，请检查API配置'
                })
            
            # 格式化OKX数据
            formatted_data = format_okx_balance_data(balance_response, risk_response, config_response, positions_response)
            
            if 'error' in formatted_data:
                try:
                    data_service.log_api_call(
                        user_id=user.id,
                        endpoint='/api/v5/account/balance',
                        method='GET',
                        status_code=500,
                        error_message=formatted_data['error'],
                        ip_address=request.remote_addr
                    )
                except Exception as log_error:
                    print(f"⚠️  格式化错误日志记录失败: {log_error}")
                    # 日志记录失败不影响主要功能
                
                return jsonify({
                    'success': False,
                    'error': formatted_data['error'],
                    'message': '数据格式化失败'
                })
            
            # 记录成功的API调用（但不存储资产数据）
            response_time = (time.time() - start_time) * 1000
            try:
                data_service.log_api_call(
                    user_id=user.id,
                    endpoint='/api/v5/account/balance',
                    method='GET',
                    status_code=200,
                    response_time=response_time,
                    response_data={'status': 'success', 'data_source': 'OKX API'},
                    ip_address=request.remote_addr
                )
            except Exception as log_error:
                print(f"⚠️  日志记录失败: {log_error}")
                # 日志记录失败不影响主要功能
            
            return jsonify({
                'success': True,
                'data': formatted_data,
                'source': 'OKX API',
                'timestamp': format_beijing_time(),
                'note': '数据直接从OKX API获取，未存储到数据库'
            })
            
        else:
            # 使用模拟数据
            mock_data = generate_mock_assets_data()
            
            return jsonify({
                'success': True,
                'data': mock_data,
                'source': '模拟数据',
                'timestamp': format_beijing_time(),
                'note': '使用模拟数据，OKX API不可用'
            })
            
    except Exception as e:
        # 记录错误日志
        try:
            data_service.log_system_event(
                'API', 'ERROR', f'获取资产数据失败: {str(e)}',
                user_id=current_user.id if current_user.is_authenticated else None,
                ip_address=request.remote_addr
            )
        except Exception as log_error:
            print(f"⚠️  系统事件日志记录失败: {log_error}")
            # 日志记录失败不影响主要功能
        
        return jsonify({
            'success': False,
            'error': str(e),
            'message': '获取资产数据时发生错误'
        })

@app.route('/api/positions-data')
@login_required
def get_positions_data():
    """获取持仓数据 - 直接从OKX API获取，不存储"""
    try:
        if OKX_AVAILABLE:
            user = current_user
            api_info = user.get_api_info()
            
            okx = OKXAPI(
                api_key=api_info['apiKey'],
                secret_key=api_info['secretKey'],
                passphrase=api_info.get('passphrase', ''),
                sandbox=False
            )
            
            # 获取持仓数据
            positions_response = okx.get_account_positions()
            
            if 'error' in positions_response:
                return jsonify({
                    'success': False,
                    'error': positions_response['error'],
                    'message': '获取持仓数据失败'
                })
            
            # 格式化持仓数据
            formatted_positions = format_positions_data(positions_response)
            
            # 记录API调用（但不存储数据）
            try:
                data_service.log_api_call(
                    user_id=user.id,
                    endpoint='/api/v5/account/positions',
                    method='GET',
                    status_code=200,
                    response_data={'status': 'success', 'data_source': 'OKX API'},
                    ip_address=request.remote_addr
                )
            except Exception as log_error:
                print(f"⚠️  持仓数据日志记录失败: {log_error}")
                # 日志记录失败不影响主要功能
            
            return jsonify({
                'success': True,
                'data': formatted_positions,
                'source': 'OKX API',
                'timestamp': format_beijing_time(),
                'note': '数据直接从OKX API获取，未存储到数据库'
            })
        else:
            # 返回模拟数据
            mock_positions = generate_mock_positions_data()
            return jsonify({
                'success': True,
                'data': mock_positions,
                'source': '模拟数据',
                'timestamp': format_beijing_time(),
                'note': '使用模拟数据，OKX API不可用'
            })
            
    except Exception as e:
        try:
            data_service.log_system_event(
                'API', 'ERROR', f'获取持仓数据失败: {str(e)}',
                user_id=current_user.id,
                ip_address=request.remote_addr
            )
        except Exception as log_error:
            print(f"⚠️  持仓数据系统事件日志记录失败: {log_error}")
            # 日志记录失败不影响主要功能
        
        return jsonify({
            'success': False,
            'error': str(e),
            'message': '获取持仓数据时发生错误'
        })

@app.route('/api/trades-data')
@login_required
def get_trades_data():
    """获取交易历史数据"""
    try:
        if OKX_AVAILABLE:
            user = current_user
            api_info = user.get_api_info()
            
            okx = OKXAPI(
                api_key=api_info['apiKey'],
                secret_key=api_info['secretKey'],
                passphrase=api_info.get('passphrase', ''),
                sandbox=False
            )
            
            # 获取交易历史
            trades_response = okx.get_account_trades(limit=100)
            
            if 'error' in trades_response:
                return jsonify({
                    'success': False,
                    'error': trades_response['error'],
                    'message': '获取交易历史失败'
                })
            
            # 格式化交易数据
            formatted_trades = format_trades_data(trades_response)
            
            # 记录API调用（但不存储数据）
            try:
                data_service.log_api_call(
                    user_id=user.id,
                    endpoint='/api/v5/account/trades',
                    method='GET',
                    status_code=200,
                    response_data={'status': 'success', 'data_source': 'OKX API'},
                    ip_address=request.remote_addr
                )
            except Exception as log_error:
                print(f"⚠️  交易数据日志记录失败: {log_error}")
                # 日志记录失败不影响主要功能
            
            return jsonify({
                'success': True,
                'data': formatted_trades,
                'source': 'OKX API',
                'timestamp': format_beijing_time(),
                'note': '数据直接从OKX API获取，未存储到数据库'
            })
        else:
            # 返回模拟数据
            mock_trades = generate_mock_trades_data()
            return jsonify({
                'success': True,
                'data': mock_trades,
                'source': '模拟数据',
                'timestamp': format_beijing_time(),
                'note': '使用模拟数据，OKX API不可用'
            })
            
    except Exception as e:
        try:
            data_service.log_system_event(
                'API', 'ERROR', f'获取交易历史失败: {str(e)}',
                user_id=current_user.id,
                ip_address=request.remote_addr
            )
        except Exception as log_error:
            print(f"⚠️  交易数据系统事件日志记录失败: {log_error}")
            # 日志记录失败不影响主要功能
        
        return jsonify({
            'success': False,
            'error': str(e),
            'message': '获取交易历史时发生错误'
        })

# ==================== 仓位信息管理 ====================

@app.route('/api/positions', methods=['GET'])
@login_required
def get_position_info_data():
    """获取仓位信息数据"""
    try:
        # 从数据库获取仓位信息
        positions = data_service.get_position_info(current_user.id)
        
        if positions:
            return jsonify({
                'success': True,
                'data': positions,
                'source': '数据库',
                'timestamp': format_beijing_time(),
                'note': '从数据库获取的仓位信息'
            })
        else:
            # 如果没有数据，返回空列表
            return jsonify({
                'success': True,
                'data': [],
                'source': '数据库',
                'timestamp': format_beijing_time(),
                'note': '暂无仓位信息'
            })
            
    except Exception as e:
        try:
            data_service.log_system_event(
                'API', 'ERROR', f'获取仓位信息失败: {str(e)}',
                user_id=current_user.id,
                ip_address=request.remote_addr
            )
        except Exception as log_error:
            print(f"⚠️  仓位信息系统事件日志记录失败: {log_error}")
        
        return jsonify({
            'success': False,
            'error': str(e),
            'message': '获取仓位信息时发生错误'
        })

@app.route('/api/positions/update', methods=['POST'])
@login_required
def update_positions():
    """更新仓位信息"""
    try:
        from position_manager import update_user_positions
        
        # 更新用户的仓位信息
        success = update_user_positions(current_user.id)
        
        if success:
            # 获取更新后的数据
            positions = data_service.get_position_info(current_user.id)
            summary = data_service.get_position_summary(current_user.id)
            
            try:
                data_service.log_system_event(
                    'POSITION', 'INFO', f'用户 {current_user.username} 更新仓位信息成功',
                    user_id=current_user.id,
                    ip_address=request.remote_addr
                )
            except Exception as log_error:
                print(f"⚠️  仓位更新系统事件日志记录失败: {log_error}")
            
            return jsonify({
                'success': True,
                'message': '仓位信息更新成功',
                'data': positions,
                'summary': summary,
                'timestamp': datetime.utcnow().isoformat()
            })
        else:
            try:
                data_service.log_system_event(
                    'POSITION', 'ERROR', f'用户 {current_user.username} 更新仓位信息失败',
                    user_id=current_user.id,
                    ip_address=request.remote_addr
                )
            except Exception as log_error:
                print(f"⚠️  仓位更新失败系统事件日志记录失败: {log_error}")
            
            return jsonify({
                'success': False,
                'message': '仓位信息更新失败，请检查API配置'
            })
            
    except Exception as e:
        try:
            data_service.log_system_event(
                'POSITION', 'ERROR', f'更新仓位信息异常: {str(e)}',
                user_id=current_user.id,
                ip_address=request.remote_addr
            )
        except Exception as log_error:
            print(f"⚠️  仓位更新异常系统事件日志记录失败: {log_error}")
        
        return jsonify({
            'success': False,
            'error': str(e),
            'message': '更新仓位信息时发生错误'
        })

@app.route('/api/positions/summary', methods=['GET'])
@login_required
def get_positions_summary():
    """获取仓位摘要信息"""
    try:
        summary = data_service.get_position_summary(current_user.id)
        
        return jsonify({
            'success': True,
            'data': summary,
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        try:
            data_service.log_system_event(
                'API', 'ERROR', f'获取仓位摘要失败: {str(e)}',
                user_id=current_user.id,
                ip_address=request.remote_addr
            )
        except Exception as log_error:
            print(f"⚠️  仓位摘要系统事件日志记录失败: {log_error}")
        
        return jsonify({
            'success': False,
            'error': str(e),
            'message': '获取仓位摘要时发生错误'
        })

# ==================== 网格策略管理 ====================

@app.route('/api/grid-strategies', methods=['GET'])
@login_required
def get_grid_strategies():
    """获取网格策略列表"""
    try:
        # 先更新策略数据，确保显示最新信息
        data_service.update_grid_strategy_data(current_user.id)
        
        strategies = data_service.get_grid_strategies(current_user.id)
        
        return jsonify({
            'success': True,
            'data': strategies,
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        try:
            data_service.log_system_event(
                'API', 'ERROR', f'获取网格策略失败: {str(e)}',
                user_id=current_user.id,
                ip_address=request.remote_addr
            )
        except Exception as log_error:
            print(f"⚠️  网格策略系统事件日志记录失败: {log_error}")
        
        return jsonify({
            'success': False,
            'error': str(e),
            'message': '获取网格策略时发生错误'
        })

@app.route('/api/grid-strategies', methods=['POST'])
@login_required
def create_grid_strategy():
    """创建网格策略"""
    try:
        data = request.get_json()
        
        symbol = data.get('symbol')
        side = data.get('side')
        grid_percentage = data.get('grid_percentage', 0.1)
        margin_mode = data.get('margin_mode', 'cross')
        leverage = data.get('leverage', '10')
        
        if not symbol or not side:
            return jsonify({
                'success': False,
                'message': '币种和方向不能为空'
            })
        
        strategy, message = data_service.create_grid_strategy(
            current_user.id, symbol, side, grid_percentage, margin_mode, leverage
        )
        
        if strategy:
            try:
                data_service.log_system_event(
                    'GRID_STRATEGY', 'INFO', f'用户 {current_user.username} 创建网格策略: {symbol} {side}',
                    user_id=current_user.id,
                    ip_address=request.remote_addr
                )
            except Exception as log_error:
                print(f"⚠️  网格策略创建系统事件日志记录失败: {log_error}")
            
            return jsonify({
                'success': True,
                'message': message,
                'data': {
                    'id': strategy.id,
                    'symbol': strategy.symbol,
                    'side': strategy.side
                }
            })
        else:
            return jsonify({
                'success': False,
                'message': message
            })
            
    except Exception as e:
        try:
            data_service.log_system_event(
                'GRID_STRATEGY', 'ERROR', f'创建网格策略异常: {str(e)}',
                user_id=current_user.id,
                ip_address=request.remote_addr
            )
        except Exception as log_error:
            print(f"⚠️  网格策略创建异常系统事件日志记录失败: {log_error}")
        
        return jsonify({
            'success': False,
            'error': str(e),
            'message': '创建网格策略时发生错误'
        })

@app.route('/api/grid-strategies/<int:strategy_id>', methods=['PUT'])
@login_required
def update_grid_strategy(strategy_id):
    """更新网格策略"""
    try:
        data = request.get_json()
        
        success, message = data_service.update_grid_strategy(strategy_id, current_user.id, **data)
        
        if success:
            try:
                data_service.log_system_event(
                    'GRID_STRATEGY', 'INFO', f'用户 {current_user.username} 更新网格策略: {strategy_id}',
                    user_id=current_user.id,
                    ip_address=request.remote_addr
                )
            except Exception as log_error:
                print(f"⚠️  网格策略更新系统事件日志记录失败: {log_error}")
            
            return jsonify({
                'success': True,
                'message': message
            })
        else:
            return jsonify({
                'success': False,
                'message': message
            })
            
    except Exception as e:
        try:
            data_service.log_system_event(
                'GRID_STRATEGY', 'ERROR', f'更新网格策略异常: {str(e)}',
                user_id=current_user.id,
                ip_address=request.remote_addr
            )
        except Exception as log_error:
            print(f"⚠️  网格策略更新异常系统事件日志记录失败: {log_error}")
        
        return jsonify({
            'success': False,
            'error': str(e),
            'message': '更新网格策略时发生错误'
        })

@app.route('/api/grid-strategies/<int:strategy_id>', methods=['DELETE'])
@login_required
def delete_grid_strategy(strategy_id):
    """删除网格策略"""
    try:
        success, message = data_service.delete_grid_strategy(strategy_id, current_user.id)
        
        if success:
            try:
                data_service.log_system_event(
                    'GRID_STRATEGY', 'INFO', f'用户 {current_user.username} 删除网格策略: {strategy_id}',
                    user_id=current_user.id,
                    ip_address=request.remote_addr
                )
            except Exception as log_error:
                print(f"⚠️  网格策略删除系统事件日志记录失败: {log_error}")
            
            return jsonify({
                'success': True,
                'message': message
            })
        else:
            return jsonify({
                'success': False,
                'message': message
            })
            
    except Exception as e:
        try:
            data_service.log_system_event(
                'GRID_STRATEGY', 'ERROR', f'删除网格策略异常: {str(e)}',
                user_id=current_user.id,
                ip_address=request.remote_addr
            )
        except Exception as log_error:
            print(f"⚠️  网格策略删除异常系统事件日志记录失败: {log_error}")
        
        return jsonify({
            'success': False,
            'error': str(e),
            'message': '删除网格策略时发生错误'
        })

@app.route('/api/grid-strategies/execute', methods=['POST'])
@login_required
def execute_grid_strategy():
    """执行网格策略"""
    try:
        from grid_strategy_manager import execute_grid_strategy_for_user
        
        # 执行用户的网格策略
        success = execute_grid_strategy_for_user(current_user.id)
        
        if success:
            # 获取更新后的策略和操作记录
            strategies = data_service.get_grid_strategies(current_user.id)
            operations = data_service.get_grid_operations(current_user.id, limit=20)
            summary = data_service.get_grid_strategy_summary(current_user.id)
            
            try:
                data_service.log_system_event(
                    'GRID_STRATEGY', 'INFO', f'用户 {current_user.username} 执行网格策略成功',
                    user_id=current_user.id,
                    ip_address=request.remote_addr
                )
            except Exception as log_error:
                print(f"⚠️  网格策略执行系统事件日志记录失败: {log_error}")
            
            return jsonify({
                'success': True,
                'message': '网格策略执行完成',
                'data': {
                    'strategies': strategies,
                    'operations': operations,
                    'summary': summary
                },
                'timestamp': datetime.utcnow().isoformat()
            })
        else:
            try:
                data_service.log_system_event(
                    'GRID_STRATEGY', 'ERROR', f'用户 {current_user.username} 执行网格策略失败',
                    user_id=current_user.id,
                    ip_address=request.remote_addr
                )
            except Exception as log_error:
                print(f"⚠️  网格策略执行失败系统事件日志记录失败: {log_error}")
            
            return jsonify({
                'success': False,
                'message': '网格策略执行失败，请检查API配置'
            })
            
    except Exception as e:
        try:
            data_service.log_system_event(
                'GRID_STRATEGY', 'ERROR', f'执行网格策略异常: {str(e)}',
                user_id=current_user.id,
                ip_address=request.remote_addr
            )
        except Exception as log_error:
            print(f"⚠️  网格策略执行异常系统事件日志记录失败: {log_error}")
        
        return jsonify({
            'success': False,
            'error': str(e),
            'message': '执行网格策略时发生错误'
        })

@app.route('/api/grid-operations', methods=['GET'])
@login_required
def get_grid_operations():
    """获取网格操作记录"""
    try:
        strategy_id = request.args.get('strategy_id', type=int)
        limit = request.args.get('limit', 100, type=int)
        
        operations = data_service.get_grid_operations(current_user.id, strategy_id, limit)
        
        return jsonify({
            'success': True,
            'data': operations,
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        try:
            data_service.log_system_event(
                'API', 'ERROR', f'获取网格操作记录失败: {str(e)}',
                user_id=current_user.id,
                ip_address=request.remote_addr
            )
        except Exception as log_error:
            print(f"⚠️  网格操作记录系统事件日志记录失败: {log_error}")
        
        return jsonify({
            'success': False,
            'error': str(e),
            'message': '获取网格操作记录时发生错误'
        })

@app.route('/api/grid-strategies/summary', methods=['GET'])
@login_required
def get_grid_strategy_summary():
    """获取网格策略摘要"""
    try:
        summary = data_service.get_grid_strategy_summary(current_user.id)
        
        return jsonify({
            'success': True,
            'data': summary,
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        try:
            data_service.log_system_event(
                'API', 'ERROR', f'获取网格策略摘要失败: {str(e)}',
                user_id=current_user.id,
                ip_address=request.remote_addr
            )
        except Exception as log_error:
            print(f"⚠️  网格策略摘要系统事件日志记录失败: {log_error}")
        
        return jsonify({
            'success': False,
            'error': str(e),
            'message': '获取网格策略摘要时发生错误'
        })

@app.route('/api/grid-strategies/position-symbols', methods=['GET'])
@login_required
def get_position_symbols():
    """获取仓位信息中的币种列表"""
    try:
        positions = data_service.get_position_info(current_user.id)
        
        # 提取币种列表，去重并排序
        symbols = list(set([pos['symbol'] for pos in positions]))
        symbols.sort()
        
        # 为每个币种添加基本信息
        symbol_info = []
        for symbol in symbols:
            # 找到该币种的持仓信息
            symbol_positions = [pos for pos in positions if pos['symbol'] == symbol]
            if symbol_positions:
                # 取第一个持仓的基本信息
                pos = symbol_positions[0]
                symbol_info.append({
                    'symbol': symbol,
                    'side': pos['side'],
                    'position_usdt': pos['position_usdt'],
                    'position_10_1_usdt': pos['position_10_1_usdt'],
                    'roi': pos['roi'],
                    'roi_rank': pos['roi_rank']
                })
        
        return jsonify({
            'success': True,
            'data': symbol_info,
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        try:
            data_service.log_system_event(
                'API', 'ERROR', f'获取仓位币种列表失败: {str(e)}',
                user_id=current_user.id,
                ip_address=request.remote_addr
            )
        except Exception as log_error:
            print(f"⚠️  仓位币种列表系统事件日志记录失败: {log_error}")
        
        return jsonify({
            'success': False,
            'error': str(e),
            'message': '获取仓位币种列表时发生错误'
        })

@app.route('/api/grid-strategies/start-loop', methods=['POST'])
@login_required
def start_grid_loop():
    """启动网格策略循环执行"""
    try:
        data = request.get_json()
        interval = data.get('interval', 60)  # 默认60秒间隔
        
        # 验证间隔范围
        if interval < 5 or interval > 300:
            return jsonify({
                'success': False,
                'message': '执行间隔必须在5-300秒之间'
            })
        
        # 启动后台循环执行
        from grid_loop_manager import grid_loop_manager
        success, message = grid_loop_manager.start_loop(current_user.id, interval)
        
        if success:
            try:
                data_service.log_system_event(
                    'GRID_STRATEGY', 'INFO', f'用户 {current_user.username} 启动网格策略循环执行，间隔: {interval}秒',
                    user_id=current_user.id,
                    ip_address=request.remote_addr
                )
            except Exception as log_error:
                print(f"⚠️  网格策略循环启动系统事件日志记录失败: {log_error}")
            
            return jsonify({
                'success': True,
                'message': message,
                'interval': interval,
                'timestamp': datetime.utcnow().isoformat()
            })
        else:
            return jsonify({
                'success': False,
                'message': message
            })
        
    except Exception as e:
        try:
            data_service.log_system_event(
                'GRID_STRATEGY', 'ERROR', f'启动网格策略循环执行失败: {str(e)}',
                user_id=current_user.id,
                ip_address=request.remote_addr
            )
        except Exception as log_error:
            print(f"⚠️  网格策略循环启动异常系统事件日志记录失败: {log_error}")
        
        return jsonify({
            'success': False,
            'error': str(e),
            'message': '启动网格策略循环执行时发生错误'
        })

@app.route('/api/grid-strategies/stop-loop', methods=['POST'])
@login_required
def stop_grid_loop():
    """停止网格策略循环执行"""
    try:
        # 停止后台循环执行
        from grid_loop_manager import grid_loop_manager
        success, message = grid_loop_manager.stop_loop(current_user.id)
        
        if success:
            try:
                data_service.log_system_event(
                    'GRID_STRATEGY', 'INFO', f'用户 {current_user.username} 停止网格策略循环执行',
                    user_id=current_user.id,
                    ip_address=request.remote_addr
                )
            except Exception as log_error:
                print(f"⚠️  网格策略循环停止系统事件日志记录失败: {log_error}")
            
            return jsonify({
                'success': True,
                'message': message,
                'timestamp': datetime.utcnow().isoformat()
            })
        else:
            return jsonify({
                'success': False,
                'message': message
            })
        
    except Exception as e:
        try:
            data_service.log_system_event(
                'GRID_STRATEGY', 'ERROR', f'停止网格策略循环执行失败: {str(e)}',
                user_id=current_user.id,
                ip_address=request.remote_addr
            )
        except Exception as log_error:
            print(f"⚠️  网格策略循环停止异常系统事件日志记录失败: {log_error}")
        
        return jsonify({
            'success': False,
            'error': str(e),
            'message': '停止网格策略循环执行时发生错误'
        })

@app.route('/api/grid-strategies/loop-status', methods=['GET'])
@login_required
def get_grid_loop_status():
    """获取网格策略循环执行状态"""
    try:
        from grid_loop_manager import grid_loop_manager
        status = grid_loop_manager.get_loop_status(current_user.id)
        
        return jsonify({
            'success': True,
            'data': status,
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        try:
            data_service.log_system_event(
                'API', 'ERROR', f'获取网格策略循环状态失败: {str(e)}',
                user_id=current_user.id,
                ip_address=request.remote_addr
            )
        except Exception as log_error:
            print(f"⚠️  网格策略循环状态系统事件日志记录失败: {log_error}")
        
        return jsonify({
            'success': False,
            'error': str(e),
            'message': '获取网格策略循环状态时发生错误'
        })

@app.route('/api/update-account', methods=['POST'])
@login_required
def update_account():
    data = request.get_json()
    user = current_user
    
    try:
        if 'apiInfo' in data:
            user.set_api_info(data['apiInfo'])
        
        if 'newPassword' in data and data['newPassword']:
            user.set_password(data['newPassword'])
        
        db.session.commit()
        
        # 记录更新日志
        try:
            data_service.log_system_event(
                'USER', 'INFO', f'用户 {user.username} 更新了账户信息',
                user_id=user.id,
                ip_address=request.remote_addr
            )
        except Exception as log_error:
            print(f"⚠️  账户更新日志记录失败: {log_error}")
            # 日志记录失败不影响主要功能
        
        return jsonify({'success': True, 'message': '账户信息更新成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'更新失败: {str(e)}'})

# 用户管理API
@app.route('/api/users')
@admin_required
def get_users():
    """获取所有用户列表（管理员功能）"""
    try:
        users = User.query.all()
        user_list = []
        for user in users:
            user_list.append({
                'id': user.id,
                'username': user.username,
                'api_name': user.api_name,
                'created_at': user.created_at.isoformat() if user.created_at else None,
                'last_login': user.last_login.isoformat() if user.last_login else None
            })
        
        return jsonify({
            'success': True,
            'users': user_list
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取用户列表失败: {str(e)}'
        })

@app.route('/api/user', methods=['POST'])
@admin_required
def create_user():
    """创建新用户（管理员功能）"""
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        api_info = data.get('apiInfo')
        
        if not all([username, password, api_info]):
            return jsonify({'success': False, 'message': '请填写所有字段'})
        
        # 检查用户名是否已存在
        if User.query.filter_by(username=username).first():
            return jsonify({'success': False, 'message': '用户名已存在'})
        
        # 使用数据服务创建用户
        user = data_service.create_user(username, password, api_info)
        
        return jsonify({
            'success': True,
            'message': '用户创建成功',
            'user_id': user.id
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'创建用户失败: {str(e)}'
        })

@app.route('/api/user/<int:user_id>', methods=['GET'])
@admin_required
def get_user(user_id):
    """获取指定用户信息（管理员功能）"""
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'success': False, 'message': '用户不存在'})
        
        return jsonify({
            'success': True,
            'user': {
                'id': user.id,
                'username': user.username,
                'api_key': user.api_key,
                'secret_key': user.secret_key,
                'passphrase': user.passphrase,
                'api_name': user.api_name,
                'ip_address': user.ip_address,
                'permissions': user.permissions
            }
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取用户信息失败: {str(e)}'
        })

@app.route('/api/user/<int:user_id>', methods=['PUT'])
@admin_required
def update_user(user_id):
    """更新指定用户信息（管理员功能）"""
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'success': False, 'message': '用户不存在'})
        
        data = request.get_json()
        
        if 'username' in data and data['username'] != user.username:
            # 检查新用户名是否已存在
            if User.query.filter_by(username=data['username']).first():
                return jsonify({'success': False, 'message': '用户名已存在'})
            user.username = data['username']
        
        if 'password' in data and data['password']:
            user.set_password(data['password'])
        
        if 'apiInfo' in data:
            user.set_api_info(data['apiInfo'])
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '用户更新成功'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'更新用户失败: {str(e)}'
        })

@app.route('/api/user/<int:user_id>', methods=['DELETE'])
@admin_required
def delete_user(user_id):
    """删除指定用户（管理员功能）"""
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'success': False, 'message': '用户不存在'})
        
        # 不能删除自己
        if user.id == current_user.id:
            return jsonify({'success': False, 'message': '不能删除自己的账户'})
        
        username = user.username
        db.session.delete(user)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'用户 {username} 删除成功'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'删除用户失败: {str(e)}'
        })

# 修改密码功能
@app.route('/api/change-password', methods=['POST'])
@login_required
def change_password():
    """修改当前用户密码"""
    try:
        data = request.get_json()
        current_password = data.get('currentPassword')
        new_password = data.get('newPassword')
        
        if not all([current_password, new_password]):
            return jsonify({'success': False, 'message': '请填写所有字段'})
        
        # 验证当前密码
        if not current_user.check_password(current_password):
            return jsonify({'success': False, 'message': '当前密码错误'})
        
        # 设置新密码
        current_user.set_password(new_password)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '密码修改成功'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'修改密码失败: {str(e)}'
        })

@app.route('/setup', methods=['GET', 'POST'])
def setup():
    if User.query.first():
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        api_info = data.get('apiInfo')
        
        if not all([username, password, api_info]):
            return jsonify({'success': False, 'message': '请填写所有字段'})
        
        try:
            # 使用数据服务创建用户
            user = data_service.create_user(username, password, api_info)
            
            return jsonify({
                'success': True, 
                'message': '初始账户创建成功', 
                'redirect': url_for('login')
            })
        except Exception as e:
            return jsonify({
                'success': False, 
                'message': f'创建账户失败: {str(e)}'
            })
    
    return render_template('setup.html')

@app.route('/debug')
def debug():
    """调试页面"""
    return render_template('debug.html')

# 数据格式化函数
def format_positions_data(api_response):
    """格式化持仓数据"""
    try:
        if 'code' in api_response and api_response['code'] != '0':
            return []
        
        data = api_response.get('data', [])
        formatted = []
        
        for pos in data:
            # 只处理有持仓的仓位
            pos_str = pos.get('pos', '0')
            if not pos_str or pos_str == '':
                continue
            pos_size = float(pos_str)
            if pos_size == 0:
                continue
                
            # 计算持仓价值（USDT）
            avg_price_str = pos.get('avgPx', '0')
            avg_price = float(avg_price_str) if avg_price_str and avg_price_str != '' else 0
            position_value = avg_price * pos_size
            
            # 计算收益率
            upl_str = pos.get('upl', '0')
            unrealized_pnl = float(upl_str) if upl_str and upl_str != '' else 0
            roi = (unrealized_pnl / position_value * 100) if position_value > 0 else 0
            
            # 安全处理其他数值字段
            mark_price_str = pos.get('markPx', '0')
            mark_price = float(mark_price_str) if mark_price_str and mark_price_str != '' else 0
            
            margin_str = pos.get('margin', '0')
            margin = float(margin_str) if margin_str and margin_str != '' else 0
            
            liq_px_str = pos.get('liqPx', '0')
            liquidation_price = float(liq_px_str) if liq_px_str and liq_px_str != '' else 0
            
            formatted.append({
                'symbol': pos.get('instId', ''),
                'instrument_type': pos.get('instType', 'SWAP'),
                'side': 'long' if pos.get('posSide') == 'long' else 'short',
                'size': str(pos_size),
                'avg_price': str(avg_price),
                'mark_price': str(mark_price),
                'unrealized_pnl': str(unrealized_pnl),
                'margin': str(margin),
                'leverage': pos.get('lever', '1'),
                'liquidation_price': str(liquidation_price),
                'position_value': str(position_value),
                'roi': str(roi)
            })
        
        # 按收益率排序（从高到低）
        formatted.sort(key=lambda x: float(x['roi']), reverse=True)
        
        return formatted
    except Exception as e:
        print(f"格式化持仓数据失败: {e}")
        return []

def format_trades_data(api_response):
    """格式化交易数据"""
    try:
        if 'code' in api_response and api_response['code'] != '0':
            return []
        
        data = api_response.get('data', [])
        formatted = []
        
        for trade in data:
            formatted.append({
                'trade_id': trade.get('tradeId', ''),
                'order_id': trade.get('ordId', ''),
                'symbol': trade.get('instId', ''),
                'side': 'buy' if trade.get('side') == 'buy' else 'sell',
                'size': trade.get('sz', '0'),
                'price': trade.get('px', '0'),
                'fee': trade.get('fee', '0'),
                'fee_currency': trade.get('feeCcy', 'USDT'),
                'timestamp': trade.get('ts', '')
            })
        
        return formatted
    except Exception as e:
        print(f"格式化交易数据失败: {e}")
        return []

def generate_mock_assets_data():
    """生成模拟资产数据（备用方案）"""
    return {
        'totalBalance': 106.55,
        'totalEquity': 103.02,
        'floatingPnL': -3.53,
        'availableBalance': 0.00,
        'maintenanceMarginRate': 610.72,
        'currentLeverage': 10.03,
        'riskLevel': '低风险',
        'assets': [
            {
                'currency': 'USDT',
                'equity': 103.0152,
                'floatingPnL': -3.5271,
                'balance': 106.5423,
                'occupied': 103.2920,
                'available': 0.0000
            }
        ]
    }

def generate_mock_positions_data():
    """生成模拟持仓数据"""
    return [
        {
            'symbol': 'ALCHUSDT',
            'instrument_type': 'SWAP',
            'side': 'short',
            'size': 103.29,
            'avg_price': 0.0001,
            'mark_price': 0.0001,
            'unrealized_pnl': -3.53,
            'margin': 103.29,
            'leverage': 10.03,
            'liquidation_price': 0.0002
        }
    ]

def generate_mock_trades_data():
    """生成模拟交易数据"""
    return [
        {
            'trade_id': 'mock_trade_001',
            'order_id': 'mock_order_001',
            'symbol': 'ALCHUSDT',
            'side': 'sell',
            'size': 103.29,
            'price': 0.0001,
            'fee': 0.01,
            'fee_currency': 'USDT',
            'timestamp': datetime.utcnow().isoformat()
        }
    ]

# ==================== 日志清理管理 ====================

@app.route('/api/logs/statistics', methods=['GET'])
@login_required
def get_log_statistics():
    """获取日志统计信息"""
    try:
        # 管理员可以查看所有日志统计，普通用户只能查看自己的
        user_id = None if current_user.is_admin else current_user.id
        
        statistics = data_service.get_log_statistics(user_id)
        
        return jsonify({
            'success': True,
            'data': statistics,
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        try:
            data_service.log_system_event(
                'API', 'ERROR', f'获取日志统计失败: {str(e)}',
                user_id=current_user.id,
                ip_address=request.remote_addr
            )
        except Exception as log_error:
            print(f"⚠️  日志统计系统事件日志记录失败: {log_error}")
        
        return jsonify({
            'success': False,
            'error': str(e),
            'message': '获取日志统计时发生错误'
        })

@app.route('/api/logs/cleanup', methods=['POST'])
@login_required
def cleanup_logs():
    """清理日志"""
    try:
        data = request.get_json()
        days = data.get('days', None)  # 清理天数
        hours = data.get('hours', None)  # 清理小时数
        log_types = data.get('log_types', None)  # 可选的日志类型过滤
        cleanup_all = data.get('cleanup_all', False)  # 是否清理所有日志
        
        # 验证参数
        if cleanup_all:
            # 如果选择清理所有日志，不需要验证时间参数
            pass
        elif days is not None:
            if not isinstance(days, int) or days < 1 or days > 365:
                return jsonify({
                    'success': False,
                    'error': '清理天数必须在1-365之间',
                    'message': '参数错误'
                })
        elif hours is not None:
            try:
                hours_float = float(hours)
                if hours_float <= 0 or hours_float > 8760:  # 最多1年
                    return jsonify({
                        'success': False,
                        'error': '清理小时数必须在0-8760之间',
                        'message': '参数错误'
                    })
            except (ValueError, TypeError):
                return jsonify({
                    'success': False,
                    'error': '清理小时数必须是有效数字',
                    'message': '参数错误'
                })
        else:
            # 默认清理7天前的日志
            days = 7
        
        # 管理员可以清理所有日志，普通用户只能清理自己的
        user_id = None if current_user.is_admin else current_user.id
        
        result = data_service.cleanup_old_logs(user_id=user_id, days=days, hours=hours, log_types=log_types, cleanup_all=cleanup_all)
        
        if result['success']:
            return jsonify({
                'success': True,
                'data': result,
                'message': f'日志清理完成，共清理 {result["total"]} 条记录',
                'timestamp': datetime.utcnow().isoformat()
            })
        else:
            return jsonify({
                'success': False,
                'error': result['error'],
                'message': '日志清理失败'
            })
        
    except Exception as e:
        try:
            data_service.log_system_event(
                'API', 'ERROR', f'日志清理失败: {str(e)}',
                user_id=current_user.id,
                ip_address=request.remote_addr
            )
        except Exception as log_error:
            print(f"⚠️  日志清理系统事件日志记录失败: {log_error}")
        
        return jsonify({
            'success': False,
            'error': str(e),
            'message': '日志清理时发生错误'
        })

# ==================== 量化信息API路由 ====================


@app.route('/api/quantitative/currencies', methods=['POST'])
@login_required
def get_currencies():
    """获取交易币种数据"""
    try:
        from quantitative_manager import get_trading_currencies
        
        success = get_trading_currencies(current_user.id)
        if success:
            # 获取保存的数据
            currency_data = data_service.get_currency_volume_data(current_user.id)
            return jsonify({
                'success': True,
                'data': currency_data,
                'timestamp': format_beijing_time()
            })
        else:
            return jsonify({
                'success': False,
                'message': '获取交易币种数据失败'
            })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'message': '获取交易币种数据时发生错误'
        })

@app.route('/api/quantitative/indicators', methods=['POST'])
@login_required
def get_indicators():
    """获取币种指标数据"""
    try:
        from quantitative_manager import get_currency_indicators
        
        success = get_currency_indicators(current_user.id)
        if success:
            # 获取保存的数据
            indicator_data = data_service.get_currency_indicator_data(current_user.id)
            return jsonify({
                'success': True,
                'data': indicator_data,
                'timestamp': format_beijing_time()
            })
        else:
            return jsonify({
                'success': False,
                'message': '获取币种指标数据失败'
            })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'message': '获取币种指标数据时发生错误'
        })

@app.route('/api/quantitative/trading', methods=['GET', 'POST'])
@login_required
def trading_currencies():
    """可交易币种管理"""
    if request.method == 'GET':
        # 获取交易币种列表
        try:
            trading_data = data_service.get_trading_currencies(current_user.id)
            return jsonify({
                'success': True,
                'data': trading_data,
                'timestamp': format_beijing_time()
            })
        except Exception as e:
            return jsonify({
                'success': False,
                'error': str(e),
                'message': '获取交易币种列表失败'
            })
    
    elif request.method == 'POST':
        # 添加交易币种
        try:
            data = request.get_json()
            symbol = data.get('symbol')
            trading_type = data.get('type')
            strategy = data.get('strategy')
            amount = data.get('amount')
            
            if not all([symbol, trading_type, strategy, amount]):
                return jsonify({
                    'success': False,
                    'message': '请填写所有必填字段'
                })
            
            success, message = data_service.add_trading_currency(
                current_user.id, symbol, trading_type, strategy, amount
            )
            
            return jsonify({
                'success': success,
                'message': message,
                'timestamp': format_beijing_time()
            })
        except Exception as e:
            return jsonify({
                'success': False,
                'error': str(e),
                'message': '添加交易币种时发生错误'
            })

@app.route('/api/quantitative/orders', methods=['GET', 'POST'])
@login_required
def quantitative_orders():
    """量化订单管理"""
    if request.method == 'GET':
        # 获取订单列表
        try:
            order_data = data_service.get_quantitative_orders(current_user.id)
            return jsonify({
                'success': True,
                'data': order_data,
                'timestamp': format_beijing_time()
            })
        except Exception as e:
            return jsonify({
                'success': False,
                'error': str(e),
                'message': '获取订单列表失败'
            })
    
    elif request.method == 'POST':
        # 执行交易订单
        try:
            from quantitative_manager import execute_trading_orders
            
            success = execute_trading_orders(current_user.id)
            if success:
                # 获取保存的订单数据
                order_data = data_service.get_quantitative_orders(current_user.id)
                return jsonify({
                    'success': True,
                    'data': order_data,
                    'timestamp': format_beijing_time()
                })
            else:
                return jsonify({
                    'success': False,
                    'message': '执行交易订单失败'
                })
        except Exception as e:
            return jsonify({
                'success': False,
                'error': str(e),
                'message': '执行交易订单时发生错误'
            })

@app.route('/api/quantitative/take-profit', methods=['GET', 'POST'])
@login_required
def take_profit_orders():
    """止盈订单管理"""
    if request.method == 'GET':
        # 获取止盈订单列表
        try:
            take_profit_data = data_service.get_take_profit_orders(current_user.id)
            return jsonify({
                'success': True,
                'data': take_profit_data,
                'timestamp': format_beijing_time()
            })
        except Exception as e:
            return jsonify({
                'success': False,
                'error': str(e),
                'message': '获取止盈订单列表失败'
            })
    
    elif request.method == 'POST':
        # 执行止盈操作
        try:
            from quantitative_manager import execute_take_profit
            
            success = execute_take_profit(current_user.id)
            if success:
                # 获取保存的止盈订单数据
                take_profit_data = data_service.get_take_profit_orders(current_user.id)
                return jsonify({
                    'success': True,
                    'data': take_profit_data,
                    'timestamp': format_beijing_time()
                })
            else:
                return jsonify({
                    'success': False,
                    'message': '执行止盈操作失败'
                })
        except Exception as e:
            return jsonify({
                'success': False,
                'error': str(e),
                'message': '执行止盈操作时发生错误'
            })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=8080)
