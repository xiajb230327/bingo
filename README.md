# OKX交易系统

一个基于Flask的OKX交易系统，集成了仓位管理、网格策略、量化交易等功能。

## 功能特性

### 🔐 用户管理
- 多用户支持
- 管理员权限控制
- 用户认证和会话管理

### 📊 仓位信息管理
- 实时获取OKX API数据
- 自动计算收益率排名
- 价格水平计算（亏损/盈利1%）
- 数据导出功能

### 🔄 网格策略系统
- 用户可选择币种创建网格策略
- 基于仓位信息的策略执行
- 循环执行功能
- 详细的操作日志记录
- 日志清理功能

### 📈 量化信息管理
- 获取交易币种
- 币种指标数据
- 可交易数据管理
- 量化订单管理
- 止盈订单管理

## 技术栈

### 后端
- **Flask**: Web框架
- **SQLAlchemy**: ORM数据库操作
- **SQLite**: 数据库存储
- **Flask-Login**: 用户认证
- **Requests**: HTTP请求处理

### 前端
- **Bootstrap 5**: UI框架
- **jQuery**: JavaScript库
- **Font Awesome**: 图标库

## 安装和运行

### 1. 克隆项目
```bash
git clone https://github.com/xiajb230327/bingo.git
cd bingo
```

### 2. 创建虚拟环境
```bash
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows
```

### 3. 安装依赖
```bash
pip install -r requirements.txt
```

### 4. 配置OKX API
在 `config.py` 中配置你的OKX API信息：
```python
OKX_API_KEY = "your_api_key"
OKX_SECRET_KEY = "your_secret_key"
OKX_PASSPHRASE = "your_passphrase"
```

### 5. 启动应用
```bash
python3 app.py
```

### 6. 访问系统
打开浏览器访问：http://localhost:8080

## 默认账户

- **管理员**: admin / admin
- **普通用户**: 6bingo / 981220Xyd$

## 项目结构

```
bingo/
├── app.py                    # Flask应用主文件
├── models.py                 # 数据库模型定义
├── data_service.py           # 数据服务层
├── okx_api.py               # OKX API接口封装
├── position_manager.py       # 仓位管理
├── grid_strategy_manager.py  # 网格策略管理
├── grid_loop_manager.py      # 网格循环执行管理
├── quantitative_manager.py   # 量化交易管理
├── db_manager.py            # 数据库管理
├── config.py                # 应用配置
├── requirements.txt         # Python依赖
├── start.sh / stop.sh       # 启动/停止脚本
├── static/                  # 静态文件
├── templates/               # HTML模板
└── data/                    # 数据目录（不包含在Git中）
```

## 版本历史

- **V1.1** (2025-09-06): 完善网格策略系统，添加量化信息管理，修复循环执行功能
- **V1.0** (2025-09-03): 初始版本，基础功能实现

## 注意事项

1. 确保OKX API配置正确
2. 定期备份数据库文件
3. 监控系统日志
4. 注意API调用频率限制
5. 数据库文件位于 `data/db/` 目录，不会上传到Git

## 许可证

本项目仅供学习和研究使用。

## 贡献

欢迎提交Issue和Pull Request来改进项目。

## 联系方式

如有问题，请通过GitHub Issues联系。
