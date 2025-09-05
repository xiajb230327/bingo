"""
数据管理服务
处理所有数据的存储、查询和更新操作
"""

from models import db, User, Asset, Position, Trade, Order, MarketData, AccountSnapshot, SystemLog, APICallLog, PositionInfo, GridStrategy, GridOperation, CurrencyVolume, CurrencyIndicator, TradingCurrency, QuantitativeOrder, TakeProfitOrder
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
import logging

# 北京时间时区
BEIJING_TZ = timezone(timedelta(hours=8))

def get_beijing_time():
    """获取北京时间"""
    return datetime.now(BEIJING_TZ)

class DataService:
    """数据管理服务类"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    # ==================== 用户管理 ====================
    
    def create_user(self, username, password, api_info):
        """创建新用户"""
        try:
            user = User(username=username)
            user.set_password(password)
            user.set_api_info(api_info)
            
            db.session.add(user)
            db.session.commit()
            
            self.log_system_event('USER', 'INFO', f'用户 {username} 创建成功')
            return user
        except Exception as e:
            db.session.rollback()
            self.log_system_event('USER', 'ERROR', f'创建用户失败: {str(e)}')
            raise
    
    def get_user_by_username(self, username):
        """根据用户名获取用户"""
        return User.query.filter_by(username=username).first()
    
    def update_user_last_login(self, user_id):
        """更新用户最后登录时间"""
        try:
            user = User.query.get(user_id)
            if user:
                user.last_login = get_beijing_time()
                db.session.commit()
        except Exception as e:
            self.log_system_event('USER', 'ERROR', f'更新登录时间失败: {str(e)}')
    
    # ==================== 资产管理 ====================
    
    def save_assets_data(self, user_id, assets_data):
        """保存资产数据"""
        try:
            # 删除旧的资产数据
            Asset.query.filter_by(user_id=user_id).delete()
            
            # 保存新的资产数据
            for asset_info in assets_data:
                asset = Asset(
                    user_id=user_id,
                    currency=asset_info['currency'],
                    balance=Decimal(str(asset_info['balance'])),
                    equity=Decimal(str(asset_info['equity'])),
                    available=Decimal(str(asset_info['available'])),
                    frozen=Decimal(str(asset_info.get('frozen', 0))),
                    floating_pnl=Decimal(str(asset_info.get('floatingPnL', 0))),
                    usd_value=Decimal(str(asset_info.get('usd_value', 0))),
                    timestamp=get_beijing_time()
                )
                db.session.add(asset)
            
            db.session.commit()
            self.log_system_event('ASSET', 'INFO', f'用户 {user_id} 资产数据已更新')
            return True
        except Exception as e:
            db.session.rollback()
            self.log_system_event('ASSET', 'ERROR', f'保存资产数据失败: {str(e)}')
            return False
    
    def get_user_assets(self, user_id):
        """获取用户资产数据"""
        try:
            assets = Asset.query.filter_by(user_id=user_id).order_by(Asset.timestamp.desc()).all()
            return [{
                'currency': asset.currency,
                'balance': float(asset.balance),
                'equity': float(asset.equity),
                'available': float(asset.available),
                'frozen': float(asset.frozen),
                'floating_pnl': float(asset.floating_pnl),
                'usd_value': float(asset.usd_value),
                'timestamp': asset.timestamp.isoformat()
            } for asset in assets]
        except Exception as e:
            self.log_system_event('ASSET', 'ERROR', f'获取资产数据失败: {str(e)}')
            return []
    
    def get_latest_assets(self, user_id):
        """获取用户最新资产数据"""
        try:
            # 获取每种币种的最新数据
            latest_assets = []
            currencies = db.session.query(Asset.currency).filter_by(user_id=user_id).distinct().all()
            
            for (currency,) in currencies:
                latest = Asset.query.filter_by(user_id=user_id, currency=currency)\
                    .order_by(Asset.timestamp.desc()).first()
                if latest:
                    latest_assets.append({
                        'currency': latest.currency,
                        'balance': float(latest.balance),
                        'equity': float(latest.equity),
                        'available': float(latest.available),
                        'frozen': float(latest.frozen),
                        'floating_pnl': float(latest.floating_pnl),
                        'usd_value': float(latest.usd_value),
                        'timestamp': latest.timestamp.isoformat()
                    })
            
            return latest_assets
        except Exception as e:
            self.log_system_event('ASSET', 'ERROR', f'获取最新资产数据失败: {str(e)}')
            return []
    
    # ==================== 持仓管理 ====================
    
    def save_positions_data(self, user_id, positions_data):
        """保存持仓数据"""
        try:
            # 删除旧的持仓数据
            Position.query.filter_by(user_id=user_id).delete()
            
            # 保存新的持仓数据
            for pos_info in positions_data:
                position = Position(
                    user_id=user_id,
                    symbol=pos_info['symbol'],
                    instrument_type=pos_info.get('instrument_type', 'SWAP'),
                    side=pos_info['side'],
                    size=Decimal(str(pos_info['size'])),
                    avg_price=Decimal(str(pos_info.get('avg_price', 0))),
                    mark_price=Decimal(str(pos_info.get('mark_price', 0))),
                    unrealized_pnl=Decimal(str(pos_info.get('unrealized_pnl', 0))),
                    margin=Decimal(str(pos_info.get('margin', 0))),
                    leverage=Decimal(str(pos_info.get('leverage', 1))),
                    liquidation_price=Decimal(str(pos_info.get('liquidation_price', 0))),
                    timestamp=get_beijing_time()
                )
                db.session.add(position)
            
            db.session.commit()
            self.log_system_event('POSITION', 'INFO', f'用户 {user_id} 持仓数据已更新')
            return True
        except Exception as e:
            db.session.rollback()
            self.log_system_event('POSITION', 'ERROR', f'保存持仓数据失败: {str(e)}')
            return False
    
    def get_user_positions(self, user_id):
        """获取用户持仓数据"""
        try:
            positions = Position.query.filter_by(user_id=user_id).order_by(Position.timestamp.desc()).all()
            return [{
                'symbol': pos.symbol,
                'instrument_type': pos.instrument_type,
                'side': pos.side,
                'size': float(pos.size),
                'avg_price': float(pos.avg_price),
                'mark_price': float(pos.mark_price),
                'unrealized_pnl': float(pos.unrealized_pnl),
                'margin': float(pos.margin),
                'leverage': float(pos.leverage),
                'liquidation_price': float(pos.liquidation_price),
                'timestamp': pos.timestamp.isoformat()
            } for pos in positions]
        except Exception as e:
            self.log_system_event('POSITION', 'ERROR', f'获取持仓数据失败: {str(e)}')
            return []
    
    # ==================== 交易记录管理 ====================
    
    def save_trade_data(self, user_id, trade_data):
        """保存交易数据"""
        try:
            # 检查是否已存在
            existing = Trade.query.filter_by(trade_id=trade_data['trade_id']).first()
            if existing:
                return True  # 已存在，跳过
            
            trade = Trade(
                user_id=user_id,
                trade_id=trade_data['trade_id'],
                order_id=trade_data['order_id'],
                symbol=trade_data['symbol'],
                side=trade_data['side'],
                size=Decimal(str(trade_data['size'])),
                price=Decimal(str(trade_data['price'])),
                fee=Decimal(str(trade_data.get('fee', 0))),
                fee_currency=trade_data.get('fee_currency', 'USDT'),
                timestamp=datetime.fromisoformat(trade_data['timestamp'].replace('Z', '+00:00')),
                created_at=get_beijing_time()
            )
            db.session.add(trade)
            db.session.commit()
            
            self.log_system_event('TRADE', 'INFO', f'交易记录已保存: {trade_data["trade_id"]}')
            return True
        except Exception as e:
            db.session.rollback()
            self.log_system_event('TRADE', 'ERROR', f'保存交易数据失败: {str(e)}')
            return False
    
    def get_user_trades(self, user_id, limit=100):
        """获取用户交易记录"""
        try:
            trades = Trade.query.filter_by(user_id=user_id)\
                .order_by(Trade.timestamp.desc())\
                .limit(limit).all()
            
            return [{
                'trade_id': trade.trade_id,
                'order_id': trade.order_id,
                'symbol': trade.symbol,
                'side': trade.side,
                'size': float(trade.size),
                'price': float(trade.price),
                'fee': float(trade.fee),
                'fee_currency': trade.fee_currency,
                'timestamp': trade.timestamp.isoformat()
            } for trade in trades]
        except Exception as e:
            self.log_system_event('TRADE', 'ERROR', f'获取交易记录失败: {str(e)}')
            return []
    
    # ==================== 账户快照管理 ====================
    
    def save_account_snapshot(self, user_id, snapshot_data):
        """保存账户快照"""
        try:
            snapshot = AccountSnapshot(
                user_id=user_id,
                total_balance=Decimal(str(snapshot_data['totalBalance'])),
                total_equity=Decimal(str(snapshot_data['totalEquity'])),
                total_pnl=Decimal(str(snapshot_data['floatingPnL'])),
                available_balance=Decimal(str(snapshot_data['availableBalance'])),
                margin_ratio=Decimal(str(snapshot_data['maintenanceMarginRate'])),
                leverage=Decimal(str(snapshot_data['currentLeverage'])),
                risk_level=snapshot_data['riskLevel'],
                snapshot_data=json.dumps(snapshot_data, ensure_ascii=False),
                timestamp=datetime.utcnow()
            )
            
            db.session.add(snapshot)
            db.session.commit()
            
            self.log_system_event('SNAPSHOT', 'INFO', f'用户 {user_id} 账户快照已保存')
            return True
        except Exception as e:
            db.session.rollback()
            self.log_system_event('SNAPSHOT', 'ERROR', f'保存账户快照失败: {str(e)}')
            return False
    
    def get_account_snapshots(self, user_id, days=7):
        """获取账户快照历史"""
        try:
            cutoff_date = get_beijing_time() - timedelta(days=days)
            snapshots = AccountSnapshot.query.filter(
                AccountSnapshot.user_id == user_id,
                AccountSnapshot.timestamp >= cutoff_date
            ).order_by(AccountSnapshot.timestamp.desc()).all()
            
            return [{
                'total_balance': float(snap.total_balance),
                'total_equity': float(snap.total_equity),
                'total_pnl': float(snap.total_pnl),
                'available_balance': float(snap.available_balance),
                'margin_ratio': float(snap.margin_ratio),
                'leverage': float(snap.leverage),
                'risk_level': snap.risk_level,
                'timestamp': snap.timestamp.isoformat()
            } for snap in snapshots]
        except Exception as e:
            self.log_system_event('SNAPSHOT', 'ERROR', f'获取账户快照失败: {str(e)}')
            return []
    
    # ==================== 市场数据管理 ====================
    
    def save_market_data(self, symbol, market_data):
        """保存市场数据"""
        try:
            # 删除旧数据
            MarketData.query.filter_by(symbol=symbol).delete()
            
            # 保存新数据
            market = MarketData(
                symbol=symbol,
                price=Decimal(str(market_data['price'])),
                volume_24h=Decimal(str(market_data.get('volume_24h', 0))),
                change_24h=Decimal(str(market_data.get('change_24h', 0))),
                high_24h=Decimal(str(market_data.get('high_24h', 0))),
                low_24h=Decimal(str(market_data.get('low_24h', 0))),
                timestamp=datetime.utcnow()
            )
            
            db.session.add(market)
            db.session.commit()
            
            return True
        except Exception as e:
            db.session.rollback()
            self.log_system_event('MARKET', 'ERROR', f'保存市场数据失败: {str(e)}')
            return False
    
    def get_market_data(self, symbol):
        """获取市场数据"""
        try:
            market = MarketData.query.filter_by(symbol=symbol).first()
            if market:
                return {
                    'symbol': market.symbol,
                    'price': float(market.price),
                    'volume_24h': float(market.volume_24h),
                    'change_24h': float(market.change_24h),
                    'high_24h': float(market.high_24h),
                    'low_24h': float(market.low_24h),
                    'timestamp': market.timestamp.isoformat()
                }
            return None
        except Exception as e:
            self.log_system_event('MARKET', 'ERROR', f'获取市场数据失败: {str(e)}')
            return None
    
    # ==================== 日志管理 ====================
    
    def log_system_event(self, category, level, message, user_id=None, details=None, ip_address=None):
        """记录系统事件"""
        try:
            log = SystemLog(
                user_id=user_id,
                level=level,
                category=category,
                message=message,
                details=json.dumps(details) if details else None,
                ip_address=ip_address,
                timestamp=datetime.utcnow()
            )
            
            db.session.add(log)
            db.session.commit()
            
            # 同时输出到控制台
            if level == 'ERROR':
                self.logger.error(f"[{category}] {message}")
            elif level == 'WARNING':
                self.logger.warning(f"[{category}] {message}")
            else:
                self.logger.info(f"[{category}] {message}")
                
        except Exception as e:
            # 如果数据库记录失败，至少输出到控制台
            self.logger.error(f"记录系统日志失败: {str(e)}")
    
    def log_api_call(self, user_id, endpoint, method, status_code, response_time=None, 
                     request_data=None, response_data=None, error_message=None, ip_address=None):
        """记录API调用"""
        try:
            log = APICallLog(
                user_id=user_id,
                endpoint=endpoint,
                method=method,
                status_code=status_code,
                response_time=response_time,
                request_data=json.dumps(request_data) if request_data else None,
                response_data=json.dumps(response_data) if response_data else None,
                error_message=error_message,
                ip_address=ip_address,
                timestamp=datetime.utcnow()
            )
            
            db.session.add(log)
            db.session.commit()
            
        except Exception as e:
            self.logger.error(f"记录API调用日志失败: {str(e)}")
    
    # ==================== 数据统计 ====================
    
    def get_user_statistics(self, user_id):
        """获取用户统计数据"""
        try:
            # 资产统计
            assets = self.get_latest_assets(user_id)
            total_balance = sum(float(asset['usd_value']) for asset in assets)
            total_equity = sum(float(asset['equity']) for asset in assets)
            
            # 持仓统计
            positions = self.get_user_positions(user_id)
            total_positions = len(positions)
            total_pnl = sum(float(pos['unrealized_pnl']) for pos in positions)
            
            # 交易统计
            trades = self.get_user_trades(user_id, limit=1000)
            total_trades = len(trades)
            total_volume = sum(float(trade['size']) * float(trade['price']) for trade in trades)
            
            # 快照统计
            snapshots = self.get_account_snapshots(user_id, days=30)
            avg_margin_ratio = sum(float(snap['margin_ratio']) for snap in snapshots) / len(snapshots) if snapshots else 0
            
            return {
                'assets': {
                    'total_balance': total_balance,
                    'total_equity': total_equity,
                    'currency_count': len(assets)
                },
                'positions': {
                    'total_count': total_positions,
                    'total_pnl': total_pnl
                },
                'trades': {
                    'total_count': total_trades,
                    'total_volume': total_volume
                },
                'account': {
                    'avg_margin_ratio': avg_margin_ratio,
                    'snapshot_count': len(snapshots)
                }
            }
        except Exception as e:
            self.log_system_event('STATISTICS', 'ERROR', f'获取用户统计失败: {str(e)}')
            return {}
    
    # ==================== 数据维护 ====================
    
    def cleanup_old_data(self, days=30):
        """清理旧数据"""
        try:
            cutoff_date = get_beijing_time() - timedelta(days=days)
            
            # 清理旧的系统日志
            SystemLog.query.filter(SystemLog.timestamp < cutoff_date).delete()
            
            # 清理旧的API调用日志
            APICallLog.query.filter(APICallLog.timestamp < cutoff_date).delete()
            
            # 清理旧的市场数据（保留最近7天）
            market_cutoff = get_beijing_time() - timedelta(days=7)
            MarketData.query.filter(MarketData.timestamp < market_cutoff).delete()
            
            db.session.commit()
            self.log_system_event('MAINTENANCE', 'INFO', f'清理了{days}天前的旧数据')
            return True
        except Exception as e:
            db.session.rollback()
            self.log_system_event('MAINTENANCE', 'ERROR', f'清理旧数据失败: {str(e)}')
            return False
    
    # ==================== 仓位信息管理 ====================
    
    def clear_position_info(self, user_id):
        """清空用户的仓位信息"""
        try:
            PositionInfo.query.filter_by(user_id=user_id).delete()
            db.session.commit()
            self.log_system_event('POSITION_INFO', 'INFO', f'用户 {user_id} 的仓位信息已清空')
            return True
        except Exception as e:
            db.session.rollback()
            self.log_system_event('POSITION_INFO', 'ERROR', f'清空仓位信息失败: {str(e)}')
            return False
    
    def save_position_info(self, user_id, position_data):
        """保存仓位信息"""
        try:
            position = PositionInfo(
                user_id=user_id,
                symbol=position_data['symbol'],
                side=position_data['side'],
                position_usdt=position_data['position_usdt'],
                position_10_1_usdt=position_data['position_10_1_usdt'],
                avg_entry_price=position_data['avg_entry_price'],
                current_price=position_data['current_price'],
                loss_1_price=position_data['loss_1_price'],
                profit_1_price=position_data['profit_1_price'],
                unrealized_pnl=position_data['unrealized_pnl'],
                margin_used=position_data['margin_used'],
                leverage=position_data['leverage'],
                roi=position_data['roi'],
                roi_rank=position_data['roi_rank'],
                pos_id=position_data.get('pos_id', ''),
                pos_size=position_data.get('pos_size', 0),
                update_time=get_beijing_time()
            )
            
            db.session.add(position)
            db.session.commit()
            return True
        except Exception as e:
            db.session.rollback()
            self.log_system_event('POSITION_INFO', 'ERROR', f'保存仓位信息失败: {str(e)}')
            return False
    
    def get_position_info(self, user_id, limit=100):
        """获取用户的仓位信息"""
        try:
            positions = PositionInfo.query.filter_by(user_id=user_id)\
                .order_by(PositionInfo.roi_rank.asc())\
                .limit(limit).all()
            
            result = []
            for pos in positions:
                result.append({
                    'id': pos.id,
                    'symbol': pos.symbol,
                    'side': pos.side,
                    'position_usdt': float(pos.position_usdt),
                    'position_10_1_usdt': float(pos.position_10_1_usdt),
                    'avg_entry_price': float(pos.avg_entry_price),
                    'current_price': float(pos.current_price),
                    'loss_1_price': float(pos.loss_1_price),
                    'profit_1_price': float(pos.profit_1_price),
                    'unrealized_pnl': float(pos.unrealized_pnl),
                    'margin_used': float(pos.margin_used),
                    'leverage': pos.leverage,
                    'roi': float(pos.roi),
                    'roi_rank': pos.roi_rank,
                    'pos_id': pos.pos_id,
                    'pos_size': float(pos.pos_size),
                    'update_time': pos.update_time.isoformat()
                })
            
            return result
        except Exception as e:
            self.log_system_event('POSITION_INFO', 'ERROR', f'获取仓位信息失败: {str(e)}')
            return []
    
    def get_position_summary(self, user_id):
        """获取仓位摘要信息"""
        try:
            positions = PositionInfo.query.filter_by(user_id=user_id).all()
            
            if not positions:
                return {
                    'total_positions': 0,
                    'total_pnl': 0,
                    'total_position_value': 0,
                    'avg_roi': 0,
                    'best_performer': None,
                    'worst_performer': None
                }
            
            total_positions = len(positions)
            total_pnl = sum(float(pos.unrealized_pnl) for pos in positions)
            total_position_value = sum(float(pos.position_usdt) for pos in positions)
            avg_roi = sum(float(pos.roi) for pos in positions) / total_positions if total_positions > 0 else 0
            
            # 找出表现最好和最差的仓位
            best_performer = min(positions, key=lambda x: float(x.roi)) if positions else None
            worst_performer = max(positions, key=lambda x: float(x.roi)) if positions else None
            
            return {
                'total_positions': total_positions,
                'total_pnl': total_pnl,
                'total_position_value': total_position_value,
                'avg_roi': avg_roi,
                'best_performer': {
                    'symbol': best_performer.symbol,
                    'side': best_performer.side,
                    'roi': float(best_performer.roi)
                } if best_performer else None,
                'worst_performer': {
                    'symbol': worst_performer.symbol,
                    'side': worst_performer.side,
                    'roi': float(worst_performer.roi)
                } if worst_performer else None
            }
        except Exception as e:
            self.log_system_event('POSITION_INFO', 'ERROR', f'获取仓位摘要失败: {str(e)}')
            return {}
    
    # ==================== 网格策略管理 ====================
    
    def create_grid_strategy(self, user_id, symbol, side, grid_percentage=0.1, margin_mode="cross", leverage="10"):
        """创建网格策略"""
        try:
            # 检查是否已存在相同策略
            existing = GridStrategy.query.filter_by(
                user_id=user_id, 
                symbol=symbol, 
                side=side, 
                is_active=True
            ).first()
            
            if existing:
                return None, "该币种的网格策略已存在"
            
            # 从仓位信息中获取相关数据
            position_info = PositionInfo.query.filter_by(
                user_id=user_id,
                symbol=symbol,
                side=side
            ).first()
            
            if not position_info:
                return None, "该币种在仓位信息中不存在"
            
            # 创建网格策略记录
            strategy = GridStrategy(
                user_id=user_id,
                symbol=symbol,
                side=side,
                grid_percentage=grid_percentage,
                margin_mode=margin_mode,
                leverage=leverage,
                position_amount=float(position_info.position_10_1_usdt),
                loss_1_price=float(position_info.loss_1_price) if position_info.loss_1_price else 0.0,
                profit_1_price=float(position_info.profit_1_price) if position_info.profit_1_price else 0.0,
                is_active=True
            )
            
            db.session.add(strategy)
            db.session.commit()
            
            self.log_system_event('GRID_STRATEGY', 'INFO', f'用户 {user_id} 创建网格策略: {symbol} {side}')
            return strategy, "网格策略创建成功"
            
        except Exception as e:
            db.session.rollback()
            self.log_system_event('GRID_STRATEGY', 'ERROR', f'创建网格策略失败: {str(e)}')
            return None, f"创建失败: {str(e)}"
    
    def get_grid_strategies(self, user_id, active_only=True):
        """获取用户的网格策略列表"""
        try:
            query = GridStrategy.query.filter_by(user_id=user_id)
            if active_only:
                query = query.filter_by(is_active=True)
            
            strategies = query.order_by(GridStrategy.created_at.desc()).all()
            
            result = []
            for strategy in strategies:
                # 从仓位信息中获取最新的价格和持仓数据
                position_info = PositionInfo.query.filter_by(
                    user_id=user_id,
                    symbol=strategy.symbol,
                    side=strategy.side
                ).first()
                
                # 使用仓位信息中的数据，如果不存在则使用策略表中的数据
                position_amount = float(strategy.position_amount) if strategy.position_amount else 0.0
                loss_1_price = float(strategy.loss_1_price) if strategy.loss_1_price else 0.0
                profit_1_price = float(strategy.profit_1_price) if strategy.profit_1_price else 0.0
                current_price = 0.0
                roi = 0.0
                roi_rank = 0
                
                if position_info:
                    position_amount = float(position_info.position_10_1_usdt)
                    loss_1_price = float(position_info.loss_1_price) if position_info.loss_1_price else 0.0
                    profit_1_price = float(position_info.profit_1_price) if position_info.profit_1_price else 0.0
                    current_price = float(position_info.current_price) if position_info.current_price else 0.0
                    roi = float(position_info.roi) if position_info.roi else 0.0
                    roi_rank = position_info.roi_rank or 0
                
                result.append({
                    'id': strategy.id,
                    'symbol': strategy.symbol,
                    'side': strategy.side,
                    'is_active': strategy.is_active,
                    'position_amount': position_amount,
                    'loss_1_price': loss_1_price,
                    'profit_1_price': profit_1_price,
                    'grid_percentage': float(strategy.grid_percentage),
                    'margin_mode': strategy.margin_mode,
                    'leverage': strategy.leverage,
                    'total_operations': strategy.total_operations,
                    'last_operation': strategy.last_operation,
                    'last_operation_time': strategy.last_operation_time.isoformat() if strategy.last_operation_time else None,
                    'created_at': strategy.created_at.isoformat(),
                    'updated_at': strategy.updated_at.isoformat() if strategy.updated_at else None,
                    'current_price': current_price,
                    'roi': roi,
                    'roi_rank': roi_rank
                })
            
            return result
        except Exception as e:
            self.log_system_event('GRID_STRATEGY', 'ERROR', f'获取网格策略列表失败: {str(e)}')
            return []
    
    def update_grid_strategy_data(self, user_id):
        """更新所有网格策略的数据，从仓位信息中获取最新数据"""
        try:
            strategies = GridStrategy.query.filter_by(user_id=user_id, is_active=True).all()
            
            for strategy in strategies:
                # 从仓位信息中获取最新数据
                position_info = PositionInfo.query.filter_by(
                    user_id=user_id,
                    symbol=strategy.symbol,
                    side=strategy.side
                ).first()
                
                if position_info:
                    strategy.position_amount = float(position_info.position_10_1_usdt)
                    strategy.loss_1_price = float(position_info.loss_1_price) if position_info.loss_1_price else 0.0
                    strategy.profit_1_price = float(position_info.profit_1_price) if position_info.profit_1_price else 0.0
                    strategy.updated_at = get_beijing_time()
            
            db.session.commit()
            return True
            
        except Exception as e:
            db.session.rollback()
            self.log_system_event('GRID_STRATEGY', 'ERROR', f'更新网格策略数据失败: {str(e)}')
            return False
    
    # ==================== 日志清理管理 ====================
    
    def cleanup_old_logs(self, user_id=None, days=7, log_types=None, hours=None, cleanup_all=False):
        """清理旧的日志记录"""
        try:
            from datetime import datetime, timedelta
            
            # 计算清理时间点（如果不是清理所有日志）
            cutoff_date = None
            if not cleanup_all:
                if hours is not None:
                    # 如果指定了小时数，使用小时数计算（支持小数）
                    cutoff_date = get_beijing_time() - timedelta(hours=float(hours))
                else:
                    # 否则使用天数计算
                    cutoff_date = get_beijing_time() - timedelta(days=days)
            
            # 清理系统日志
            if cleanup_all:
                # 如果选择清理所有日志，直接查询所有日志
                system_logs_query = SystemLog.query
                if user_id:
                    system_logs_query = system_logs_query.filter(SystemLog.user_id == user_id)
                if log_types:
                    system_logs_query = system_logs_query.filter(SystemLog.category.in_(log_types))
            else:
                system_logs_query = SystemLog.query.filter(SystemLog.timestamp < cutoff_date)
                if user_id:
                    system_logs_query = system_logs_query.filter(SystemLog.user_id == user_id)
                if log_types:
                    system_logs_query = system_logs_query.filter(SystemLog.category.in_(log_types))
            
            system_logs_count = system_logs_query.count()
            system_logs_query.delete()
            
            # 清理API调用日志
            if cleanup_all:
                # 如果选择清理所有日志，直接查询所有日志
                api_logs_query = APICallLog.query
                if user_id:
                    api_logs_query = api_logs_query.filter(APICallLog.user_id == user_id)
            else:
                api_logs_query = APICallLog.query.filter(APICallLog.timestamp < cutoff_date)
                if user_id:
                    api_logs_query = api_logs_query.filter(APICallLog.user_id == user_id)
            
            api_logs_count = api_logs_query.count()
            api_logs_query.delete()
            
            # 清理网格操作日志
            if cleanup_all:
                # 如果选择清理所有日志，直接查询所有日志
                grid_ops_query = GridOperation.query
                if user_id:
                    grid_ops_query = grid_ops_query.filter(GridOperation.user_id == user_id)
            else:
                grid_ops_query = GridOperation.query.filter(GridOperation.created_at < cutoff_date)
                if user_id:
                    grid_ops_query = grid_ops_query.filter(GridOperation.user_id == user_id)
            
            grid_ops_count = grid_ops_query.count()
            grid_ops_query.delete()
            
            db.session.commit()
            
            total_cleaned = system_logs_count + api_logs_count + grid_ops_count
            
            self.log_system_event(
                'LOG_CLEANUP', 'INFO', 
                f'日志清理完成: 系统日志 {system_logs_count} 条, API日志 {api_logs_count} 条, 网格操作 {grid_ops_count} 条, 总计 {total_cleaned} 条',
                user_id=user_id
            )
            
            return {
                'success': True,
                'system_logs': system_logs_count,
                'api_logs': api_logs_count,
                'grid_operations': grid_ops_count,
                'total': total_cleaned,
                'cutoff_date': cutoff_date.isoformat() if cutoff_date else 'all_logs'
            }
            
        except Exception as e:
            db.session.rollback()
            self.log_system_event('LOG_CLEANUP', 'ERROR', f'日志清理失败: {str(e)}', user_id=user_id)
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_log_statistics(self, user_id=None):
        """获取日志统计信息"""
        try:
            from datetime import datetime, timedelta
            
            # 统计各种日志数量
            system_logs_total = SystemLog.query.count()
            api_logs_total = APICallLog.query.count()
            grid_ops_total = GridOperation.query.count()
            
            if user_id:
                system_logs_user = SystemLog.query.filter_by(user_id=user_id).count()
                api_logs_user = APICallLog.query.filter_by(user_id=user_id).count()
                grid_ops_user = GridOperation.query.filter_by(user_id=user_id).count()
            else:
                system_logs_user = system_logs_total
                api_logs_user = api_logs_total
                grid_ops_user = grid_ops_total
            
            # 统计最近7天的日志
            week_ago = get_beijing_time() - timedelta(days=7)
            recent_system_logs = SystemLog.query.filter(SystemLog.timestamp >= week_ago).count()
            recent_api_logs = APICallLog.query.filter(APICallLog.timestamp >= week_ago).count()
            recent_grid_ops = GridOperation.query.filter(GridOperation.created_at >= week_ago).count()
            
            # 获取最早的日志时间
            earliest_system_log = SystemLog.query.order_by(SystemLog.timestamp.asc()).first()
            earliest_api_log = APICallLog.query.order_by(APICallLog.timestamp.asc()).first()
            earliest_grid_op = GridOperation.query.order_by(GridOperation.created_at.asc()).first()
            
            return {
                'success': True,
                'total': {
                    'system_logs': system_logs_total,
                    'api_logs': api_logs_total,
                    'grid_operations': grid_ops_total,
                    'all': system_logs_total + api_logs_total + grid_ops_total
                },
                'user': {
                    'system_logs': system_logs_user,
                    'api_logs': api_logs_user,
                    'grid_operations': grid_ops_user,
                    'all': system_logs_user + api_logs_user + grid_ops_user
                },
                'recent_7_days': {
                    'system_logs': recent_system_logs,
                    'api_logs': recent_api_logs,
                    'grid_operations': recent_grid_ops,
                    'all': recent_system_logs + recent_api_logs + recent_grid_ops
                },
                'earliest': {
                    'system_logs': earliest_system_log.timestamp.isoformat() if earliest_system_log else None,
                    'api_logs': earliest_api_log.timestamp.isoformat() if earliest_api_log else None,
                    'grid_operations': earliest_grid_op.created_at.isoformat() if earliest_grid_op else None
                }
            }
            
        except Exception as e:
            self.log_system_event('LOG_CLEANUP', 'ERROR', f'获取日志统计失败: {str(e)}', user_id=user_id)
            return {
                'success': False,
                'error': str(e)
            }
    
    def update_grid_strategy(self, strategy_id, user_id, **kwargs):
        """更新网格策略"""
        try:
            strategy = GridStrategy.query.filter_by(id=strategy_id, user_id=user_id).first()
            if not strategy:
                return False, "策略不存在"
            
            # 更新允许的字段
            allowed_fields = ['is_active', 'grid_percentage', 'margin_mode', 'leverage', 
                            'position_amount', 'loss_1_price', 'profit_1_price']
            
            for field, value in kwargs.items():
                if field in allowed_fields and hasattr(strategy, field):
                    setattr(strategy, field, value)
            
            strategy.updated_at = get_beijing_time()
            db.session.commit()
            
            self.log_system_event('GRID_STRATEGY', 'INFO', f'用户 {user_id} 更新网格策略: {strategy.symbol}')
            return True, "策略更新成功"
            
        except Exception as e:
            db.session.rollback()
            self.log_system_event('GRID_STRATEGY', 'ERROR', f'更新网格策略失败: {str(e)}')
            return False, f"更新失败: {str(e)}"
    
    def delete_grid_strategy(self, strategy_id, user_id):
        """删除网格策略"""
        try:
            strategy = GridStrategy.query.filter_by(id=strategy_id, user_id=user_id).first()
            if not strategy:
                return False, "策略不存在"
            
            # 软删除：设置为非激活状态
            strategy.is_active = False
            strategy.updated_at = get_beijing_time()
            db.session.commit()
            
            self.log_system_event('GRID_STRATEGY', 'INFO', f'用户 {user_id} 删除网格策略: {strategy.symbol}')
            return True, "策略删除成功"
            
        except Exception as e:
            db.session.rollback()
            self.log_system_event('GRID_STRATEGY', 'ERROR', f'删除网格策略失败: {str(e)}')
            return False, f"删除失败: {str(e)}"
    
    def record_grid_operation(self, user_id, strategy_id, symbol, side, operation, 
                            order_side, pos_side, order_size, usdt_amount, 
                            current_price, trigger_price, loss_trigger_price=None, 
                            profit_trigger_price=None, order_id=None, 
                            status="pending", error_message=None):
        """记录网格操作"""
        try:
            # 防重复记录：检查最近30秒内是否有相同的操作记录
            from datetime import timedelta
            recent_time = get_beijing_time() - timedelta(seconds=30)
            
            recent_operation = GridOperation.query.filter(
                GridOperation.user_id == user_id,
                GridOperation.symbol == symbol,
                GridOperation.operation == operation,
                GridOperation.status == status,
                GridOperation.created_at >= recent_time
            ).first()
            
            if recent_operation:
                self.log_system_event('GRID_OPERATION', 'WARNING', 
                    f'用户 {user_id} 跳过重复操作记录: {symbol} {operation} (30秒内已存在)')
                return True
            
            operation_record = GridOperation(
                user_id=user_id,
                strategy_id=strategy_id,
                symbol=symbol,
                side=side,
                operation=operation,
                order_side=order_side,
                pos_side=pos_side,
                order_size=order_size,
                usdt_amount=usdt_amount,
                current_price=current_price,
                trigger_price=trigger_price,
                loss_trigger_price=loss_trigger_price or 0,
                profit_trigger_price=profit_trigger_price or 0,
                order_id=order_id,
                status=status,
                error_message=error_message
            )
            
            db.session.add(operation_record)
            
            # 更新策略统计
            strategy = GridStrategy.query.get(strategy_id)
            if strategy:
                strategy.total_operations += 1
                strategy.last_operation = operation
                strategy.last_operation_time = get_beijing_time()
                strategy.updated_at = get_beijing_time()
            
            db.session.commit()
            
            self.log_system_event('GRID_OPERATION', 'INFO', f'用户 {user_id} 记录网格操作: {symbol} {operation}')
            return True
            
        except Exception as e:
            db.session.rollback()
            self.log_system_event('GRID_OPERATION', 'ERROR', f'记录网格操作失败: {str(e)}')
            return False
    
    def get_grid_operations(self, user_id, strategy_id=None, limit=100):
        """获取网格操作记录"""
        try:
            query = GridOperation.query.filter_by(user_id=user_id)
            if strategy_id:
                query = query.filter_by(strategy_id=strategy_id)
            
            operations = query.order_by(GridOperation.created_at.desc()).limit(limit).all()
            
            result = []
            for op in operations:
                result.append({
                    'id': op.id,
                    'strategy_id': op.strategy_id,
                    'symbol': op.symbol,
                    'side': op.side,
                    'operation': op.operation,
                    'order_side': op.order_side,
                    'pos_side': op.pos_side,
                    'order_size': float(op.order_size),
                    'usdt_amount': float(op.usdt_amount),
                    'current_price': float(op.current_price),
                    'trigger_price': float(op.trigger_price),
                    'loss_trigger_price': float(op.loss_trigger_price),
                    'profit_trigger_price': float(op.profit_trigger_price),
                    'order_id': op.order_id,
                    'status': op.status,
                    'error_message': op.error_message,
                    'created_at': op.created_at.isoformat()
                })
            
            return result
        except Exception as e:
            self.log_system_event('GRID_OPERATION', 'ERROR', f'获取网格操作记录失败: {str(e)}')
            return []
    
    def get_grid_strategy_summary(self, user_id):
        """获取网格策略摘要"""
        try:
            strategies = GridStrategy.query.filter_by(user_id=user_id).all()
            
            if not strategies:
                return {
                    'total_strategies': 0,
                    'active_strategies': 0,
                    'total_operations': 0,
                    'total_profit': 0,
                    'recent_operations': 0
                }
            
            total_strategies = len(strategies)
            active_strategies = len([s for s in strategies if s.is_active])
            total_operations = sum(s.total_operations for s in strategies)
            total_profit = sum(float(s.total_profit) for s in strategies)
            
            # 最近24小时的操作数
            recent_cutoff = get_beijing_time() - timedelta(hours=24)
            recent_operations = GridOperation.query.filter(
                GridOperation.user_id == user_id,
                GridOperation.created_at >= recent_cutoff
            ).count()
            
            return {
                'total_strategies': total_strategies,
                'active_strategies': active_strategies,
                'total_operations': total_operations,
                'total_profit': total_profit,
                'recent_operations': recent_operations
            }
        except Exception as e:
            self.log_system_event('GRID_STRATEGY', 'ERROR', f'获取网格策略摘要失败: {str(e)}')
            return {}

    # ==================== 量化信息管理 ====================
    
    def save_currency_volume_data(self, user_id, currency_data):
        """保存币种交易量数据"""
        try:
            # 清空用户现有数据
            CurrencyVolume.query.filter_by(user_id=user_id).delete()
            
            # 批量插入新数据
            for data in currency_data:
                currency = CurrencyVolume(
                    user_id=user_id,
                    symbol=data['symbol'],
                    volume_type=data['volume_type'],
                    volume_24h=data.get('volume_24h'),
                    open_interest=data.get('open_interest'),
                    volatility=data.get('volatility'),
                    high_24h=data.get('high_24h'),
                    low_24h=data.get('low_24h'),
                    last_price=data.get('last_price'),
                    change_24h=data.get('change_24h'),
                    timestamp=get_beijing_time()
                )
                db.session.add(currency)
            
            db.session.commit()
            self.log_system_event('CURRENCY_VOLUME', 'INFO', f'用户 {user_id} 保存了 {len(currency_data)} 个币种数据')
            return True
            
        except Exception as e:
            db.session.rollback()
            self.log_system_event('CURRENCY_VOLUME', 'ERROR', f'保存币种数据失败: {str(e)}')
            return False
    
    def get_currency_volume_data(self, user_id):
        """获取币种交易量数据"""
        try:
            currencies = CurrencyVolume.query.filter_by(user_id=user_id).order_by(CurrencyVolume.timestamp.desc()).all()
            return [{
                'id': c.id,
                'symbol': c.symbol,
                'volume_type': c.volume_type,
                'volume_24h': c.volume_24h,
                'open_interest': c.open_interest,
                'volatility': c.volatility,
                'high_24h': c.high_24h,
                'low_24h': c.low_24h,
                'last_price': c.last_price,
                'change_24h': c.change_24h,
                'timestamp': c.timestamp.isoformat() if c.timestamp else None
            } for c in currencies]
        except Exception as e:
            self.log_system_event('CURRENCY_VOLUME', 'ERROR', f'获取币种数据失败: {str(e)}')
            return []
    
    def save_currency_indicator_data(self, user_id, indicator_data):
        """保存币种技术指标数据"""
        try:
            # 清空用户现有数据
            CurrencyIndicator.query.filter_by(user_id=user_id).delete()
            
            # 批量插入新数据
            for data in indicator_data:
                indicator = CurrencyIndicator(
                    user_id=user_id,
                    symbol=data['symbol'],
                    current_price=data['current_price'],
                    change_24h=data.get('change_24h'),
                    volume_24h=data.get('volume_24h'),
                    rsi=data.get('rsi'),
                    macd=data.get('macd'),
                    bollinger_upper=data.get('bollinger_upper'),
                    bollinger_middle=data.get('bollinger_middle'),
                    bollinger_lower=data.get('bollinger_lower'),
                    bollinger=data.get('bollinger'),
                    ma_5=data.get('ma_5'),
                    ma_10=data.get('ma_10'),
                    ma_20=data.get('ma_20'),
                    ma_50=data.get('ma_50'),
                    timestamp=get_beijing_time()
                )
                db.session.add(indicator)
            
            db.session.commit()
            self.log_system_event('CURRENCY_INDICATOR', 'INFO', f'用户 {user_id} 保存了 {len(indicator_data)} 个指标数据')
            return True
            
        except Exception as e:
            db.session.rollback()
            self.log_system_event('CURRENCY_INDICATOR', 'ERROR', f'保存指标数据失败: {str(e)}')
            return False
    
    def get_currency_indicator_data(self, user_id):
        """获取币种技术指标数据"""
        try:
            indicators = CurrencyIndicator.query.filter_by(user_id=user_id).order_by(CurrencyIndicator.timestamp.desc()).all()
            return [{
                'id': i.id,
                'symbol': i.symbol,
                'current_price': i.current_price,
                'change_24h': i.change_24h,
                'volume_24h': i.volume_24h,
                'rsi': i.rsi,
                'macd': i.macd,
                'bollinger_upper': i.bollinger_upper,
                'bollinger_middle': i.bollinger_middle,
                'bollinger_lower': i.bollinger_lower,
                'bollinger': i.bollinger,
                'ma_5': i.ma_5,
                'ma_10': i.ma_10,
                'ma_20': i.ma_20,
                'ma_50': i.ma_50,
                'timestamp': i.timestamp.isoformat() if i.timestamp else None
            } for i in indicators]
        except Exception as e:
            self.log_system_event('CURRENCY_INDICATOR', 'ERROR', f'获取指标数据失败: {str(e)}')
            return []
    
    def add_trading_currency(self, user_id, symbol, trading_type, strategy, amount):
        """添加可交易币种"""
        try:
            # 检查是否已存在
            existing = TradingCurrency.query.filter_by(user_id=user_id, symbol=symbol).first()
            if existing:
                return False, "币种已存在"
            
            trading_currency = TradingCurrency(
                user_id=user_id,
                symbol=symbol,
                trading_type=trading_type,
                strategy=strategy,
                amount=amount,
                created_at=get_beijing_time()
            )
            
            db.session.add(trading_currency)
            db.session.commit()
            
            self.log_system_event('TRADING_CURRENCY', 'INFO', f'用户 {user_id} 添加交易币种: {symbol}')
            return True, "添加成功"
            
        except Exception as e:
            db.session.rollback()
            self.log_system_event('TRADING_CURRENCY', 'ERROR', f'添加交易币种失败: {str(e)}')
            return False, f"添加失败: {str(e)}"
    
    def get_trading_currencies(self, user_id):
        """获取可交易币种列表"""
        try:
            currencies = TradingCurrency.query.filter_by(user_id=user_id).order_by(TradingCurrency.created_at.desc()).all()
            return [{
                'id': c.id,
                'symbol': c.symbol,
                'trading_type': c.trading_type,
                'strategy': c.strategy,
                'amount': c.amount,
                'is_active': c.is_active,
                'last_executed': c.last_executed.isoformat() if c.last_executed else None,
                'total_executions': c.total_executions,
                'total_profit': c.total_profit,
                'created_at': c.created_at.isoformat() if c.created_at else None
            } for c in currencies]
        except Exception as e:
            self.log_system_event('TRADING_CURRENCY', 'ERROR', f'获取交易币种列表失败: {str(e)}')
            return []
    
    def save_quantitative_order(self, user_id, order_data):
        """保存量化订单"""
        try:
            order = QuantitativeOrder(
                user_id=user_id,
                trading_currency_id=order_data.get('trading_currency_id'),
                symbol=order_data['symbol'],
                order_id=order_data.get('order_id'),
                side=order_data['side'],
                order_type=order_data['order_type'],
                size=order_data['size'],
                price=order_data.get('price'),
                filled_size=order_data.get('filled_size', 0.0),
                filled_price=order_data.get('filled_price'),
                status=order_data['status'],
                strategy=order_data.get('strategy'),
                profit_loss=order_data.get('profit_loss', 0.0),
                created_at=get_beijing_time()
            )
            
            db.session.add(order)
            db.session.commit()
            
            self.log_system_event('QUANTITATIVE_ORDER', 'INFO', f'用户 {user_id} 创建量化订单: {order_data["symbol"]}')
            return True
            
        except Exception as e:
            db.session.rollback()
            self.log_system_event('QUANTITATIVE_ORDER', 'ERROR', f'保存量化订单失败: {str(e)}')
            return False
    
    def get_quantitative_orders(self, user_id):
        """获取量化订单列表"""
        try:
            orders = QuantitativeOrder.query.filter_by(user_id=user_id).order_by(QuantitativeOrder.created_at.desc()).all()
            return [{
                'id': o.id,
                'symbol': o.symbol,
                'order_id': o.order_id,
                'side': o.side,
                'order_type': o.order_type,
                'size': o.size,
                'price': o.price,
                'filled_size': o.filled_size,
                'filled_price': o.filled_price,
                'status': o.status,
                'strategy': o.strategy,
                'profit_loss': o.profit_loss,
                'created_at': o.created_at.isoformat() if o.created_at else None
            } for o in orders]
        except Exception as e:
            self.log_system_event('QUANTITATIVE_ORDER', 'ERROR', f'获取量化订单列表失败: {str(e)}')
            return []
    
    def save_take_profit_order(self, user_id, order_data):
        """保存止盈订单"""
        try:
            order = TakeProfitOrder(
                user_id=user_id,
                symbol=order_data['symbol'],
                position_size=order_data['position_size'],
                avg_price=order_data['avg_price'],
                current_price=order_data['current_price'],
                take_profit_price=order_data['take_profit_price'],
                roi=order_data['roi'],
                order_id=order_data.get('order_id'),
                status=order_data['status'],
                profit_amount=order_data.get('profit_amount', 0.0),
                created_at=get_beijing_time()
            )
            
            db.session.add(order)
            db.session.commit()
            
            self.log_system_event('TAKE_PROFIT_ORDER', 'INFO', f'用户 {user_id} 创建止盈订单: {order_data["symbol"]}')
            return True
            
        except Exception as e:
            db.session.rollback()
            self.log_system_event('TAKE_PROFIT_ORDER', 'ERROR', f'保存止盈订单失败: {str(e)}')
            return False
    
    def get_take_profit_orders(self, user_id):
        """获取止盈订单列表"""
        try:
            orders = TakeProfitOrder.query.filter_by(user_id=user_id).order_by(TakeProfitOrder.created_at.desc()).all()
            return [{
                'id': o.id,
                'symbol': o.symbol,
                'position_size': o.position_size,
                'avg_price': o.avg_price,
                'current_price': o.current_price,
                'take_profit_price': o.take_profit_price,
                'roi': o.roi,
                'order_id': o.order_id,
                'status': o.status,
                'profit_amount': o.profit_amount,
                'created_at': o.created_at.isoformat() if o.created_at else None
            } for o in orders]
        except Exception as e:
            self.log_system_event('TAKE_PROFIT_ORDER', 'ERROR', f'获取止盈订单列表失败: {str(e)}')
            return []

# 创建全局实例
data_service = DataService()
