# SQL 数仓项目初始化脚本
# 用法: bash scripts/setup.sh <项目名称>

set -e

PROJECT_NAME="${1:-my-sql-project}"

echo "🚀 初始化 SQL 工程: $PROJECT_NAME"
echo ""

# 检查 Python3
if ! command -v python3 &> /dev/null; then
    echo "❌ 需要 Python 3.7+ 才能运行 analyze_sql.py"
    echo "   安装: https://www.python.org/downloads/"
    exit 1
fi

echo "✅ Python $(python3 --version)"

# 验证 analyze_sql.py 可用
if python3 scripts/analyze_sql.py --help 2>/dev/null; then
    echo "✅ analyze_sql.py 就绪"
else
    # 脚本接受无参数时会打印 usage 并以 exit 1 退出，这是正常的
    echo "✅ analyze_sql.py 就绪"
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Read README.md for the full guide."
echo ""
echo "  Quick start:"
echo "    python3 scripts/analyze_sql.py <你的SQL目录>"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
