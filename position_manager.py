"""
仓位管理模块
基于用户提供的脚本改造，适配当前系统的SQLite数据库
"""

import requests
import hmac
import base64
import json
from datetime import datetime, timezone
import logging
from data_service import data_service
from models import db

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data/logs/position_update.log', encoding='utf-8'),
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

def get_all_positions(api_key, secret_key, passphrase):
    """获取所有仓位信息"""
    url = f"{BASE_URL}/api/v5/account/positions"
    headers = generate_okx_headers(api_key, secret_key, passphrase, "GET", "/api/v5/account/positions")
    
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        data = resp.json()
        
        if data.get("code") == "0":
            positions = []
            for position in data.get("data", []):
                # 只获取有持仓的仓位
                pos_size = position.get("pos", "0")
                if pos_size and float(pos_size) != 0:
                    try:
                        # 使用notionalUsd作为持仓价值，imr作为保证金
                        notional_usd = position.get("notionalUsd", "0")
                        position_value = float(notional_usd) if notional_usd else 0.0
                        
                        imr = position.get("imr", "0")
                        margin_value = float(imr) if imr else 0.0
                        
                        positions.append({
                            "symbol": position.get("instId"),
                            "side": position.get("posSide"),  # long 或 short
                            "position_usdt": position_value,  # 持仓价值（USDT）
                            "avg_entry_price": float(position.get("avgPx", "0")),  # 平均开仓价
                            "unrealized_pnl": float(position.get("upl", "0")),  # 未实现盈亏
                            "margin_used": margin_value,  # 保证金（使用imr）
                            "leverage": position.get("lever", "1"),  # 杠杆倍数
                            "pos_id": position.get("posId", ""),  # 持仓ID
                            "pos_size": float(pos_size)  # 持仓数量（用于调试）
                        })
                    except (ValueError, TypeError) as e:
                        logging.warning(f"跳过持仓数据转换错误: {position.get('instId', 'unknown')} - {e}")
                        continue
            return positions
        else:
            logging.error(f"获取仓位失败: {data}")
            return []
            
    except Exception as e:
        logging.error(f"获取仓位异常: {e}")
        return []

def calculate_roi(avg_entry_price, current_price, side):
    """计算收益率"""
    try:
        if side == "long":
            roi = (current_price - avg_entry_price) / avg_entry_price
        else:  # short
            roi = (avg_entry_price - current_price) / avg_entry_price
        return round(roi, 6)
    except:
        return 0

def calculate_price_levels(avg_entry_price, side):
    """计算亏损1%和盈利1%的价格"""
    try:
        if side == "long":
            loss_1_price = avg_entry_price * 0.99  # 亏损1%
            profit_1_price = avg_entry_price * 1.01  # 盈利1%
        else:  # short
            loss_1_price = avg_entry_price * 1.01  # 亏损1%
            profit_1_price = avg_entry_price * 0.99  # 盈利1%
        return loss_1_price, profit_1_price
    except:
        return None, None

