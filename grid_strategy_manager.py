"""
网格策略管理模块
基于用户提供的脚本改造，适配当前系统的SQLite数据库
"""

import requests
import hmac
import base64
import json
from datetime import datetime, timezone, timedelta

# 北京时间时区
BEIJING_TZ = timezone(timedelta(hours=8))

def get_beijing_time():
    """获取北京时间"""
    return datetime.now(BEIJING_TZ)
import logging
from data_service import data_service
from models import db

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data/logs/grid_strategy.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

BASE_URL = "https://www.okx.com"

def generate_okx_headers(api_key, secret_key, passphrase, method, request_path, body=''):
    """生成OKX API请求头"""
    timestamp = datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
    body_str = json.dumps(body) if body else ""
    message = f"{timestamp}{method.upper()}{request_path}{body_str}"
    mac = hmac.new(secret_key.encode(), message.encode(), digestmod="sha256")
    signature = base64.b64encode(mac.digest()).decode()

    return {
        'OK-ACCESS-KEY': api_key,
        'OK-ACCESS-SIGN': signature,
        'OK-ACCESS-TIMESTAMP': timestamp,
        'OK-ACCESS-PASSPHRASE': passphrase,
        'Content-Type': 'application/json'
    }

def get_latest_price(symbol):
    """获取最新价格"""
    url = f"{BASE_URL}/api/v5/market/ticker?instId={symbol}"
    try:
        resp = requests.get(url, timeout=5).json()
        if resp['code'] == '0' and resp['data']:
            return float(resp['data'][0]['last'])
        else:
            logging.error(f"获取价格失败 {symbol}: {resp}")
            return None
    except Exception as e:
        logging.error(f"获取价格异常 {symbol}: {e}")
        return None

def get_worst_performing_positions(user_id):
    """获取收益率排名最低的三个持仓 - 从策略列表中获取"""
    try:
        from models import GridStrategy, PositionInfo
        
        # 获取用户的所有活跃策略
        strategies = GridStrategy.query.filter_by(user_id=user_id, is_active=True).all()
        if not strategies:
            logging.info(f"用户 {user_id} 没有活跃的网格策略")
            return []
        
        # 为每个策略获取对应的仓位信息
        strategy_positions = []
        for strategy in strategies:
            # 从PositionInfo中获取对应的仓位数据
            position_info = PositionInfo.query.filter_by(
                user_id=user_id,
                symbol=strategy.symbol
            ).first()
            
            if position_info:
                # 使用策略表中的数据，但保留仓位信息中的其他数据
                strategy_positions.append({
                    'symbol': strategy.symbol,
                    'side': strategy.side,
                    'position_10_1_usdt': float(strategy.position_amount) if strategy.position_amount else 0.0,
                    'loss_1_price': float(strategy.loss_1_price) if strategy.loss_1_price else 0.0,
                    'profit_1_price': float(strategy.profit_1_price) if strategy.profit_1_price else 0.0,
                    'roi': float(position_info.roi) if position_info.roi else 0.0,
                    'strategy_id': strategy.id,
                    'grid_percentage': float(strategy.grid_percentage),
                    'margin_mode': strategy.margin_mode,
                    'leverage': strategy.leverage
                })
        
        if not strategy_positions:
            logging.info(f"用户 {user_id} 的策略没有对应的仓位信息")
            return []
        
        # 按收益率排序，取最差的3个
        worst_positions = sorted(strategy_positions, key=lambda x: x['roi'])[:3]
        
        logging.info(f"📊 从策略列表中获取到 {len(worst_positions)} 个最差表现的策略:")
        for i, pos in enumerate(worst_positions, 1):
            logging.info(f"   {i}. {pos['symbol']} ({pos['side']}) - ROI: {pos['roi']:.4f}%")
        
        return worst_positions
        
    except Exception as e:
        logging.error(f"获取最差表现持仓失败: {e}")
        return []

def calculate_new_price_levels(current_price, side):
    """计算新的价格水平"""
    try:
        # 转换为float进行计算
        price = float(current_price)
        
        if side == "long":
            loss_1_price = price * 0.99  # 亏损1%
            profit_1_price = price * 1.01  # 盈利1%
        else:  # short
            loss_1_price = price * 1.01  # 亏损1%
            profit_1_price = price * 0.99  # 盈利1%
        return loss_1_price, profit_1_price
    except Exception as e:
        logging.error(f"价格水平计算失败: {e}")
        return None, None

