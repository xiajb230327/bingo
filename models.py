"""
数据库模型定义
包含所有数据表的结构和关系
"""

from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
import json

db = SQLAlchemy()

class User(UserMixin, db.Model):
    """用户表"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    
    # API信息
    api_key = db.Column(db.String(100))
    secret_key = db.Column(db.String(100))
    passphrase = db.Column(db.String(100))
    api_name = db.Column(db.String(50))
    ip_address = db.Column(db.String(45))
    permissions = db.Column(db.String(100))
    
    # 管理员标识
    is_admin = db.Column(db.Boolean, default=False)
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    def set_password(self, password):
        from werkzeug.security import generate_password_hash
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        from werkzeug.security import check_password_hash
        return check_password_hash(self.password_hash, password)
    
    def set_api_info(self, api_info):
        self.api_key = api_info['apiKey']
        self.secret_key = api_info['secretKey']
        self.passphrase = api_info['passphrase']
        self.api_name = api_info['API name']
        self.ip_address = api_info['IP']
        self.permissions = api_info['Permissions']
    
    def get_api_info(self):
        return {
            'apiKey': self.api_key,
            'secretKey': self.secret_key,
            'passphrase': self.passphrase,
            'API name': self.api_name,
            'IP': self.ip_address,
            'Permissions': self.permissions
        }
    
    def make_admin(self):
        """将用户设为管理员"""
        self.is_admin = True
    
    def remove_admin(self):
        """移除管理员权限"""
        self.is_admin = False

class Asset(db.Model):
    """资产表 - 存储账户资产信息"""
    __tablename__ = 'assets'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    currency = db.Column(db.String(10), nullable=False)  # 币种，如USDT, BTC
    balance = db.Column(db.Numeric(20, 8), default=0)  # 余额
    equity = db.Column(db.Numeric(20, 8), default=0)   # 权益
    available = db.Column(db.Numeric(20, 8), default=0) # 可用余额
    frozen = db.Column(db.Numeric(20, 8), default=0)   # 冻结余额
    floating_pnl = db.Column(db.Numeric(20, 8), default=0) # 浮动盈亏
    usd_value = db.Column(db.Numeric(20, 2), default=0)   # 美元等值
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 复合索引
    __table_args__ = (
        db.Index('idx_user_currency', 'user_id', 'currency'),
        db.Index('idx_timestamp', 'timestamp'),
    )

class Position(db.Model):
    """持仓表 - 存储交易持仓信息"""
    __tablename__ = 'positions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    symbol = db.Column(db.String(20), nullable=False)  # 交易对，如BTC-USDT
    instrument_type = db.Column(db.String(20), nullable=False)  # 合约类型：SPOT, SWAP, FUTURES
    side = db.Column(db.String(10), nullable=False)  # 方向：long, short
    size = db.Column(db.Numeric(20, 8), default=0)   # 持仓数量
    avg_price = db.Column(db.Numeric(20, 8), default=0)  # 平均开仓价格
    mark_price = db.Column(db.Numeric(20, 8), default=0)  # 标记价格
    unrealized_pnl = db.Column(db.Numeric(20, 8), default=0)  # 未实现盈亏
    margin = db.Column(db.Numeric(20, 8), default=0)  # 保证金
    leverage = db.Column(db.Numeric(10, 2), default=1)  # 杠杆倍数
    liquidation_price = db.Column(db.Numeric(20, 8), default=0)  # 强平价格
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 复合索引
    __table_args__ = (
        db.Index('idx_user_symbol', 'user_id', 'symbol'),
        db.Index('idx_timestamp', 'timestamp'),
    )

class Trade(db.Model):
    """交易记录表 - 存储所有交易历史"""
    __tablename__ = 'trades'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    trade_id = db.Column(db.String(50), unique=True, nullable=False)  # OKX交易ID
    order_id = db.Column(db.String(50), nullable=False)  # 订单ID
    symbol = db.Column(db.String(20), nullable=False)  # 交易对
    side = db.Column(db.String(10), nullable=False)  # 买卖方向：buy, sell
    size = db.Column(db.Numeric(20, 8), default=0)   # 交易数量
    price = db.Column(db.Numeric(20, 8), default=0)  # 成交价格
    fee = db.Column(db.Numeric(20, 8), default=0)    # 手续费
    fee_currency = db.Column(db.String(10), nullable=False)  # 手续费币种
    timestamp = db.Column(db.DateTime, nullable=False)  # 交易时间
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 复合索引
    __table_args__ = (
        db.Index('idx_user_symbol', 'user_id', 'symbol'),
        db.Index('idx_trade_id', 'trade_id'),
        db.Index('idx_timestamp', 'timestamp'),
    )

class Order(db.Model):
    """订单表 - 存储所有订单信息"""
    __tablename__ = 'orders'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    order_id = db.Column(db.String(50), unique=True, nullable=False)  # OKX订单ID
    client_order_id = db.Column(db.String(50), nullable=True)  # 客户端订单ID
    symbol = db.Column(db.String(20), nullable=False)  # 交易对
    side = db.Column(db.String(10), nullable=False)  # 买卖方向
    order_type = db.Column(db.String(20), nullable=False)  # 订单类型：market, limit
    size = db.Column(db.Numeric(20, 8), default=0)   # 订单数量
    price = db.Column(db.Numeric(20, 8), default=0)  # 订单价格
    filled_size = db.Column(db.Numeric(20, 8), default=0)  # 已成交数量
    avg_price = db.Column(db.Numeric(20, 8), default=0)  # 平均成交价格
    status = db.Column(db.String(20), nullable=False)  # 订单状态：pending, filled, cancelled
    timestamp = db.Column(db.DateTime, nullable=False)  # 订单时间
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 复合索引
    __table_args__ = (
        db.Index('idx_user_symbol', 'user_id', 'symbol'),
        db.Index('idx_order_id', 'order_id'),
        db.Index('idx_status', 'status'),
        db.Index('idx_timestamp', 'timestamp'),
    )

class MarketData(db.Model):
    """市场数据表 - 存储价格和行情数据"""
    __tablename__ = 'market_data'
    
    id = db.Column(db.Integer, primary_key=True)
    symbol = db.Column(db.String(20), nullable=False)  # 交易对
    price = db.Column(db.Numeric(20, 8), nullable=False)  # 当前价格
    volume_24h = db.Column(db.Numeric(20, 8), default=0)  # 24小时成交量
    change_24h = db.Column(db.Numeric(10, 4), default=0)  # 24小时涨跌幅
    high_24h = db.Column(db.Numeric(20, 8), default=0)   # 24小时最高价
    low_24h = db.Column(db.Numeric(20, 8), default=0)    # 24小时最低价
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 复合索引
    __table_args__ = (
        db.Index('idx_symbol_timestamp', 'symbol', 'timestamp'),
        db.Index('idx_timestamp', 'timestamp'),
    )

class AccountSnapshot(db.Model):
    """账户快照表 - 定期保存账户状态"""
    __tablename__ = 'account_snapshots'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    total_balance = db.Column(db.Numeric(20, 2), default=0)  # 总资产
    total_equity = db.Column(db.Numeric(20, 2), default=0)   # 总权益
    total_pnl = db.Column(db.Numeric(20, 2), default=0)      # 总盈亏
    available_balance = db.Column(db.Numeric(20, 2), default=0)  # 可用余额
    margin_ratio = db.Column(db.Numeric(10, 4), default=0)   # 保证金率
    leverage = db.Column(db.Numeric(10, 2), default=1)       # 当前杠杆
    risk_level = db.Column(db.String(20), default='低风险')   # 风险等级
    snapshot_data = db.Column(db.Text, nullable=True)        # 详细快照数据(JSON)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 复合索引
    __table_args__ = (
        db.Index('idx_user_timestamp', 'user_id', 'timestamp'),
        db.Index('idx_timestamp', 'timestamp'),
    )

class SystemLog(db.Model):
    """系统日志表 - 记录系统操作和错误"""
    __tablename__ = 'system_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # 可为空，系统级日志
    level = db.Column(db.String(20), nullable=False)  # 日志级别：INFO, WARNING, ERROR
    category = db.Column(db.String(50), nullable=False)  # 日志类别：API, TRADE, SYSTEM
    message = db.Column(db.Text, nullable=False)  # 日志消息
    details = db.Column(db.Text, nullable=True)   # 详细信息(JSON)
    ip_address = db.Column(db.String(45), nullable=True)  # IP地址
    user_agent = db.Column(db.String(200), nullable=True)  # 用户代理
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 复合索引
    __table_args__ = (
        db.Index('idx_user_timestamp', 'user_id', 'timestamp'),
        db.Index('idx_level_category', 'level', 'category'),
        db.Index('idx_timestamp', 'timestamp'),
    )

class APICallLog(db.Model):
    """API调用日志表 - 记录所有API请求"""
    __tablename__ = 'api_call_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    endpoint = db.Column(db.String(100), nullable=False)  # API端点
    method = db.Column(db.String(10), nullable=False)    # HTTP方法
    status_code = db.Column(db.Integer, nullable=False)   # 响应状态码
    response_time = db.Column(db.Float, nullable=True)    # 响应时间(毫秒)
    request_data = db.Column(db.Text, nullable=True)      # 请求数据(JSON)
    response_data = db.Column(db.Text, nullable=True)     # 响应数据(JSON)
    error_message = db.Column(db.Text, nullable=True)     # 错误信息
    ip_address = db.Column(db.String(45), nullable=True)  # IP地址
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 复合索引
    __table_args__ = (
        db.Index('idx_user_timestamp', 'user_id', 'timestamp'),
        db.Index('idx_endpoint', 'endpoint'),
        db.Index('idx_status_code', 'status_code'),
        db.Index('idx_timestamp', 'timestamp'),
    )

class PositionInfo(db.Model):
    """仓位信息表 - 存储详细的仓位分析数据"""
    __tablename__ = 'position_info'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    symbol = db.Column(db.String(20), nullable=False)  # 交易对，如BTC-USDT
    side = db.Column(db.String(10), nullable=False)    # 方向：long, short
    position_usdt = db.Column(db.Numeric(20, 2), default=0)  # 持仓价值（USDT）
    position_10_1_usdt = db.Column(db.Numeric(20, 2), default=0)  # 持仓十分之一价值
    avg_entry_price = db.Column(db.Numeric(20, 8), default=0)  # 平均开仓价
    current_price = db.Column(db.Numeric(20, 8), default=0)    # 当前价格
    loss_1_price = db.Column(db.Numeric(20, 8), default=0)    # 亏损1%价格
    profit_1_price = db.Column(db.Numeric(20, 8), default=0)  # 盈利1%价格
    unrealized_pnl = db.Column(db.Numeric(20, 8), default=0)  # 未实现盈亏
    margin_used = db.Column(db.Numeric(20, 2), default=0)     # 保证金
    leverage = db.Column(db.String(10), default="1")          # 杠杆倍数
    roi = db.Column(db.Numeric(10, 6), default=0)             # 收益率
    roi_rank = db.Column(db.Integer, default=0)               # 收益率排名
    pos_id = db.Column(db.String(50), nullable=True)          # 持仓ID
    pos_size = db.Column(db.Numeric(20, 8), default=0)        # 持仓数量
    update_time = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 复合索引
    __table_args__ = (
        db.Index('idx_user_symbol', 'user_id', 'symbol'),
        db.Index('idx_roi_rank', 'roi_rank'),
        db.Index('idx_update_time', 'update_time'),
    )

class GridStrategy(db.Model):
    """网格策略表 - 存储网格策略配置和执行记录"""
    __tablename__ = 'grid_strategies'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    symbol = db.Column(db.String(20), nullable=False)  # 交易对
    side = db.Column(db.String(10), nullable=False)    # 方向：long, short
    is_active = db.Column(db.Boolean, default=True)    # 是否激活
    grid_percentage = db.Column(db.Numeric(5, 4), default=0.1)  # 网格百分比（默认10%）
    margin_mode = db.Column(db.String(20), default="cross")  # 保证金模式
    leverage = db.Column(db.String(10), default="10")  # 杠杆倍数
    position_amount = db.Column(db.Numeric(20, 2), default=0)  # 持仓金额
    loss_1_price = db.Column(db.Numeric(20, 8), default=0)    # 亏损1%价格
    profit_1_price = db.Column(db.Numeric(20, 8), default=0)  # 盈利1%价格
    last_operation = db.Column(db.String(20), nullable=True)  # 最后操作：buy, sell
    last_operation_time = db.Column(db.DateTime, nullable=True)  # 最后操作时间
    total_operations = db.Column(db.Integer, default=0)  # 总操作次数
    total_profit = db.Column(db.Numeric(20, 8), default=0)  # 总盈利
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 复合索引
    __table_args__ = (
        db.Index('idx_user_symbol', 'user_id', 'symbol'),
        db.Index('idx_is_active', 'is_active'),
        db.Index('idx_created_at', 'created_at'),
    )

class GridOperation(db.Model):
    """网格操作记录表 - 记录每次网格操作的详细信息"""
    __tablename__ = 'grid_operations'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    strategy_id = db.Column(db.Integer, db.ForeignKey('grid_strategies.id'), nullable=False)
    symbol = db.Column(db.String(20), nullable=False)  # 交易对
    side = db.Column(db.String(10), nullable=False)    # 方向：long, short
    operation = db.Column(db.String(10), nullable=False)  # 操作：buy, sell
    order_side = db.Column(db.String(10), nullable=False)  # 订单方向
    pos_side = db.Column(db.String(10), nullable=False)  # 持仓方向
    order_size = db.Column(db.Numeric(20, 8), default=0)  # 订单数量
    usdt_amount = db.Column(db.Numeric(20, 2), default=0)  # USDT金额
    current_price = db.Column(db.Numeric(20, 8), default=0)  # 当前价格
    trigger_price = db.Column(db.Numeric(20, 8), default=0)  # 触发价格（兼容旧数据）
    loss_trigger_price = db.Column(db.Numeric(20, 8), default=0)  # 亏损触发价格
    profit_trigger_price = db.Column(db.Numeric(20, 8), default=0)  # 盈利触发价格
    order_id = db.Column(db.String(50), nullable=True)  # OKX订单ID
    status = db.Column(db.String(20), default="pending")  # 状态：pending, filled, failed
    error_message = db.Column(db.Text, nullable=True)  # 错误信息
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 复合索引
    __table_args__ = (
        db.Index('idx_user_strategy', 'user_id', 'strategy_id'),
        db.Index('idx_symbol', 'symbol'),
        db.Index('idx_created_at', 'created_at'),
        db.Index('idx_status', 'status'),
    )

# 数据库初始化函数
def init_db(app):
    """初始化数据库"""
    db.init_app(app)
    
    with app.app_context():
        # 创建所有表
        db.create_all()
        
        # 创建索引（使用IF NOT EXISTS避免重复创建）
        try:
            db.session.execute('CREATE INDEX IF NOT EXISTS idx_assets_user_currency ON assets (user_id, currency)')
            db.session.execute('CREATE INDEX IF NOT EXISTS idx_assets_timestamp ON assets (timestamp)')
            db.session.execute('CREATE INDEX IF NOT EXISTS idx_positions_user_symbol ON positions (user_id, symbol)')
            db.session.execute('CREATE INDEX IF NOT EXISTS idx_positions_timestamp ON positions (timestamp)')
            db.session.execute('CREATE INDEX IF NOT EXISTS idx_trades_user_symbol ON trades (user_id, symbol)')
            db.session.execute('CREATE INDEX IF NOT EXISTS idx_trades_timestamp ON trades (timestamp)')
            db.session.execute('CREATE INDEX IF NOT EXISTS idx_orders_user_symbol ON orders (user_id, symbol)')
            db.session.execute('CREATE INDEX IF NOT EXISTS idx_orders_timestamp ON orders (timestamp)')
            
            db.session.commit()
            print("✅ 数据库初始化完成")
        except Exception as e:
            print(f"⚠️  索引创建警告: {e}")
            db.session.rollback()
            # 即使索引创建失败，也不影响主要功能
            print("✅ 数据库初始化完成（部分索引创建失败）")

# 数据清理函数
def cleanup_old_data(days=30):
    """清理旧数据"""
    from datetime import timedelta
    
    cutoff_date = datetime.utcnow() - timedelta(days=days)
    
    # 清理旧的系统日志
    SystemLog.query.filter(SystemLog.timestamp < cutoff_date).delete()
    
    # 清理旧的API调用日志
    APICallLog.query.filter(APICallLog.timestamp < cutoff_date).delete()
    
    # 清理旧的市场数据（保留最近7天）
    market_cutoff = datetime.utcnow() - timedelta(days=7)
    MarketData.query.filter(MarketData.timestamp < market_cutoff).delete()
    
    db.session.commit()
    print(f"✅ 清理了{days}天前的旧数据")

# 数据备份函数
def backup_database(backup_path):
    """备份数据库"""
    import shutil
    import os
    
    if os.path.exists(backup_path):
        os.remove(backup_path)
    
    shutil.copy2('data/db/trading_system.db', backup_path)
    print(f"✅ 数据库已备份到: {backup_path}")

# 数据导出函数
def export_user_data(user_id, export_path):
    """导出用户数据"""
    user = User.query.get(user_id)
    if not user:
        return False
    
    export_data = {
        'user_info': {
            'username': user.username,
            'email': user.email,
            'created_at': user.created_at.isoformat(),
            'last_login': user.last_login.isoformat() if user.last_login else None
        },
        'assets': [],
        'positions': [],
        'trades': [],
        'orders': [],
        'snapshots': []
    }
    
    # 导出资产数据
    for asset in user.assets:
        export_data['assets'].append({
            'currency': asset.currency,
            'balance': float(asset.balance),
            'equity': float(asset.equity),
            'available': float(asset.available),
            'timestamp': asset.timestamp.isoformat()
        })
    
    # 导出持仓数据
    for position in user.positions:
        export_data['positions'].append({
            'symbol': position.symbol,
            'side': position.side,
            'size': float(position.size),
            'avg_price': float(position.avg_price),
            'unrealized_pnl': float(position.unrealized_pnl),
            'timestamp': position.timestamp.isoformat()
        })
    
    # 导出交易数据
    for trade in user.trades:
        export_data['trades'].append({
            'symbol': trade.symbol,
            'side': trade.side,
            'size': float(trade.size),
            'price': float(trade.price),
            'fee': float(trade.fee),
            'timestamp': trade.timestamp.isoformat()
        })
    
    # 导出订单数据
    for order in user.orders:
        export_data['orders'].append({
            'symbol': order.symbol,
            'side': order.side,
            'order_type': order.order_type,
            'size': float(order.size),
            'price': float(order.price),
            'status': order.status,
            'timestamp': order.timestamp.isoformat()
        })
    
    # 导出快照数据
    for snapshot in AccountSnapshot.query.filter_by(user_id=user_id).order_by(AccountSnapshot.timestamp.desc()).limit(100):
        export_data['snapshots'].append({
            'total_balance': float(snapshot.total_balance),
            'total_equity': float(snapshot.total_equity),
            'total_pnl': float(snapshot.total_pnl),
            'margin_ratio': float(snapshot.margin_ratio),
            'timestamp': snapshot.timestamp.isoformat()
        })
    
    # 写入文件
    with open(export_path, 'w', encoding='utf-8') as f:
        json.dump(export_data, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 用户数据已导出到: {export_path}")
    return True

# ==================== 量化信息相关模型 ====================

class CurrencyVolume(db.Model):
    """币种交易量数据表"""
    __tablename__ = 'currency_volume'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    symbol = db.Column(db.String(50), nullable=False)  # 币种符号，如 BTC-USDT-SWAP
    volume_type = db.Column(db.String(10), nullable=False)  # 榜单类型：1=持仓量, 2=波动量, 3=交易量, 123=全部
    volume_24h = db.Column(db.Float, nullable=True)  # 24小时交易量
    open_interest = db.Column(db.Float, nullable=True)  # 持仓量
    volatility = db.Column(db.Float, nullable=True)  # 波动率
    high_24h = db.Column(db.Float, nullable=True)  # 24小时最高价
    low_24h = db.Column(db.Float, nullable=True)  # 24小时最低价
    last_price = db.Column(db.Float, nullable=True)  # 最新价格
    change_24h = db.Column(db.Float, nullable=True)  # 24小时涨跌幅
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 复合索引
    __table_args__ = (
        db.Index('idx_user_symbol', 'user_id', 'symbol'),
        db.Index('idx_volume_type', 'volume_type'),
        db.Index('idx_timestamp', 'timestamp'),
        db.UniqueConstraint('user_id', 'symbol', name='uq_user_symbol'),
    )

class CurrencyIndicator(db.Model):
    """币种技术指标数据表"""
    __tablename__ = 'currency_indicators'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    symbol = db.Column(db.String(50), nullable=False)  # 币种符号
    current_price = db.Column(db.Float, nullable=False)  # 当前价格
    change_24h = db.Column(db.Float, nullable=True)  # 24小时涨跌幅
    volume_24h = db.Column(db.Float, nullable=True)  # 24小时交易量
    rsi = db.Column(db.Float, nullable=True)  # RSI指标
    macd = db.Column(db.Float, nullable=True)  # MACD指标
    bollinger_upper = db.Column(db.Float, nullable=True)  # 布林带上轨
    bollinger_middle = db.Column(db.Float, nullable=True)  # 布林带中轨
    bollinger_lower = db.Column(db.Float, nullable=True)  # 布林带下轨
    bollinger = db.Column(db.Float, nullable=True)  # 布林带位置
    ma_5 = db.Column(db.Float, nullable=True)  # 5日均线
    ma_10 = db.Column(db.Float, nullable=True)  # 10日均线
    ma_20 = db.Column(db.Float, nullable=True)  # 20日均线
    ma_50 = db.Column(db.Float, nullable=True)  # 50日均线
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 复合索引
    __table_args__ = (
        db.Index('idx_user_symbol', 'user_id', 'symbol'),
        db.Index('idx_timestamp', 'timestamp'),
        db.UniqueConstraint('user_id', 'symbol', name='uq_user_symbol_indicator'),
    )

class TradingCurrency(db.Model):
    """可交易币种表"""
    __tablename__ = 'trading_currencies'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    symbol = db.Column(db.String(50), nullable=False)  # 币种符号
    trading_type = db.Column(db.String(20), nullable=False)  # 交易类型：volume, open_interest, volatility, all
    strategy = db.Column(db.String(30), nullable=False)  # 交易策略：grid, dca, momentum, mean_reversion
    amount = db.Column(db.Float, nullable=False)  # 交易金额(USDT)
    is_active = db.Column(db.Boolean, default=True)  # 是否活跃
    last_executed = db.Column(db.DateTime, nullable=True)  # 最后执行时间
    total_executions = db.Column(db.Integer, default=0)  # 总执行次数
    total_profit = db.Column(db.Float, default=0.0)  # 总盈亏
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 复合索引
    __table_args__ = (
        db.Index('idx_user_active', 'user_id', 'is_active'),
        db.Index('idx_trading_type', 'trading_type'),
        db.Index('idx_strategy', 'strategy'),
        db.Index('idx_created_at', 'created_at'),
    )

class QuantitativeOrder(db.Model):
    """量化订单表"""
    __tablename__ = 'quantitative_orders'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    trading_currency_id = db.Column(db.Integer, db.ForeignKey('trading_currencies.id'), nullable=True)
    symbol = db.Column(db.String(50), nullable=False)  # 币种符号
    order_id = db.Column(db.String(100), nullable=True)  # OKX订单ID
    side = db.Column(db.String(10), nullable=False)  # 买卖方向：buy, sell
    order_type = db.Column(db.String(20), nullable=False)  # 订单类型：market, limit
    size = db.Column(db.Float, nullable=False)  # 订单数量
    price = db.Column(db.Float, nullable=True)  # 订单价格
    filled_size = db.Column(db.Float, default=0.0)  # 已成交数量
    filled_price = db.Column(db.Float, nullable=True)  # 成交价格
    status = db.Column(db.String(20), nullable=False)  # 订单状态：pending, filled, cancelled, failed
    strategy = db.Column(db.String(30), nullable=True)  # 策略类型
    profit_loss = db.Column(db.Float, default=0.0)  # 盈亏
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 复合索引
    __table_args__ = (
        db.Index('idx_user_symbol', 'user_id', 'symbol'),
        db.Index('idx_status', 'status'),
        db.Index('idx_created_at', 'created_at'),
        db.Index('idx_order_id', 'order_id'),
    )

class TakeProfitOrder(db.Model):
    """止盈订单表"""
    __tablename__ = 'take_profit_orders'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    symbol = db.Column(db.String(50), nullable=False)  # 币种符号
    position_size = db.Column(db.Float, nullable=False)  # 持仓数量
    avg_price = db.Column(db.Float, nullable=False)  # 平均开仓价
    current_price = db.Column(db.Float, nullable=False)  # 当前价格
    take_profit_price = db.Column(db.Float, nullable=False)  # 止盈价格
    roi = db.Column(db.Float, nullable=False)  # 收益率
    order_id = db.Column(db.String(100), nullable=True)  # OKX订单ID
    status = db.Column(db.String(20), nullable=False)  # 订单状态：pending, filled, cancelled, failed
    profit_amount = db.Column(db.Float, default=0.0)  # 盈利金额
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 复合索引
    __table_args__ = (
        db.Index('idx_user_symbol', 'user_id', 'symbol'),
        db.Index('idx_status', 'status'),
        db.Index('idx_created_at', 'created_at'),
        db.Index('idx_roi', 'roi'),
    )
