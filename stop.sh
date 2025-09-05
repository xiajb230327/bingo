#!/bin/bash

# 量化交易系统停止脚本

echo "🛑 停止量化交易系统..."

# 查找并停止Python进程
pkill -f "python app.py"

echo "✅ 系统已停止"
