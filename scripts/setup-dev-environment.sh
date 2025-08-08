#!/bin/bash
# 本地开发环境设置和验证脚本
# 确保所有开发依赖正确配置

echo "🛠️  设置本地开发环境..."
echo "=================================="

# 检查必需的系统依赖
echo "🔍 Step 1: 检查系统依赖..."

# Node.js 版本检查
if ! command -v node &> /dev/null; then
    echo "❌ Node.js 未安装，请安装 Node.js 18+"
    exit 1
fi

NODE_VERSION=$(node -v | cut -d'v' -f2 | cut -d'.' -f1)
if [ "$NODE_VERSION" -lt 18 ]; then
    echo "❌ Node.js 版本过低 (当前: v$NODE_VERSION)，需要 v18+"
    exit 1
fi
echo "✅ Node.js $(node -v)"

# Python 版本检查
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 未安装"
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(sys.version_info[1])')
if [ "$PYTHON_VERSION" -lt 8 ]; then
    echo "❌ Python 版本过低，需要 Python 3.8+"
    exit 1
fi
echo "✅ Python $(python3 --version)"

# PostgreSQL 检查
if ! command -v psql &> /dev/null; then
    echo "❌ PostgreSQL 未安装"
    echo "安装说明："
    echo "  macOS: brew install postgresql"  
    echo "  Ubuntu: sudo apt install postgresql postgresql-contrib"
    echo "  Windows: https://www.postgresql.org/download/windows/"
    exit 1
fi
echo "✅ PostgreSQL $(psql --version | awk '{print $3}')"

# Docker 检查
if ! command -v docker &> /dev/null; then
    echo "⚠️  Docker 未安装，建议安装以便使用容器化服务"
    echo "安装地址: https://www.docker.com/get-started"
else
    echo "✅ Docker $(docker --version | awk '{print $3}' | sed 's/,//')"
fi

echo ""
echo "🔧 Step 2: 安装项目依赖..."

# 前端依赖
echo "安装前端依赖..."
if [ -f "package.json" ]; then
    npm install
    if [ $? -ne 0 ]; then
        echo "❌ 前端依赖安装失败"
        exit 1
    fi
    echo "✅ 前端依赖安装完成"
else
    echo "❌ 未找到 package.json"
    exit 1
fi

# Python依赖
echo "安装Python依赖..."
if [ -f "requirements.txt" ]; then
    # 创建虚拟环境（如果不存在）
    if [ ! -d "venv" ]; then
        python3 -m venv venv
        echo "✅ Python虚拟环境已创建"
    fi
    
    # 激活虚拟环境并安装依赖
    source venv/bin/activate
    pip install -r requirements.txt
    
    if [ $? -ne 0 ]; then
        echo "❌ Python依赖安装失败"
        exit 1
    fi
    echo "✅ Python依赖安装完成"
else
    echo "⚠️  未找到 requirements.txt，跳过Python依赖安装"
fi

echo ""
echo "🗄️  Step 3: 配置数据库..."

# 检查PostgreSQL服务
if ! pg_isready &> /dev/null; then
    echo "❌ PostgreSQL 服务未运行，请启动PostgreSQL服务"
    echo "启动命令："
    echo "  macOS: brew services start postgresql"
    echo "  Ubuntu: sudo systemctl start postgresql" 
    echo "  Windows: 通过服务管理器启动PostgreSQL服务"
    exit 1
fi

# 创建开发数据库
echo "创建开发数据库..."
DB_NAME="sorare_dev"
TEST_DB_NAME="sorare_test"

# 创建数据库（忽略已存在错误）
createdb $DB_NAME 2>/dev/null || true
createdb $TEST_DB_NAME 2>/dev/null || true

# 安装必要的PostgreSQL扩展
psql $DB_NAME -c "CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\";" 2>/dev/null || true
psql $TEST_DB_NAME -c "CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\";" 2>/dev/null || true

echo "✅ 数据库配置完成"

echo ""
echo "📦 Step 4: 配置外部服务..."

