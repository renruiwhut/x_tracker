#!/bin/bash
# X 动态抓取 - 一键安装脚本

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

echo "=================================="
echo "X 动态抓取 - 环境安装"
echo "=================================="

cd "$PROJECT_DIR"

# 安装 Python 依赖
echo "[1/3] 安装 Python 依赖..."
pip3 install -r requirements.txt

# 安装 Playwright 浏览器
echo "[2/3] 安装 Playwright Chromium..."
python3 -m playwright install chromium

# 创建必要目录
echo "[3/3] 创建数据目录..."
mkdir -p data output logs

echo ""
echo "安装完成！"
echo ""
echo "下一步："
echo "  1. 编辑 config/settings.yaml，设置你的 x_username"
echo "  2. 运行 python3 scripts/login.py 登录 X 账号"
echo "  3. 运行 python3 main.py 测试抓取"
echo "  4. 运行 python3 scripts/install_schedule.py 设置定时任务"
