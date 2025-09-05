"""
系统配置文件
"""

import os
from typing import Dict, Any

class Config:
    """基础配置类"""
    
    # Flask配置
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-here-change-in-production'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///trading_system.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # OKX API配置
    OKX_API_BASE_URL = os.environ.get('OKX_API_BASE_URL') or 'https://www.okx.com'
    OKX_SANDBOX_URL = os.environ.get('OKX_SANDBOX_URL') or 'https://www.okx.com'
    
    # 系统配置
    DEBUG = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
    HOST = os.environ.get('HOST', '0.0.0.0')
    PORT = int(os.environ.get('PORT', 8080))
    
    # 安全配置
    SESSION_COOKIE_SECURE = os.environ.get('SESSION_COOKIE_SECURE', 'False').lower() == 'true'
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    
    # 日志配置
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
    LOG_FILE = os.environ.get('LOG_FILE', 'trading_system.log')
    
    @staticmethod
    def init_app(app):
        """初始化应用配置"""
        pass

class DevelopmentConfig(Config):
    """开发环境配置"""
    DEBUG = True
    OKX_API_BASE_URL = 'https://www.okx.com'  # 开发环境使用主网

class ProductionConfig(Config):
    """生产环境配置"""
    DEBUG = False
    SESSION_COOKIE_SECURE = True
    
    @classmethod
    def init_app(cls, app):
        Config.init_app(app)
        
        # 生产环境日志配置
        import logging
        from logging.handlers import RotatingFileHandler
        
        if not app.debug and not app.testing:
            if not os.path.exists('logs'):
                os.mkdir('logs')
            
            file_handler = RotatingFileHandler(
                'logs/trading_system.log', 
                maxBytes=10240000, 
                backupCount=10
            )
            file_handler.setFormatter(logging.Formatter(
                '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
            ))
            file_handler.setLevel(logging.INFO)
            app.logger.addHandler(file_handler)
            
            app.logger.setLevel(logging.INFO)
            app.logger.info('Trading System startup')

class TestingConfig(Config):
    """测试环境配置"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False

# 配置字典
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}

def get_config(config_name: str = None) -> Config:
    """
    获取配置对象
    
    Args:
        config_name: 配置名称
        
    Returns:
        配置对象
    """
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'default')
    
    return config.get(config_name, config['default'])

# OKX API相关配置
OKX_CONFIG = {
    'api_version': 'v5',
    'endpoints': {
        'account_balance': '/api/v5/account/balance',
        'account_positions': '/api/v5/account/positions',
        'account_trades': '/api/v5/account/trades',
        'account_bills': '/api/v5/account/bills',
        'market_ticker': '/api/v5/market/ticker',
        'market_klines': '/api/v5/market/candles',
        'trade_order': '/api/v5/trade/order',
        'trade_batch_orders': '/api/v5/trade/batch-orders',
        'trade_cancel_order': '/api/v5/trade/cancel-order',
        'trade_cancel_batch_orders': '/api/v5/trade/cancel-batch-orders',
        'trade_orders_pending': '/api/v5/trade/orders-pending',
        'trade_orders_history': '/api/v5/trade/orders-history',
        'trade_fills_history': '/api/v5/trade/fills-history',
    },
    'rate_limits': {
        'requests_per_second': 20,
        'requests_per_minute': 1200,
    },
    'supported_currencies': [
        'USDT', 'BTC', 'ETH', 'BNB', 'ADA', 'DOT', 'LINK', 'LTC', 'BCH', 'XRP'
    ],
    'supported_instruments': [
        'SPOT', 'MARGIN', 'SWAP', 'FUTURES', 'OPTION'
    ]
}

def get_okx_endpoint(endpoint_name: str) -> str:
    """
    获取OKX API端点
    
    Args:
        endpoint_name: 端点名称
        
    Returns:
        完整的API端点URL
    """
    base_url = config['default'].OKX_API_BASE_URL
    endpoint = OKX_CONFIG['endpoints'].get(endpoint_name, '')
    
    if endpoint:
        return base_url + endpoint
    else:
        raise ValueError(f"Unknown endpoint: {endpoint_name}")

def validate_okx_config(api_key: str, secret_key: str, passphrase: str) -> Dict[str, Any]:
    """
    验证OKX API配置
    
    Args:
        api_key: API密钥
        secret_key: 密钥
        passphrase: API密码
        
    Returns:
        验证结果
    """
    errors = []
    
    if not api_key or len(api_key) < 10:
        errors.append("API密钥长度不足")
    
    if not secret_key or len(secret_key) < 10:
        errors.append("Secret密钥长度不足")
    
    if not passphrase or len(passphrase) < 6:
        errors.append("Passphrase长度不足")
    
    return {
        'valid': len(errors) == 0,
        'errors': errors
    }
