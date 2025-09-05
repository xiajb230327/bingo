"""
网格策略后台循环执行管理器
实现真正的后台循环执行，不依赖前端页面状态
"""

import threading
import time
import logging
from datetime import datetime
from data_service import data_service
from models import db, User
from grid_strategy_manager import execute_grid_strategy_for_user

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data/logs/grid_loop.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

class GridLoopManager:
    """网格策略循环执行管理器"""
    
    def __init__(self):
        self.running_loops = {}  # 存储用户ID -> 循环信息
        self.lock = threading.Lock()
    
    def start_loop(self, user_id, interval=60):
        """启动用户的网格策略循环执行"""
        with self.lock:
            if user_id in self.running_loops:
                logging.warning(f"用户 {user_id} 的循环执行已在运行中")
                return False, "循环执行已在运行中"
            
            # 创建循环信息
            loop_info = {
                'user_id': user_id,
                'interval': interval,
                'start_time': datetime.now(),
                'last_execution': None,
                'execution_count': 0,
                'success_count': 0,
                'failed_count': 0,
                'stop_event': threading.Event(),
                'thread': None
            }
            
            # 启动后台线程
            thread = threading.Thread(
                target=self._loop_worker,
                args=(loop_info,),
                daemon=True,
                name=f"GridLoop-{user_id}"
            )
            thread.start()
            
            loop_info['thread'] = thread
            self.running_loops[user_id] = loop_info
            
            logging.info(f"用户 {user_id} 的网格策略循环执行已启动，间隔: {interval}秒")
            return True, "循环执行已启动"
    
    def stop_loop(self, user_id):
        """停止用户的网格策略循环执行"""
        with self.lock:
            if user_id not in self.running_loops:
                return False, "循环执行未在运行"
            
            loop_info = self.running_loops[user_id]
            
            # 设置停止事件
            loop_info['stop_event'].set()
            
            # 等待线程结束
            if loop_info['thread'] and loop_info['thread'].is_alive():
                loop_info['thread'].join(timeout=5)
            
            # 移除循环信息
            del self.running_loops[user_id]
            
            logging.info(f"用户 {user_id} 的网格策略循环执行已停止")
            return True, "循环执行已停止"
    
    def get_loop_status(self, user_id):
        """获取用户的循环执行状态"""
        with self.lock:
            if user_id not in self.running_loops:
                return None
            
            loop_info = self.running_loops[user_id]
            return {
                'is_running': True,
                'interval': loop_info['interval'],
                'start_time': loop_info['start_time'].isoformat(),
                'last_execution': loop_info['last_execution'].isoformat() if loop_info['last_execution'] else None,
                'execution_count': loop_info['execution_count'],
                'success_count': loop_info['success_count'],
                'failed_count': loop_info['failed_count']
            }
    
    def get_all_loop_status(self):
        """获取所有用户的循环执行状态"""
        with self.lock:
            return {
                user_id: self.get_loop_status(user_id)
                for user_id in self.running_loops.keys()
            }
    
    def _loop_worker(self, loop_info):
        """循环执行工作线程"""
        user_id = loop_info['user_id']
        interval = loop_info['interval']
        stop_event = loop_info['stop_event']
        
        logging.info(f"网格策略循环执行线程启动 - 用户: {user_id}, 间隔: {interval}秒")
        
        # 导入app以获取应用上下文
        from app import app
        
        while not stop_event.is_set():
            try:
                # 在应用上下文中执行网格策略
                with app.app_context():
                    start_time = time.time()
                    success = execute_grid_strategy_for_user(user_id)
                    execution_time = time.time() - start_time
                
                # 更新统计信息
                loop_info['last_execution'] = datetime.now()
                loop_info['execution_count'] += 1
                
                if success:
                    loop_info['success_count'] += 1
                    logging.info(f"用户 {user_id} 网格策略执行成功，耗时: {execution_time:.2f}秒")
                else:
                    loop_info['failed_count'] += 1
                    logging.warning(f"用户 {user_id} 网格策略执行失败，耗时: {execution_time:.2f}秒")
                
                # 记录执行日志到数据库
                try:
                    with app.app_context():
                        data_service.log_system_event(
                            'GRID_LOOP', 'INFO', 
                            f'循环执行完成 - 成功: {success}, 耗时: {execution_time:.2f}秒',
                            user_id=user_id
                        )
                except Exception as log_error:
                    logging.error(f"记录循环执行日志失败: {log_error}")
                
            except Exception as e:
                loop_info['failed_count'] += 1
                logging.error(f"用户 {user_id} 网格策略执行异常: {e}")
                
                try:
                    with app.app_context():
                        data_service.log_system_event(
                            'GRID_LOOP', 'ERROR', 
                            f'循环执行异常: {str(e)}',
                            user_id=user_id
                        )
                except Exception as log_error:
                    logging.error(f"记录循环执行异常日志失败: {log_error}")
            
            # 等待下次执行
            if not stop_event.wait(interval):
                continue  # 正常等待结束，继续下一轮
            else:
                break  # 收到停止信号，退出循环
        
        logging.info(f"网格策略循环执行线程结束 - 用户: {user_id}")

# 创建全局实例
grid_loop_manager = GridLoopManager()
