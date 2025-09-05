"""
OKX API 集成模块
用于获取真实的账户资产信息
"""

import requests
import time
import hmac
import hashlib
import base64
import json
from typing import Dict, List, Optional
from datetime import datetime, timezone

class OKXAPI:
    def __init__(self, api_key: str, secret_key: str, passphrase: str, sandbox: bool = False):
        """
        初始化OKX API客户端
        
        Args:
            api_key: API密钥
            secret_key: 密钥
            passphrase: API密码
            sandbox: 是否使用沙盒环境
        """
        self.api_key = api_key
        self.secret_key = secret_key
        self.passphrase = passphrase
        
        if sandbox:
            self.base_url = "https://www.okx.com" # Sandbox URL might be different, using main for now
        else:
            self.base_url = "https://www.okx.com"
    
    def _get_timestamp(self) -> str:
        """获取ISO格式的时间戳 - 修复为正确的格式"""
        # 使用与用户脚本相同的时间戳格式
        return datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
    
    def _sign(self, timestamp: str, method: str, request_path: str, body: str = '') -> str:
        """
        生成签名 - 修复为正确的签名方式
        
        Args:
            timestamp: ISO格式时间戳
            method: HTTP方法
            request_path: 请求路径
            body: 请求体
            
        Returns:
            签名字符串
        """
        message = f"{timestamp}{method.upper()}{request_path}{body}"
        mac = hmac.new(
            bytes(self.secret_key, encoding='utf8'),
            bytes(message, encoding='utf-8'),
            digestmod='sha256'
        )
        return base64.b64encode(mac.digest()).decode()
    
    def _request(self, method: str, request_path: str, params: Dict = None, body: Dict = None) -> Dict:
        """
        发送API请求
        
        Args:
            method: HTTP方法
            request_path: 请求路径
            params: URL参数
            body: 请求体
            
        Returns:
            API响应数据
        """
        timestamp = self._get_timestamp()
        
        # 构建完整URL
        url = self.base_url + request_path
        if params:
            query_string = '&'.join([f"{k}={v}" for k, v in params.items()])
            url += '?' + query_string
        
        # 准备请求体
        body_str = ''
        if body:
            body_str = json.dumps(body)
        
        # 生成签名
        signature = self._sign(timestamp, method, request_path, body_str)
        
        # 设置请求头
        headers = {
            'OK-ACCESS-KEY': self.api_key,
            'OK-ACCESS-SIGN': signature,
            'OK-ACCESS-TIMESTAMP': timestamp,
            'OK-ACCESS-PASSPHRASE': self.passphrase,
            'Content-Type': 'application/json'
        }
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, headers=headers, json=body, timeout=10)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            print(f"API请求失败: {e}")
            return {"error": str(e)}
        except json.JSONDecodeError as e:
            print(f"JSON解析失败: {e}")
            return {"error": "Invalid JSON response"}
    
    def get_account_balance(self) -> Dict:
        """
        获取账户余额信息
        
        Returns:
            账户余额数据
        """
        # 使用正确的API端点获取账户余额
        # 这个端点返回账户中所有币种的余额信息
        return self._request('GET', '/api/v5/account/balance')
    
    def get_account_positions(self) -> Dict:
        """
        获取账户持仓信息
        
        Returns:
            持仓数据
        """
        return self._request('GET', '/api/v5/account/positions')
    
    def get_account_ticker_balance(self) -> Dict:
        """
        获取账户余额信息（包含市值）
        
        Returns:
            账户余额数据
        """
        # 使用ticker balance端点获取更完整的余额信息
        return self._request('GET', '/api/v5/account/ticker-balance')
    
    def get_account_risk_state(self) -> Dict:
        """
        获取账户风险状态
        
        Returns:
            账户风险状态数据
        """
        # 获取账户风险状态，包括保证金率等信息
        return self._request('GET', '/api/v5/account/risk-state')
    
    def get_account_config(self) -> Dict:
        """
        获取账户配置信息
        
        Returns:
            账户配置数据
        """
        # 获取账户配置，包括杠杆等信息
        return self._request('GET', '/api/v5/account/config')
    
    def get_account_trades(self, limit: int = 100) -> Dict:
        """
        获取账户交易历史
        
        Args:
            limit: 返回记录数量限制
            
        Returns:
            交易历史数据
        """
        params = {'limit': limit}
        return self._request('GET', '/api/v5/account/trades', params=params)
    
    def get_account_bills(self, limit: int = 100) -> Dict:
        """
        获取账户账单流水
        
        Args:
            limit: 返回记录数量限制
            
        Returns:
            账单流水数据
        """
        params = {'limit': limit}
        return self._request('GET', '/api/v5/account/bills', params=params)
    
    def get_ticker(self, symbol: str) -> Dict:
        """
        获取产品行情信息
        
        Args:
            symbol: 产品ID，如 BTC-USDT
            
        Returns:
            行情数据
        """
        params = {'instId': symbol}
        return self._request('GET', '/api/v5/market/ticker', params=params)