def get_instrument_details(symbol):
    """获取合约详细信息"""
    url = f"{BASE_URL}/api/v5/public/instruments?instType=SWAP&instId={symbol}"
    try:
        resp = requests.get(url, timeout=5).json()
        if resp['code'] == '0' and resp['data']:
            return resp['data'][0]
        return None
    except Exception as e:
        logging.error(f"获取合约信息失败 {symbol}: {e}")
        return None

def calculate_order_size(symbol, usdt_amount):
    """计算订单数量"""
    # 获取最新价格
    current_price = get_latest_price(symbol)
    if not current_price:
        return None
    
    # 获取合约信息
    instrument = get_instrument_details(symbol)
    if not instrument:
        return None
    
    # 获取合约面值和最小下单单位
    ct_val = float(instrument.get("ctVal", "1"))
    lot_sz = float(instrument.get("lotSz", "1"))
    
    # 确保数据类型正确
    usdt_amount = float(usdt_amount)
    current_price = float(current_price)
    
    # 计算合约数量
    # 公式：合约数量 = USDT金额 / (价格 * 合约面值)
    contract_amount = usdt_amount / (current_price * ct_val)
    
    # 确保是最小单位的整数倍
    adjusted_amount = round(contract_amount / lot_sz) * lot_sz
    
    # 如果调整后的数量太小，使用最小单位
    if adjusted_amount < lot_sz:
        adjusted_amount = lot_sz
    
    return adjusted_amount

def place_grid_order(api_key, secret_key, passphrase, symbol, side, operation, usdt_amount, margin_mode="cross"):
    """执行网格订单"""
    # 确定下单方向
    if side == "long":
        if operation == "buy":  # 补仓
            order_side = "buy"
            pos_side = "long"
        else:  # 止盈
            order_side = "sell"
            pos_side = "long"
    else:  # short
        if operation == "sell":  # 补仓
            order_side = "sell"
            pos_side = "short"
        else:  # 止盈
            order_side = "buy"
            pos_side = "short"
    
    # 计算订单数量
    order_size = calculate_order_size(symbol, usdt_amount)
    if not order_size:
        logging.error(f"无法计算订单数量: {symbol}")
        return False, None, None
    
    # 构建下单数据
    data = {
        "instId": symbol,
        "tdMode": margin_mode,
        "side": order_side,
        "ordType": "market",
        "posSide": pos_side,
        "sz": str(order_size)
    }
    
    url = f"{BASE_URL}/api/v5/trade/order"
    headers = generate_okx_headers(api_key, secret_key, passphrase, "POST", "/api/v5/trade/order", data)
    
    try:
        resp = requests.post(url, headers=headers, json=data, timeout=10)
        result = resp.json()
        
        if result.get("code") == "0":
            order_id = result.get("data", [{}])[0].get("ordId") if result.get("data") else None
            logging.info(f"网格订单成功: {symbol} {side} {operation} USDT金额: {usdt_amount:.2f}U 合约数量: {order_size}")
            return True, result, order_id
        else:
            logging.error(f"网格订单失败: {symbol} {side} {operation} - {result}")
            return False, result, None
            
    except Exception as e:
        logging.error(f"网格订单异常: {symbol} {side} {operation} - {e}")
        return False, None, None

