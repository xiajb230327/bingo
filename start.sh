#!/bin/bash

# 量化交易系统启动脚本

echo "🚀 启动量化交易系统..."

# 激活虚拟环境
source bin/activate

# 检查依赖
echo "📦 检查依赖..."
pip install -r requirements.txt

# 启动应用
echo "🌐 启动Web服务器..."
echo "📍 访问地址: http://localhost:8080"
echo "🔧 首次访问请前往: http://localhost:8080/setup"
echo ""
echo "按 Ctrl+C 停止服务器"

python app.py