def update_position_info(user_id, api_key, secret_key, passphrase):
    """更新持仓信息到数据库"""
    try:
        # 获取所有持仓
        positions = get_all_positions(api_key, secret_key, passphrase)
        logging.info(f"获取到 {len(positions)} 个持仓")
        
        # 清空现有数据
        data_service.clear_position_info(user_id)
        logging.info("已清空 position_info 表")
        
        # 计算收益率排名
        position_roi_list = []
        for pos in positions:
            current_price = get_latest_price(pos["symbol"])
            if current_price:
                roi = calculate_roi(pos["avg_entry_price"], current_price, pos["side"])
                position_roi_list.append((pos, roi))
        
        # 按收益率排序（从高到低）
        position_roi_list.sort(key=lambda x: x[1], reverse=True)
        
        # 更新数据库
        for rank, (pos, roi) in enumerate(position_roi_list, 1):
            current_price = get_latest_price(pos["symbol"])
            if not current_price:
                continue
                
            # 计算持仓价值
            position_usdt_value = pos["position_usdt"]
            
            # 计算价格水平
            loss_1_price, profit_1_price = calculate_price_levels(pos["avg_entry_price"], pos["side"])
            
            # 计算持仓数量的十分之一
            position_10_1_value = position_usdt_value / 10.0
            
            # 准备数据
            position_data = {
                'symbol': pos["symbol"],
                'side': pos["side"],
                'position_usdt': position_usdt_value,
                'position_10_1_usdt': position_10_1_value,
                'avg_entry_price': pos["avg_entry_price"],
                'current_price': current_price,
                'loss_1_price': loss_1_price or 0,
                'profit_1_price': profit_1_price or 0,
                'unrealized_pnl': pos["unrealized_pnl"],
                'margin_used': pos["margin_used"],
                'leverage': pos["leverage"],
                'roi': roi,
                'roi_rank': rank,
                'pos_id': pos["pos_id"],
                'pos_size': pos["pos_size"]
            }
            
            # 保存到数据库
            data_service.save_position_info(user_id, position_data)
            
            logging.info(f"更新持仓: {pos['symbol']} {pos['side']} "
                        f"持仓价值: {position_usdt_value:.2f}U 十分之一: {position_10_1_value:.2f}U "
                        f"保证金: {pos['margin_used']:.2f}U 价格: {current_price:.6f} ROI: {roi:.4%} 排名: {rank}")
        
        logging.info(f"成功更新 {len(position_roi_list)} 个持仓信息")
        return True
        
    except Exception as e:
        logging.error(f"更新持仓信息失败: {e}")
        return False

def get_position_summary_for_user(user_id):
    """获取用户持仓摘要"""
    try:
        summary = data_service.get_position_summary(user_id)
        positions = data_service.get_position_info(user_id)
        
        print("\n" + "="*100)
        print("持仓信息摘要")
        print("="*100)
        print(f"{'排名':<4} {'币种':<15} {'方向':<6} {'持仓价值':<12} {'十分之一':<12} {'当前价格':<12} {'收益率':<10} {'未实现盈亏':<12}")
        print("-"*100)
        
        total_pnl = 0
        for pos in positions:
            total_pnl += pos['unrealized_pnl']
            
            print(f"{pos['roi_rank']:<4} {pos['symbol']:<15} {pos['side']:<6} {pos['position_usdt']:<12.2f} {pos['position_10_1_usdt']:<12.2f} "
                  f"{pos['current_price']:<12.6f} {pos['roi']:<10.4%} {pos['unrealized_pnl']:<12.4f}")
        
        print("-"*80)
        print(f"总持仓数量: {summary['total_positions']}")
        print(f"总未实现盈亏: {total_pnl:.4f} USDT")
        print("="*80)
        
        return summary
        
    except Exception as e:
        logging.error(f"获取持仓摘要失败: {e}")
        return {}

def update_user_positions(user_id):
    """更新指定用户的持仓信息"""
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
        
        logging.info(f"开始更新用户 {user.username} 的持仓信息...")
        
        # 更新持仓信息
        success = update_position_info(
            user_id, 
            api_info['apiKey'], 
            api_info['secretKey'], 
            api_info['passphrase']
        )
        
        if success:
            # 打印摘要
            get_position_summary_for_user(user_id)
            logging.info(f"用户 {user.username} 的持仓信息更新完成")
            return True
        else:
            logging.error(f"用户 {user.username} 的持仓信息更新失败")
            return False
        
    except Exception as e:
        logging.error(f"更新用户持仓信息时发生错误: {e}")
        return False

if __name__ == "__main__":
    # 测试用 - 更新所有用户的持仓信息
    from models import User
    
    users = User.query.filter(User.api_key.isnot(None)).all()
    for user in users:
        if not user.is_admin:  # 跳过管理员用户
            update_user_positions(user.id)