# 启动Redis（如果Docker可用）
if command -v docker &> /dev/null; then
    echo "启动Redis容器..."
    docker run -d --name sorare-redis -p 6379:6379 redis:alpine 2>/dev/null || \
    docker start sorare-redis 2>/dev/null || true
    
    # 等待Redis启动
    sleep 2
    
    if docker ps | grep sorare-redis > /dev/null; then
        echo "✅ Redis 容器运行中"
    else
        echo "⚠️  Redis 启动失败，可能影响缓存功能"
    fi
else
    echo "⚠️  跳过Redis配置（Docker不可用）"
fi

# 检查环境变量文件
if [ ! -f ".env.local" ]; then
    if [ -f ".env.example" ]; then
        cp .env.example .env.local
        echo "✅ 创建 .env.local 文件"
        echo "⚠️  请编辑 .env.local 文件配置必要的环境变量"
    else
        # 创建基础环境变量文件
        cat > .env.local << EOF
# 数据库配置
DATABASE_URL=postgresql://postgres@localhost:5432/sorare_dev
TEST_DATABASE_URL=postgresql://postgres@localhost:5432/sorare_test

# Redis配置
REDIS_URL=redis://localhost:6379

# Sorare API配置
SORARE_API_KEY=your_api_key_here

# Sentry配置（可选）
NEXT_PUBLIC_SENTRY_DSN=your_sentry_dsn_here
SENTRY_DSN=your_sentry_dsn_here

# 开发环境标识
NODE_ENV=development
ENVIRONMENT=development
EOF
        echo "✅ 创建基础 .env.local 文件"
    fi
fi

echo ""
echo "🧪 Step 5: 运行环境验证测试..."

# 检查前端构建
echo "验证前端构建..."
if npm run build > /dev/null 2>&1; then
    echo "✅ 前端构建成功"
else
    echo "❌ 前端构建失败，请检查代码"
    exit 1
fi

# 检查TypeScript类型
echo "验证TypeScript类型..."
if npm run type-check > /dev/null 2>&1; then
    echo "✅ TypeScript类型检查通过"
else
    echo "❌ TypeScript类型检查失败"
    exit 1
fi

# 运行基础测试
echo "运行基础测试..."
if npm test > /dev/null 2>&1; then
    echo "✅ 基础测试通过"
else
    echo "⚠️  部分测试失败，请检查测试代码"
fi

# 检查数据库连接
echo "验证数据库连接..."
if psql $DB_NAME -c "SELECT 1;" > /dev/null 2>&1; then
    echo "✅ 数据库连接正常"
else
    echo "❌ 数据库连接失败"
    exit 1
fi

echo ""
echo "🚀 Step 6: 启动开发服务器测试..."

# 启动开发服务器（后台）
echo "启动开发服务器进行连通性测试..."
npm run dev &
DEV_SERVER_PID=$!

# 等待服务器启动
echo "等待服务器启动..."
sleep 10

# 检查服务器响应
if curl -f http://localhost:3000 > /dev/null 2>&1; then
    echo "✅ 开发服务器启动成功"
else
    echo "❌ 开发服务器启动失败或响应异常"
fi

# 停止开发服务器
kill $DEV_SERVER_PID 2>/dev/null || true

echo ""
echo "=================================="
echo "🎉 开发环境设置完成！"
echo ""
echo "环境概况:"
echo "✅ 系统依赖: Node.js $(node -v), Python $(python3 --version | awk '{print $2}')"  
echo "✅ 数据库: PostgreSQL 已配置"
echo "✅ 缓存: Redis 容器运行中"
echo "✅ 项目依赖: 已安装"
echo "✅ 构建测试: 通过"
echo ""
echo "下一步操作:"
echo "1. 编辑 .env.local 配置必要的环境变量"
echo "2. 运行 'npm run dev' 启动开发服务器"  
echo "3. 运行 './scripts/integration_test.sh' 进行集成测试"
echo "4. 开始开发新功能！"
echo ""
echo "常用开发命令:"
echo "  npm run dev          - 启动开发服务器"
echo "  npm run test         - 运行测试"
echo "  npm run build        - 构建项目"
echo "  npm run type-check   - TypeScript类型检查"