#!/usr/bin/env python3
"""
数据库管理脚本
用于初始化、备份、清理和导出数据
"""

import os
import sys
import shutil
import json
from datetime import datetime, timedelta
import argparse

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from models import init_db, cleanup_old_data, backup_database, export_user_data
from data_service import data_service
from flask import Flask

def create_app():
    """创建Flask应用实例"""
    app = Flask(__name__)
    
    # 使用绝对路径
    current_dir = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(current_dir, 'data', 'db', 'trading_system.db')
    
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # 初始化数据库
    from models import db
    db.init_app(app)
    
    return app

def init_database():
    """初始化数据库"""
    print("🚀 开始初始化数据库...")
    
    app = create_app()
    with app.app_context():
        try:
            init_db(app)
            print("✅ 数据库初始化完成")
            return True
        except Exception as e:
            print(f"❌ 数据库初始化失败: {e}")
            return False

def backup_database_cmd():
    """备份数据库"""
    print("💾 开始备份数据库...")
    
    # 创建备份目录
    backup_dir = "data/backups"
    os.makedirs(backup_dir, exist_ok=True)
    
    # 生成备份文件名
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_filename = f"trading_system_backup_{timestamp}.db"
    backup_path = os.path.join(backup_dir, backup_filename)
    
    try:
        backup_database(backup_path)
        print(f"✅ 数据库已备份到: {backup_path}")
        return True
    except Exception as e:
        print(f"❌ 数据库备份失败: {e}")
        return False

def cleanup_old_data_cmd(days=30):
    """清理旧数据"""
    print(f"🧹 开始清理{days}天前的旧数据...")
    
    app = create_app()
    with app.app_context():
        try:
            cleanup_old_data(days)
            print(f"✅ 成功清理了{days}天前的旧数据")
            return True
        except Exception as e:
            print(f"❌ 清理旧数据失败: {e}")
            return False

def export_user_data_cmd(username, days=30):
    """导出用户数据"""
    print(f"📤 开始导出用户 {username} 的数据...")
    
    app = create_app()
    with app.app_context():
        try:
            # 查找用户
            user = data_service.get_user_by_username(username)
            if not user:
                print(f"❌ 用户 {username} 不存在")
                return False
            
            # 创建导出目录
            export_dir = "data/exports"
            os.makedirs(export_dir, exist_ok=True)
            
            # 生成导出文件名
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            export_filename = f"{username}_export_{timestamp}.json"
            export_path = os.path.join(export_dir, export_filename)
            
            # 导出数据
            success = export_user_data(user.id, export_path)
            if success:
                print(f"✅ 用户数据已导出到: {export_path}")
                return True
            else:
                print("❌ 导出用户数据失败")
                return False
                
        except Exception as e:
            print(f"❌ 导出用户数据失败: {e}")
            return False

def show_database_info():
    """显示数据库信息"""
    print("📊 数据库信息:")
    
    app = create_app()
    with app.app_context():
        try:
            from models import User, Asset, Position, Trade, Order, SystemLog
            
            # 统计用户数量
            user_count = User.query.count()
            print(f"  用户数量: {user_count}")
            
            # 统计资产记录
            asset_count = Asset.query.count()
            print(f"  资产记录: {asset_count}")
            
            # 统计持仓记录
            position_count = Position.query.count()
            print(f"  持仓记录: {position_count}")
            
            # 统计交易记录
            trade_count = Trade.query.count()
            print(f"  交易记录: {trade_count}")
            
            # 统计订单记录
            order_count = Order.query.count()
            print(f"  订单记录: {order_count}")
            
            # 统计系统日志
            log_count = SystemLog.query.count()
            print(f"  系统日志: {log_count}")
            
            # 数据库文件大小
            db_path = "data/db/trading_system.db"
            if os.path.exists(db_path):
                size = os.path.getsize(db_path)
                size_mb = size / (1024 * 1024)
                print(f"  数据库大小: {size_mb:.2f} MB")
            
            # 备份文件信息
            backup_dir = "data/backups"
            if os.path.exists(backup_dir):
                backup_files = [f for f in os.listdir(backup_dir) if f.endswith('.db')]
                print(f"  备份文件数量: {len(backup_files)}")
                
                if backup_files:
                    latest_backup = max(backup_files, key=lambda x: os.path.getctime(os.path.join(backup_dir, x)))
                    backup_time = datetime.fromtimestamp(os.path.getctime(os.path.join(backup_dir, latest_backup)))
                    print(f"  最新备份: {backup_time.strftime('%Y-%m-%d %H:%M:%S')}")
            
            return True
            
        except Exception as e:
            print(f"❌ 获取数据库信息失败: {e}")
            return False

def show_user_list():
    """显示用户列表"""
    print("👥 用户列表:")
    
    app = create_app()
    with app.app_context():
        try:
            from models import User
            
            users = User.query.all()
            if not users:
                print("  暂无用户")
                return True
            
            for user in users:
                print(f"  - {user.username}")
                print(f"    创建时间: {user.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"    最后登录: {user.last_login.strftime('%Y-%m-%d %H:%M:%S') if user.last_login else '从未登录'}")
                print(f"    API名称: {user.api_name}")
                print()
            
            return True
            
        except Exception as e:
            print(f"❌ 获取用户列表失败: {e}")
            return False

def show_system_logs(limit=20, level=None):
    """显示系统日志"""
    print(f"📝 系统日志 (最近{limit}条):")
    
    app = create_app()
    with app.app_context():
        try:
            from models import SystemLog
            
            query = SystemLog.query
            if level:
                query = query.filter(SystemLog.level == level.upper())
            
            logs = query.order_by(SystemLog.timestamp.desc()).limit(limit).all()
            
            if not logs:
                print("  暂无日志")
                return True
            
            for log in logs:
                print(f"  [{log.timestamp.strftime('%Y-%m-%d %H:%M:%S')}] {log.level} [{log.category}] {log.message}")
                if log.details:
                    print(f"    详情: {log.details}")
                print()
            
            return True
            
        except Exception as e:
            print(f"❌ 获取系统日志失败: {e}")
            return False

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='数据库管理工具')
    parser.add_argument('command', choices=[
        'init', 'backup', 'cleanup', 'export', 'info', 'users', 'logs'
    ], help='要执行的命令')
    
    parser.add_argument('--days', type=int, default=30, help='清理数据的天数 (默认: 30)')
    parser.add_argument('--username', type=str, help='用户名 (用于export命令)')
    parser.add_argument('--limit', type=int, default=20, help='显示日志的数量 (默认: 20)')
    parser.add_argument('--level', type=str, choices=['INFO', 'WARNING', 'ERROR'], help='日志级别')
    
    args = parser.parse_args()
    
    # 确保数据目录存在
    os.makedirs('data/db', exist_ok=True)
    os.makedirs('data/backups', exist_ok=True)
    os.makedirs('data/exports', exist_ok=True)
    os.makedirs('data/logs', exist_ok=True)
    
    if args.command == 'init':
        init_database()
    elif args.command == 'backup':
        backup_database_cmd()
    elif args.command == 'cleanup':
        cleanup_old_data_cmd(args.days)
    elif args.command == 'export':
        if not args.username:
            print("❌ 导出命令需要指定用户名 (--username)")
            return
        export_user_data_cmd(args.username, args.days)
    elif args.command == 'info':
        show_database_info()
    elif args.command == 'users':
        show_user_list()
    elif args.command == 'logs':
        show_system_logs(args.limit, args.level)

if __name__ == '__main__':
    main()
