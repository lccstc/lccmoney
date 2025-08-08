-- 初始化测试数据库脚本
-- 在Docker容器启动时自动执行

-- 创建必需的扩展
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
CREATE EXTENSION IF NOT EXISTS "btree_gin";

-- 球员信息表
CREATE TABLE IF NOT EXISTS players (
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
CREATE TABLE IF NOT EXISTS price_history (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    player_id UUID REFERENCES players(id) ON DELETE CASCADE,
    price DECIMAL(15,2) NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source VARCHAR(100) DEFAULT 'sorare_api',
    metadata JSONB DEFAULT '{}'::jsonb
);

-- 消息表
CREATE TABLE IF NOT EXISTS messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    player_id UUID REFERENCES players(id) ON DELETE CASCADE,
    message_type VARCHAR(100) NOT NULL,
    title VARCHAR(500) NOT NULL,
    content TEXT,
    priority VARCHAR(20) DEFAULT 'normal',
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    metadata JSONB DEFAULT '{}'::jsonb,
    
    CONSTRAINT valid_priority CHECK (priority IN ('low', 'normal', 'high', 'urgent')),
    CONSTRAINT valid_message_type CHECK (message_type IN ('price_alert', 'performance_update', 'news', 'system_notification'))
);

-- AI分析结果表  
CREATE TABLE IF NOT EXISTS ai_analysis (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    player_id UUID REFERENCES players(id) ON DELETE CASCADE,
    analysis_type VARCHAR(100) NOT NULL,
    score DECIMAL(5,2),
    confidence DECIMAL(5,2),
    factors JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT valid_score CHECK (score >= 0 AND score <= 100),
    CONSTRAINT valid_confidence CHECK (confidence >= 0 AND confidence <= 1)
);

-- 用户会话表（用于WebSocket连接管理）
CREATE TABLE IF NOT EXISTS user_sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id VARCHAR(255) UNIQUE NOT NULL,
    user_identifier VARCHAR(255),
    connected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    metadata JSONB DEFAULT '{}'::jsonb
);