def execute_grid_strategy_for_user(user_id):
    """为指定用户执行网格策略"""
    try:
        from models import User
        user = User.query.get(user_id)
        if not user:
            logging.error(f"用户 {user_id} 不存在")
            return False
        
        api_info = user.get_api_info()
        if not api_info['apiKey'] or not api_info['secretKey'] or not api_info['passphrase']:
            logging.error(f"用户 {user.username} 的API信息不完整")
            return False
        
        logging.info(f"🚀 开始为用户 {user.username} 执行网格策略...")
        logging.info(f"⏰ 执行时间: {get_beijing_time().strftime('%Y-%m-%d %H:%M:%S')} (北京时间)")
        
        # 获取收益率最低的三个持仓
        worst_positions = get_worst_performing_positions(user_id)
        
        if not worst_positions:
            logging.warning(f"⚠️  用户 {user.username} 没有找到需要处理的持仓")
            return True
        
        # 统计执行结果
        total_checked = len(worst_positions)
        triggered_count = 0
        executed_count = 0
        no_trigger_count = 0
        
        # 记录已处理的币种，避免重复操作
        processed_symbols = set()
        
        logging.info(f"📊 找到 {len(worst_positions)} 个最差表现持仓，开始逐一检查...")
        
        for i, pos in enumerate(worst_positions):
            symbol = pos['symbol']
            side = pos['side']
            position_10_1_usdt = pos['position_10_1_usdt']
            loss_1_price = pos['loss_1_price']
            profit_1_price = pos['profit_1_price']
            roi = pos['roi']
            strategy_id = pos.get('strategy_id', 0)
            grid_percentage = pos.get('grid_percentage', 0.1)
            margin_mode = pos.get('margin_mode', 'cross')
            leverage = pos.get('leverage', '10')
            
            # 检查是否已经处理过这个币种
            if symbol in processed_symbols:
                logging.info(f"⏭️  跳过重复币种: {symbol} (已处理)")
                continue
            
            processed_symbols.add(symbol)
            
            logging.info(f"\n🔍 处理第 {i+1}/{total_checked} 个策略: {symbol} ({side})")
            logging.info(f"   📊 策略ID: {strategy_id}, ROI: {roi:.4%}")
            logging.info(f"   💰 持仓金额: {position_10_1_usdt:.2f} USDT")
            logging.info(f"   📈 价格水平: 亏损 {loss_1_price:.6f}, 盈利 {profit_1_price:.6f}")
            logging.info(f"   ⚙️  网格参数: {grid_percentage*100}%, {margin_mode}, {leverage}x")
            
            # 获取最新价格
            latest_price = get_latest_price(symbol)
            if not latest_price:
                logging.error(f"❌ 无法获取 {symbol} 的最新价格，跳过")
                continue
            
            # 检查价格水平是否有效
            if loss_1_price is None or profit_1_price is None or loss_1_price == 0 or profit_1_price == 0:
                logging.warning(f"⚠️  {symbol} 价格水平无效，跳过操作")
                continue
            
            # 判断是否需要操作
            operation = None
            trigger_price = None
            operation_type = None
            
            if side == "long":
                if latest_price <= loss_1_price:
                    operation = "buy"  # 补仓
                    trigger_price = loss_1_price
                    operation_type = "补仓"
                    logging.info(f"🚨 触发补仓条件: 当前价格 {latest_price:.6f} <= 亏损价格 {loss_1_price:.6f}")
                elif latest_price >= profit_1_price:
                    operation = "sell"  # 止盈
                    trigger_price = profit_1_price
                    operation_type = "止盈"
                    logging.info(f"🎯 触发止盈条件: 当前价格 {latest_price:.6f} >= 盈利价格 {profit_1_price:.6f}")
            else:  # short
                if latest_price >= loss_1_price:
                    operation = "sell"  # 补仓
                    trigger_price = loss_1_price
                    operation_type = "补仓"
                    logging.info(f"🚨 触发补仓条件: 当前价格 {latest_price:.6f} >= 亏损价格 {loss_1_price:.6f}")
                elif latest_price <= profit_1_price:
                    operation = "buy"  # 止盈
                    trigger_price = profit_1_price
                    operation_type = "止盈"
                    logging.info(f"🎯 触发止盈条件: 当前价格 {latest_price:.6f} <= 盈利价格 {profit_1_price:.6f}")
            
            if operation:
                triggered_count += 1
                
                # 执行网格订单
                success, result, order_id = place_grid_order(
                    api_info['apiKey'], 
                    api_info['secretKey'], 
                    api_info['passphrase'],
                    symbol, 
                    side, 
                    operation, 
                    position_10_1_usdt
                )
                
                # 无论成功还是失败，只要触发了操作，都要更新价格水平
                new_loss_1_price, new_profit_1_price = calculate_new_price_levels(latest_price, side)
                
                # 记录操作时间戳，用于防重复
                operation_timestamp = get_beijing_time()
                
                if success:
                    executed_count += 1
                    
                    # 记录成功操作到数据库
                    data_service.record_grid_operation(
                        user_id=user_id,
                        strategy_id=strategy_id,  # 使用实际的策略ID
                        symbol=symbol,
                        side=side,
                        operation=operation,
                        order_side="buy" if operation == "buy" else "sell",
                        pos_side=side,
                        order_size=0,  # 这里可以计算实际数量
                        usdt_amount=position_10_1_usdt,
                        current_price=latest_price,
                        trigger_price=trigger_price,  # 使用正确的触发价格
                        loss_trigger_price=loss_1_price,  # 亏损触发价格
                        profit_trigger_price=profit_1_price,  # 盈利触发价格
                        order_id=order_id,
                        status="filled"
                    )
                    
                    logging.info(f"✅ 网格操作完成: {symbol} {side} {operation} 数量: {position_10_1_usdt:.2f} USDT")
                else:
                    # 记录失败的操作
                    data_service.record_grid_operation(
                        user_id=user_id,
                        strategy_id=strategy_id,  # 使用实际的策略ID
                        symbol=symbol,
                        side=side,
                        operation=operation,
                        order_side="buy" if operation == "buy" else "sell",
                        pos_side=side,
                        order_size=0,
                        usdt_amount=position_10_1_usdt,
                        current_price=latest_price,
                        trigger_price=trigger_price,  # 使用正确的触发价格
                        loss_trigger_price=loss_1_price,  # 亏损触发价格
                        profit_trigger_price=profit_1_price,  # 盈利触发价格
                        status="failed",
                        error_message=str(result) if result else "未知错误"
                    )
                    
                    logging.error(f"❌ 网格操作失败: {symbol} {side} {operation}")
                
                # 无论成功还是失败，都更新价格水平
                update_position_info_prices(user_id, symbol, latest_price, new_loss_1_price, new_profit_1_price)
                logging.info(f"🔄 已更新 {symbol} 的价格水平: 亏损价格 {new_loss_1_price:.6f}, 盈利价格 {new_profit_1_price:.6f}")
            else:
                # 详细记录没有触发条件的情况
                if side == "long":
                    logging.info(f"📊 {symbol} ({side}) - 未触发条件:")
                    logging.info(f"   当前价格: {latest_price:.6f}")
                    logging.info(f"   亏损触发价: {loss_1_price:.6f} (需要 ≤ {loss_1_price:.6f} 才补仓)")
                    logging.info(f"   盈利触发价: {profit_1_price:.6f} (需要 ≥ {profit_1_price:.6f} 才止盈)")
                    logging.info(f"   价格区间: {loss_1_price:.6f} < {latest_price:.6f} < {profit_1_price:.6f}")
                else:  # short
                    logging.info(f"📊 {symbol} ({side}) - 未触发条件:")
                    logging.info(f"   当前价格: {latest_price:.6f}")
                    logging.info(f"   亏损触发价: {loss_1_price:.6f} (需要 ≥ {loss_1_price:.6f} 才补仓)")
                    logging.info(f"   盈利触发价: {profit_1_price:.6f} (需要 ≤ {profit_1_price:.6f} 才止盈)")
                    logging.info(f"   价格区间: {profit_1_price:.6f} < {latest_price:.6f} < {loss_1_price:.6f}")
                
                # 记录到数据库
                data_service.record_grid_operation(
                    user_id=user_id,
                    strategy_id=strategy_id,  # 使用实际的策略ID
                    symbol=symbol,
                    side=side,
                    operation="no_trigger",
                    order_side="none",
                    pos_side=side,
                    order_size=0,
                    usdt_amount=position_10_1_usdt,
                    current_price=latest_price,
                    trigger_price=0,  # 没有触发价格
                    loss_trigger_price=loss_1_price,  # 亏损触发价格
                    profit_trigger_price=profit_1_price,  # 盈利触发价格
                    order_id="",
                    status="no_trigger",
                    error_message=f"价格在正常范围内，未触发补仓或止盈条件"
                )
                
                # 不触发操作时，只更新当前价格，不更新价格水平
                update_position_info_prices(user_id, symbol, latest_price)
                no_trigger_count += 1
        
        # 记录执行结果统计
        logging.info(f"✅ 用户 {user.username} 的网格策略执行完成")
        logging.info(f"📈 执行统计:")
        logging.info(f"   总检查数量: {total_checked}")
        logging.info(f"   触发条件数量: {triggered_count}")
        logging.info(f"   成功执行数量: {executed_count}")
        logging.info(f"   未触发数量: {no_trigger_count}")
        logging.info(f"   执行成功率: {(executed_count/triggered_count*100):.1f}%" if triggered_count > 0 else "   执行成功率: N/A")
        
        # 记录执行结果到数据库
        try:
            if no_trigger_count > 0:
                data_service.log_system_event(
                    'GRID_STRATEGY', 'INFO', 
                    f'网格策略执行完成 - 检查: {total_checked}, 触发: {triggered_count}, 执行: {executed_count}, 未触发补仓: {no_trigger_count}',
                    user_id=user_id
                )
            else:
                data_service.log_system_event(
                    'GRID_STRATEGY', 'INFO', 
                    f'网格策略执行完成 - 检查: {total_checked}, 触发: {triggered_count}, 执行: {executed_count}',
                    user_id=user_id
                )
        except Exception as log_error:
            logging.error(f"记录执行结果日志失败: {log_error}")
        
        return True
        
    except Exception as e:
        logging.error(f"执行网格策略时发生错误: {e}")
        return False

