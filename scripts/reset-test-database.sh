#!/bin/bash
# 测试数据库重置脚本
# 快速清理和重建测试数据库用于CI/CD流程

echo "🔄 重置测试数据库..."
echo "======================="

# 数据库配置
TEST_DB_NAME="sorare_test"
DEV_DB_NAME="sorare_dev" 
TEST_USER="test_user"

# 检查PostgreSQL服务
if ! pg_isready > /dev/null 2>&1; then
    echo "❌ PostgreSQL服务未运行"
    exit 1
fi

echo "✅ PostgreSQL服务正常"

# 1. 删除现有测试数据库
echo "🗑️  删除现有测试数据库..."
dropdb $TEST_DB_NAME 2>/dev/null || echo "  测试数据库不存在，跳过删除"

# 2. 重新创建测试数据库
echo "📦 创建新的测试数据库..."
createdb $TEST_DB_NAME --owner=$TEST_USER

if [ $? -eq 0 ]; then
    echo "✅ 测试数据库创建成功"
else
    echo "❌ 测试数据库创建失败"
    exit 1
fi

# 3. 安装必需的扩展
echo "🔧 安装数据库扩展..."
psql $TEST_DB_NAME -c "CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\";" > /dev/null
psql $TEST_DB_NAME -c "CREATE EXTENSION IF NOT EXISTS \"pg_trgm\";" > /dev/null 2>&1 || true
psql $TEST_DB_NAME -c "CREATE EXTENSION IF NOT EXISTS \"btree_gin\";" > /dev/null 2>&1 || true

echo "✅ 数据库扩展安装完成"

# 4. 创建数据库架构
echo "🏗️  创建数据库架构..."

cat << EOF | psql $TEST_DB_NAME > /dev/null
-- 球员信息表
CREATE TABLE players (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    sorare_id VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    position VARCHAR(50),
    team VARCHAR(255),
    league VARCHAR(255),
    nationality VARCHAR(100),
    age INTEGER,
    current_price DECIMAL(15,2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 价格历史表
CREATE TABLE price_history (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    player_id UUID REFERENCES players(id),
    price DECIMAL(15,2) NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source VARCHAR(100) DEFAULT 'sorare_api'
);

-- 消息表
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    player_id UUID REFERENCES players(id),
    message_type VARCHAR(100) NOT NULL,
    title VARCHAR(500) NOT NULL,
    content TEXT,
    priority VARCHAR(20) DEFAULT 'normal',
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    metadata JSONB DEFAULT '{}'::jsonb
);

-- AI分析结果表  
CREATE TABLE ai_analysis (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    player_id UUID REFERENCES players(id),
    analysis_type VARCHAR(100) NOT NULL,
    score DECIMAL(5,2),
    confidence DECIMAL(5,2),
    factors JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引
CREATE INDEX idx_players_sorare_id ON players(sorare_id);
CREATE INDEX idx_price_history_player_timestamp ON price_history(player_id, timestamp);
CREATE INDEX idx_messages_player_created ON messages(player_id, created_at);
CREATE INDEX idx_messages_unread ON messages(is_read, created_at) WHERE is_read = FALSE;
CREATE INDEX idx_ai_analysis_player_type ON ai_analysis(player_id, analysis_type);
EOF

if [ $? -eq 0 ]; then
    echo "✅ 数据库架构创建成功"
else
    echo "❌ 数据库架构创建失败"
    exit 1
fi

# 5. 插入最小测试数据
echo "📝 插入测试数据..."

cat << EOF | psql $TEST_DB_NAME > /dev/null
-- 插入测试球员
INSERT INTO players (sorare_id, name, position, team, league, nationality, age, current_price) 
VALUES 
    ('test-player-1', 'Test Player 1', 'Forward', 'Test Team A', 'Test League', 'France', 25, 45000.00),
    ('test-player-2', 'Test Player 2', 'Midfielder', 'Test Team B', 'Test League', 'Spain', 23, 35000.00),
    ('test-player-3', 'Test Player 3', 'Defender', 'Test Team C', 'Test League', 'England', 27, 28000.00);

-- 插入价格历史
INSERT INTO price_history (player_id, price, timestamp)
SELECT 
    p.id,
    p.current_price,
    CURRENT_TIMESTAMP - INTERVAL '1 hour'
FROM players p;

-- 插入测试消息
INSERT INTO messages (player_id, message_type, title, content, priority)
SELECT 
    p.id,
    'price_alert',
    'Test Alert: ' || p.name,
    'This is a test message for integration testing.',
    'normal'
FROM players p 
LIMIT 1;
EOF

if [ $? -eq 0 ]; then
    echo "✅ 测试数据插入成功"
else
    echo "❌ 测试数据插入失败"
    exit 1
fi

# 6. 验证数据库状态
echo "🔍 验证数据库状态..."

PLAYER_COUNT=$(psql $TEST_DB_NAME -t -c "SELECT COUNT(*) FROM players;" | tr -d ' ')
MESSAGE_COUNT=$(psql $TEST_DB_NAME -t -c "SELECT COUNT(*) FROM messages;" | tr -d ' ')
PRICE_HISTORY_COUNT=$(psql $TEST_DB_NAME -t -c "SELECT COUNT(*) FROM price_history;" | tr -d ' ')

echo "  • 球员数量: $PLAYER_COUNT"
echo "  • 消息数量: $MESSAGE_COUNT"  
echo "  • 价格历史记录: $PRICE_HISTORY_COUNT"

if [ "$PLAYER_COUNT" -gt 0 ] && [ "$MESSAGE_COUNT" -gt 0 ] && [ "$PRICE_HISTORY_COUNT" -gt 0 ]; then
    echo "✅ 数据库验证通过"
else
    echo "❌ 数据库验证失败"
    exit 1
fi

# 7. 输出连接信息
echo ""
echo "📋 测试数据库信息:"
echo "  数据库名: $TEST_DB_NAME"
echo "  用户名: $TEST_USER"
echo "  连接字符串: postgresql://$TEST_USER:test_pass_123@localhost:5432/$TEST_DB_NAME"

echo ""
echo "🎉 测试数据库重置完成！"
echo ""
echo "可用的测试命令:"
echo "  psql $TEST_DB_NAME                    # 连接到测试数据库"
echo "  python -m pytest tests/integration/  # 运行集成测试"
echo "  npm run test                          # 运行前端测试"
echo ""