-- 创建索引以优化查询性能
CREATE INDEX IF NOT EXISTS idx_players_sorare_id ON players(sorare_id);
CREATE INDEX IF NOT EXISTS idx_players_name_trgm ON players USING gin(name gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_players_team ON players(team);
CREATE INDEX IF NOT EXISTS idx_players_league ON players(league);
CREATE INDEX IF NOT EXISTS idx_players_position ON players(position);

CREATE INDEX IF NOT EXISTS idx_price_history_player_timestamp ON price_history(player_id, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_price_history_timestamp ON price_history(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_price_history_source ON price_history(source);

CREATE INDEX IF NOT EXISTS idx_messages_player_created ON messages(player_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_messages_unread ON messages(is_read, created_at DESC) WHERE is_read = FALSE;
CREATE INDEX IF NOT EXISTS idx_messages_type_priority ON messages(message_type, priority, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_messages_priority_unread ON messages(priority, is_read, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_ai_analysis_player_type ON ai_analysis(player_id, analysis_type);
CREATE INDEX IF NOT EXISTS idx_ai_analysis_type_created ON ai_analysis(analysis_type, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_ai_analysis_score ON ai_analysis(score DESC) WHERE score IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_user_sessions_session_id ON user_sessions(session_id);
CREATE INDEX IF NOT EXISTS idx_user_sessions_active ON user_sessions(is_active, last_activity DESC) WHERE is_active = TRUE;

-- 创建更新时间戳的触发器函数
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- 为players表添加更新时间戳触发器
CREATE TRIGGER update_players_updated_at 
    BEFORE UPDATE ON players 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- 插入基础测试数据
INSERT INTO players (sorare_id, name, position, team, league, nationality, age, current_price) 
VALUES 
    ('test-player-001', 'Test Forward Alpha', 'Forward', 'Test FC Alpha', 'Test League', 'France', 25, 45000.00),
    ('test-player-002', 'Test Midfielder Beta', 'Midfielder', 'Test FC Beta', 'Test League', 'Spain', 23, 35000.00),
    ('test-player-003', 'Test Defender Gamma', 'Defender', 'Test FC Gamma', 'Test League', 'England', 27, 28000.00),
    ('test-player-004', 'Test Goalkeeper Delta', 'Goalkeeper', 'Test FC Delta', 'Test League', 'Germany', 29, 32000.00),
    ('test-player-005', 'Test Winger Epsilon', 'Forward', 'Test FC Epsilon', 'Test League', 'Brazil', 22, 42000.00)
ON CONFLICT (sorare_id) DO UPDATE SET
    name = EXCLUDED.name,
    current_price = EXCLUDED.current_price,
    updated_at = CURRENT_TIMESTAMP;

-- 插入价格历史数据（过去30天的模拟数据）
INSERT INTO price_history (player_id, price, timestamp, source)
SELECT 
    p.id,
    -- 生成模拟价格变化：基础价格 ± 20%随机变化
    ROUND((p.current_price * (0.8 + (random() * 0.4)))::numeric, 2),
    CURRENT_TIMESTAMP - INTERVAL '1 day' * generate_series(1, 30),
    'test_data'
FROM players p
WHERE p.sorare_id LIKE 'test-player-%';

-- 插入最新价格数据
INSERT INTO price_history (player_id, price, timestamp, source)
SELECT 
    p.id,
    p.current_price,
    CURRENT_TIMESTAMP,
    'current_price'
FROM players p
WHERE p.sorare_id LIKE 'test-player-%';

-- 插入测试消息
INSERT INTO messages (player_id, message_type, title, content, priority, metadata)
SELECT 
    p.id,
    CASE 
        WHEN random() < 0.3 THEN 'price_alert'
        WHEN random() < 0.6 THEN 'performance_update'
        WHEN random() < 0.8 THEN 'news'
        ELSE 'system_notification'
    END,
    CASE 
        WHEN random() < 0.5 THEN 'Price Alert: ' || p.name
        ELSE 'Performance Update: ' || p.name
    END,
    'This is a test message for player ' || p.name || '. Generated for integration testing purposes.',
    CASE 
        WHEN random() < 0.1 THEN 'urgent'
        WHEN random() < 0.3 THEN 'high'
        ELSE 'normal'
    END,
    jsonb_build_object(
        'generated_by', 'test_script',
        'test_flag', true,
        'player_position', p.position,
        'player_team', p.team
    )
FROM players p 
WHERE p.sorare_id LIKE 'test-player-%';

-- 插入AI分析数据
INSERT INTO ai_analysis (player_id, analysis_type, score, confidence, factors)
SELECT 
    p.id,
    'potential_score',
    ROUND((60 + random() * 40)::numeric, 2), -- 60-100分
    ROUND((0.7 + random() * 0.3)::numeric, 3), -- 70%-100%置信度
    jsonb_build_object(
        'form_score', ROUND(random()::numeric, 3),
        'consistency_score', ROUND(random()::numeric, 3),
        'market_trend', ROUND(random()::numeric, 3),
        'age_factor', CASE 
            WHEN p.age < 25 THEN 'young_prospect'
            WHEN p.age > 30 THEN 'veteran'
            ELSE 'prime_age'
        END,
        'position_demand', CASE
            WHEN p.position = 'Forward' THEN 'high'
            WHEN p.position = 'Midfielder' THEN 'medium'
            ELSE 'stable'
        END
    )
FROM players p
WHERE p.sorare_id LIKE 'test-player-%';

-- 插入更多类型的AI分析
INSERT INTO ai_analysis (player_id, analysis_type, score, confidence, factors)
SELECT 
    p.id,
    'market_value_prediction',
    ROUND((p.current_price * (0.9 + random() * 0.2))::numeric, 2),
    ROUND((0.6 + random() * 0.4)::numeric, 3),
    jsonb_build_object(
        'price_trend', CASE WHEN random() > 0.5 THEN 'increasing' ELSE 'stable' END,
        'market_volatility', ROUND(random()::numeric, 3),
        'demand_level', ROUND((1 + random() * 9)::numeric, 0)
    )
FROM players p
WHERE p.sorare_id LIKE 'test-player-%';

-- 创建一些测试用的用户会话
INSERT INTO user_sessions (session_id, user_identifier, metadata)
VALUES 
    ('test-session-001', 'test-user-1', '{"client": "web", "test": true}'),
    ('test-session-002', 'test-user-2', '{"client": "mobile", "test": true}'),
    ('test-session-003', 'anonymous-user-1', '{"client": "web", "anonymous": true, "test": true}');

-- 创建视图以便于测试查询
CREATE OR REPLACE VIEW player_summary AS
SELECT 
    p.id,
    p.sorare_id,
    p.name,
    p.position,
    p.team,
    p.league,
    p.current_price,
    COUNT(DISTINCT ph.id) as price_history_count,
    COUNT(DISTINCT m.id) as message_count,
    COUNT(DISTINCT aa.id) as analysis_count,
    MAX(ph.timestamp) as latest_price_update,
    MAX(m.created_at) as latest_message,
    AVG(aa.score) as avg_analysis_score
FROM players p
LEFT JOIN price_history ph ON p.id = ph.player_id
LEFT JOIN messages m ON p.id = m.player_id
LEFT JOIN ai_analysis aa ON p.id = aa.player_id
GROUP BY p.id, p.sorare_id, p.name, p.position, p.team, p.league, p.current_price;

-- 输出初始化完成信息
DO $$
DECLARE
    player_count INTEGER;
    message_count INTEGER;
    price_count INTEGER;
    analysis_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO player_count FROM players WHERE sorare_id LIKE 'test-player-%';
    SELECT COUNT(*) INTO message_count FROM messages;
    SELECT COUNT(*) INTO price_count FROM price_history;
    SELECT COUNT(*) INTO analysis_count FROM ai_analysis;
    
    RAISE NOTICE '=== 测试数据库初始化完成 ===';
    RAISE NOTICE '球员数量: %', player_count;
    RAISE NOTICE '消息数量: %', message_count;
    RAISE NOTICE '价格历史: %', price_count;
    RAISE NOTICE '分析记录: %', analysis_count;
    RAISE NOTICE '============================';
END $$;