def update_position_info_prices(user_id, symbol, current_price, loss_1_price=None, profit_1_price=None):
    """更新仓位信息表中的价格字段"""
    try:
        from models import PositionInfo
        from app import db
        
        # 查找对应的仓位信息记录
        position_info = PositionInfo.query.filter_by(
            user_id=user_id,
            symbol=symbol
        ).first()
        
        if not position_info:
            logging.warning(f"未找到 {symbol} 的仓位信息记录")
            return False
        
        # 更新价格信息
        position_info.current_price = current_price
        position_info.update_time = datetime.now()
        
        # 如果提供了新的价格水平，则更新
        if loss_1_price is not None and profit_1_price is not None:
            position_info.loss_1_price = loss_1_price
            position_info.profit_1_price = profit_1_price
            logging.info(f"更新仓位信息: {symbol} 当前价格: {current_price:.6f}, 亏损价格: {loss_1_price:.6f}, 盈利价格: {profit_1_price:.6f}")
        else:
            logging.info(f"更新仓位信息: {symbol} 当前价格: {current_price:.6f}")
        
        db.session.commit()
        return True
        
    except Exception as e:
        logging.error(f"更新仓位信息失败: {symbol} - {e}")
        db.session.rollback()
        return False

def print_strategy_summary(user_id):
    """打印策略摘要"""
    try:
        positions = data_service.get_position_info(user_id)
        if not positions:
            print("暂无持仓数据")
            return
        
        # 按收益率排序，取最差的5个
        worst_positions = sorted(positions, key=lambda x: x['roi'])[:5]
        
        print("\n" + "="*80)
        print("亏损币种网格策略 - 最差表现持仓")
        print("="*80)
        print(f"{'排名':<4} {'币种':<15} {'方向':<6} {'收益率':<10} {'10%持仓':<12} {'当前价格':<12}")
        print("-"*80)
        
        for pos in worst_positions:
            symbol = pos['symbol']
            side = pos['side']
            roi_rank = pos['roi_rank']
            roi = pos['roi']
            position_10_1_usdt = pos['position_10_1_usdt']
            current_price = pos['current_price']
            
            print(f"{roi_rank:<4} {symbol:<15} {side:<6} {roi:<10.4%} {position_10_1_usdt:<12.2f} {current_price:<12.6f}")
        
        print("="*80)
        
    except Exception as e:
        logging.error(f"打印策略摘要失败: {e}")

def execute_grid_strategy():
    """执行网格策略 - 为所有用户"""
    logging.info("开始执行亏损币种网格策略...")
    
    try:
        from models import User
        
        # 获取所有配置了API的用户
        users = User.query.filter(User.api_key.isnot(None)).all()
        
        for user in users:
            if not user.is_admin:  # 跳过管理员用户
                print_strategy_summary(user.id)
                execute_grid_strategy_for_user(user.id)
        
        logging.info("亏损币种网格策略执行完成")
        
    except Exception as e:
        logging.error(f"执行网格策略时发生错误: {e}")

if __name__ == "__main__":
    # 测试用 - 执行网格策略
    execute_grid_strategy()