def format_okx_balance_data(api_response: Dict, risk_response: Dict = None, config_response: Dict = None, positions_response: Dict = None) -> Dict:
    """
    格式化OKX API返回的余额数据
    
    Args:
        api_response: OKX API响应数据
        risk_response: OKX API风险状态响应数据
        config_response: OKX API账户配置响应数据
        positions_response: OKX API持仓响应数据
        
    Returns:
        格式化后的资产数据
    """
    try:
        if 'code' in api_response and api_response['code'] != '0':
            return {
                'error': api_response.get('msg', 'API请求失败'),
                'totalBalance': 0,
                'totalEquity': 0,
                'floatingPnL': 0,
                'availableBalance': 0,
                'maintenanceMarginRate': 0,
                'currentLeverage': 1,
                'riskLevel': '未知',
                'assets': []
            }
        
        data = api_response.get('data', [])
        if not data:
            return {
                'error': '无账户数据',
                'totalBalance': 0,
                'totalEquity': 0,
                'floatingPnL': 0,
                'availableBalance': 0,
                'maintenanceMarginRate': 0,
                'currentLeverage': 1,
                'riskLevel': '未知',
                'assets': []
            }
        
        account_data = data[0]
        
        # 计算总资产
        total_balance = 0
        total_equity = 0
        total_available = 0
        total_floating_pnl = 0
        assets = []
        
        for detail in account_data.get('details', []):
            currency = detail.get('ccy', '')
            balance = float(detail.get('bal', '0'))
            equity = float(detail.get('eq', '0'))
            available = float(detail.get('availBal', '0'))
            frozen = float(detail.get('frozenBal', '0'))
            
            # 计算浮动盈亏（如果有持仓）
            floating_pnl = float(detail.get('upl', '0'))
            
            total_balance += balance
            total_equity += equity
            total_available += available
            total_floating_pnl += floating_pnl
            
            assets.append({
                'currency': currency,
                'equity': equity,
                'floatingPnL': floating_pnl,
                'balance': balance,
                'occupied': frozen,
                'available': available
            })
        
        # 从持仓数据获取保证金率和杠杆信息
        maintenance_margin_rate = 0
        current_leverage = 1
        
        if positions_response and 'code' in positions_response and positions_response['code'] == '0':
            positions_data = positions_response.get('data', [])
            if positions_data:
                # 使用第一个持仓的数据作为账户级别的保证金率和杠杆
                first_position = positions_data[0]
                mgn_ratio = first_position.get('mgnRatio', '0')
                lever = first_position.get('lever', '1')
                
                if mgn_ratio:
                    maintenance_margin_rate = float(mgn_ratio) * 100  # 转换为百分比
                if lever:
                    current_leverage = float(lever)
                
                print(f"从持仓数据获取 - 保证金率: {maintenance_margin_rate}%, 杠杆: {current_leverage}")
        
        # 计算风险等级
        if total_equity > 0:
            margin_ratio = (total_available / total_equity) * 100
            if margin_ratio > 80:
                risk_level = '低风险'
            elif margin_ratio > 50:
                risk_level = '中风险'
            else:
                risk_level = '高风险'
        else:
            margin_ratio = 0
            risk_level = '未知'
        
        return {
            'totalBalance': total_equity,  # 总余额等于总权益
            'totalEquity': total_equity,
            'floatingPnL': total_floating_pnl,  # 使用累计的浮动盈亏
            'availableBalance': total_available,
            'maintenanceMarginRate': maintenance_margin_rate,
            'currentLeverage': current_leverage,
            'riskLevel': risk_level,
            'assets': assets
        }
        
    except Exception as e:
        print(f"数据格式化失败: {e}")
        return {
            'error': f'数据格式化失败: {str(e)}',
            'totalBalance': 0,
            'totalEquity': 0,
            'floatingPnL': 0,
            'availableBalance': 0,
            'maintenanceMarginRate': 0,
            'currentLeverage': 1,
            'riskLevel': '未知',
            'assets': []
        }

# 测试函数
def test_okx_api():
    """测试OKX API连接"""
    # 这里需要填入你的真实API信息
    api_key = "your_api_key"
    secret_key = "your_secret_key"
    passphrase = "your_passphrase"
    
    if api_key == "your_api_key":
        print("请先填入真实的API信息")
        return
    
    try:
        okx = OKXAPI(api_key, secret_key, passphrase)
        
        # 测试获取账户余额
        print("获取账户余额...")
        balance_response = okx.get_account_balance()
        print(f"余额响应: {json.dumps(balance_response, indent=2)}")
        
        # 格式化数据
        formatted_data = format_okx_balance_data(balance_response)
        print(f"格式化后数据: {json.dumps(formatted_data, indent=2)}")
        
    except Exception as e:
        print(f"测试失败: {e}")

if __name__ == "__main__":
    test_okx_api()
