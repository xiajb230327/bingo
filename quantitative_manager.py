#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
量化信息管理模块
基于用户提供的样例脚本改造，适配当前系统
"""

import requests
import logging
from datetime import datetime, timezone, timedelta
from data_service import data_service, get_beijing_time

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('quantitative.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

# === 配置项 ===
BASE_URL = "https://www.okx.com"
API_PATH = "/api/v5/market/tickers"
INST_TYPE = "SWAP"
QUOTE_CURRENCY = "USDT"
TOP_N = 50
VOLUME_PERIOD = "24h"

def get_market_data():
    """获取市场数据"""
    logging.info("正在获取市场数据...")
    
    try:
        # 1. 获取行情数据
        resp = requests.get(f"{BASE_URL}/api/v5/market/tickers?instType={INST_TYPE}")
        resp.raise_for_status()
        tickers = resp.json()["data"]
        logging.info(f"获取到 {len(tickers)} 个交易对")

        # 2. 获取持仓量数据
        oi_resp = requests.get(f"{BASE_URL}/api/v5/public/open-interest?instType={INST_TYPE}")
        oi_resp.raise_for_status()
        oi_data = {}
        for item in oi_resp.json()["data"]:
            try:
                oi_data[item["instId"]] = float(item.get("oiCcy", 0) or 0)
            except (ValueError, TypeError):
                oi_data[item["instId"]] = 0
        logging.info(f"获取到 {len(oi_data)} 个持仓量数据")

        return tickers, oi_data
        
    except requests.RequestException as e:
        logging.error(f"获取市场数据失败: {e}")
        return None, None
    except Exception as e:
        logging.error(f"处理市场数据失败: {e}")
        return None, None

def process_rankings(tickers, oi_data):
    """处理各种榜单"""
    try:
        # 3. 交易量榜单（按volCcy24h排序）
        volm_list = []
        for item in tickers:
            if not item["instId"].endswith("-USDT-SWAP"):
                continue
            try:
                volccy = float(item.get("volCcy24h", 0) or 0)
                volm_list.append((item["instId"], volccy))
            except (ValueError, TypeError):
                continue
        volm_list = sorted(volm_list, key=lambda x: x[1], reverse=True)[:TOP_N]

        # 4. 持仓量榜单（按oiCcy排序）
        oi_list = sorted(
            [(instId, oi_data[instId]) for instId in oi_data if instId.endswith("-USDT-SWAP")],
            key=lambda x: x[1], reverse=True
        )[:TOP_N]

        # 5. 波动量榜单（波动率×成交额排序）
        volatility_list = []
        for item in tickers:
            if not item["instId"].endswith("-USDT-SWAP"):
                continue
            try:
                high = float(item.get("high24h", 0) or 0)
                low = float(item.get("low24h", 0) or 0)
                volccy = float(item.get("volCcy24h", 0) or 0)
                if low > 0:
                    volatility = ((high - low) / low) * 100
                    score = volatility * volccy
                    volatility_list.append((item["instId"], score))
            except (ValueError, TypeError):
                continue
        volatility_list = sorted(volatility_list, key=lambda x: x[1], reverse=True)[:TOP_N]

        return volm_list, oi_list, volatility_list
        
    except Exception as e:
        logging.error(f"处理榜单数据失败: {e}")
        return [], [], []

def merge_rankings(volm_list, oi_list, volatility_list, tickers):
    """合并榜单并去重"""
    try:
        # 6. 合并去重，用字符串表示出现在哪些榜单
        symbol_to_type = {}
        oi_symbols = [symbol for symbol, _ in oi_list]
        vol_symbols = [symbol for symbol, _ in volatility_list]
        volm_symbols = [symbol for symbol, _ in volm_list]

        all_symbols = list(set(oi_symbols + vol_symbols + volm_symbols))

        for symbol in all_symbols:
            volume_str = ""
            if symbol in oi_symbols:
                volume_str += "1"
            if symbol in vol_symbols:
                volume_str += "2"
            if symbol in volm_symbols:
                volume_str += "3"
            symbol_to_type[symbol] = volume_str

        # 强制补充特定币种
        for must_symbol in ["COOKIE-USDT-SWAP"]:
            if must_symbol not in symbol_to_type:
                symbol_to_type[must_symbol] = "3"

        # 创建详细的数据列表
        currency_data = []
        ticker_dict = {item["instId"]: item for item in tickers}
        
        for symbol, volume_type in symbol_to_type.items():
            ticker = ticker_dict.get(symbol, {})
            
            # 计算波动率
            volatility = 0
            try:
                high = float(ticker.get("high24h", 0) or 0)
                low = float(ticker.get("low24h", 0) or 0)
                if low > 0:
                    volatility = ((high - low) / low) * 100
            except (ValueError, TypeError):
                pass
            
            currency_data.append({
                'symbol': symbol,
                'volume_type': volume_type,
                'volume_24h': float(ticker.get("volCcy24h", 0) or 0),
                'open_interest': oi_data.get(symbol, 0),
                'volatility': volatility,
                'high_24h': float(ticker.get("high24h", 0) or 0),
                'low_24h': float(ticker.get("low24h", 0) or 0),
                'last_price': float(ticker.get("last", 0) or 0),
                'change_24h': float(ticker.get("chg24h", 0) or 0)
            })

        return currency_data
        
    except Exception as e:
        logging.error(f"合并榜单数据失败: {e}")
        return []

def get_trading_currencies(user_id):
    """获取交易币种数据 - 主函数"""
    logging.info(f"=== 开始为用户 {user_id} 获取交易币种数据 ===")
    
    try:
        # 获取市场数据
        tickers, oi_data = get_market_data()
        if not tickers or not oi_data:
            logging.error("获取市场数据失败")
            return False
        
        # 处理榜单
        volm_list, oi_list, volatility_list = process_rankings(tickers, oi_data)
        if not volm_list and not oi_list and not volatility_list:
            logging.error("处理榜单数据失败")
            return False
        
        # 合并榜单
        currency_data = merge_rankings(volm_list, oi_list, volatility_list, tickers)
        if not currency_data:
            logging.error("合并榜单数据失败")
            return False
        
        # 保存到数据库
        success = data_service.save_currency_volume_data(user_id, currency_data)
        if not success:
            logging.error("保存币种数据到数据库失败")
            return False
        
        # 输出结果
        logging.info(f"=== 处理完成 ===")
        logging.info(f"合并后共 {len(currency_data)} 个币种")
        logging.info(f"持仓量榜单: {len(oi_list)}，波动量榜单: {len(volatility_list)}，交易量榜单: {len(volm_list)}")
        logging.info("volume字段含义: 1=持仓量, 2=波动量, 3=交易量, 123=三个榜单都有")
        
        logging.info("前10个币种:")
        for i, data in enumerate(currency_data[:10]):
            logging.info(f"{i+1}. {data['symbol']}: {data['volume_type']}")
        
        return True
        
    except Exception as e:
        logging.error(f"获取交易币种数据失败: {e}")
        return False

def get_currency_indicators(user_id):
    """获取币种技术指标数据"""
    logging.info(f"=== 开始为用户 {user_id} 获取币种指标数据 ===")
    
    try:
        # 这里可以实现技术指标计算逻辑
        # 目前返回模拟数据
        indicator_data = [
            {
                'symbol': 'BTC-USDT-SWAP',
                'current_price': 45000.0,
                'change_24h': 2.5,
                'volume_24h': 1000000.0,
                'rsi': 65.5,
                'macd': 0.0012,
                'bollinger_upper': 46000.0,
                'bollinger_middle': 45000.0,
                'bollinger_lower': 44000.0,
                'bollinger': 0.5,
                'ma_5': 44800.0,
                'ma_10': 44500.0,
                'ma_20': 44000.0,
                'ma_50': 43000.0
            }
        ]
        
        # 保存到数据库
        success = data_service.save_currency_indicator_data(user_id, indicator_data)
        if success:
            logging.info(f"成功保存 {len(indicator_data)} 个币种指标数据")
            return True
        else:
            logging.error("保存指标数据失败")
            return False
            
    except Exception as e:
        logging.error(f"获取币种指标数据失败: {e}")
        return False

def execute_trading_orders(user_id):
    """执行交易订单"""
    logging.info(f"=== 开始为用户 {user_id} 执行交易订单 ===")
    
    try:
        # 获取用户的交易币种列表
        trading_currencies = data_service.get_trading_currencies(user_id)
        if not trading_currencies:
            logging.warning("用户没有配置交易币种")
            return False
        
        # 这里可以实现实际的交易逻辑
        # 目前返回模拟数据
        order_data = {
            'symbol': 'BTC-USDT-SWAP',
            'side': 'buy',
            'order_type': 'market',
            'size': 0.001,
            'status': 'filled',
            'strategy': 'grid'
        }
        
        # 保存订单到数据库
        success = data_service.save_quantitative_order(user_id, order_data)
        if success:
            logging.info("交易订单执行成功")
            return True
        else:
            logging.error("保存交易订单失败")
            return False
            
    except Exception as e:
        logging.error(f"执行交易订单失败: {e}")
        return False

def execute_take_profit(user_id):
    """执行止盈操作"""
    logging.info(f"=== 开始为用户 {user_id} 执行止盈操作 ===")
    
    try:
        # 这里可以实现止盈逻辑
        # 目前返回模拟数据
        take_profit_data = {
            'symbol': 'BTC-USDT-SWAP',
            'position_size': 0.001,
            'avg_price': 44000.0,
            'current_price': 45000.0,
            'take_profit_price': 46000.0,
            'roi': 2.27,
            'status': 'pending'
        }
        
        # 保存止盈订单到数据库
        success = data_service.save_take_profit_order(user_id, take_profit_data)
        if success:
            logging.info("止盈操作执行成功")
            return True
        else:
            logging.error("保存止盈订单失败")
            return False
            
    except Exception as e:
        logging.error(f"执行止盈操作失败: {e}")
        return False

if __name__ == "__main__":
    # 测试功能
    test_user_id = 1
    get_trading_currencies(test_user_id)
