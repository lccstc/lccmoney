#!/usr/bin/env python3
"""
数据库设置验证测试
确保测试数据库正确配置，所有表和数据正常
"""

import pytest
import asyncio
import os
from pathlib import Path
import sys

# 添加项目路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))


class TestDatabaseSetup:
    """数据库设置测试类"""
    
    @pytest.fixture(scope="class")
    async def db_connection(self):
        """数据库连接夹具"""
        try:
            import asyncpg
            
            db_url = os.getenv('TEST_DATABASE_URL', 
                               'postgresql://test_user:test_pass_123@localhost:5432/sorare_test')
            
            conn = await asyncpg.connect(db_url)
            yield conn
            await conn.close()
            
        except ImportError:
            pytest.skip("asyncpg包未安装")
        except Exception as e:
            pytest.skip(f"数据库连接失败: {e}")
    
    @pytest.mark.asyncio
    async def test_database_connection(self, db_connection):
        """测试数据库连接"""
        result = await db_connection.fetchval("SELECT 1")
        assert result == 1, "数据库连接失败"
    
    @pytest.mark.asyncio
    async def test_required_tables_exist(self, db_connection):
        """测试必需的表是否存在"""
        required_tables = [
            'players',
            'price_history',
            'messages',
            'ai_analysis'
        ]
        
        for table in required_tables:
            result = await db_connection.fetchval("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = $1
                )
            """, table)
            
            assert result is True, f"表 {table} 不存在"
    
    @pytest.mark.asyncio
    async def test_required_extensions_installed(self, db_connection):
        """测试必需的扩展是否安装"""
        required_extensions = ['uuid-ossp']
        
        for ext in required_extensions:
            result = await db_connection.fetchval("""
                SELECT EXISTS (
                    SELECT FROM pg_extension 
                    WHERE extname = $1
                )
            """, ext)
            
            assert result is True, f"扩展 {ext} 未安装"
    
    @pytest.mark.asyncio
    async def test_players_table_structure(self, db_connection):
        """测试球员表结构"""
        required_columns = {
            'id': 'uuid',
            'sorare_id': 'character varying',
            'name': 'character varying',
            'position': 'character varying',
            'team': 'character varying',
            'league': 'character varying',
            'nationality': 'character varying',
            'age': 'integer',
            'current_price': 'numeric',
            'created_at': 'timestamp without time zone',
            'updated_at': 'timestamp without time zone'
        }
        
        for column, expected_type in required_columns.items():
            result = await db_connection.fetchval("""
                SELECT data_type FROM information_schema.columns 
                WHERE table_name = 'players' AND column_name = $1
            """, column)
            
            assert result is not None, f"列 {column} 在players表中不存在"
            # 数据类型检查（简化）
            assert expected_type.split()[0] in result, f"列 {column} 类型不匹配，期望包含: {expected_type}, 实际: {result}"
    
    @pytest.mark.asyncio
    async def test_required_indexes_exist(self, db_connection):
        """测试必需的索引是否存在"""
        required_indexes = [
            'idx_players_sorare_id',
            'idx_price_history_player_timestamp',
            'idx_messages_player_created',
            'idx_messages_unread'
        ]
        
        for index in required_indexes:
            result = await db_connection.fetchval("""
                SELECT EXISTS (
                    SELECT FROM pg_indexes 
                    WHERE indexname = $1
                )
            """, index)
            
            assert result is True, f"索引 {index} 不存在"
    
    @pytest.mark.asyncio
    async def test_foreign_key_constraints(self, db_connection):
        """测试外键约束"""
        # 检查price_history表的player_id外键
        result = await db_connection.fetchval("""
            SELECT EXISTS (
                SELECT FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                ON tc.constraint_name = kcu.constraint_name
                WHERE tc.table_name = 'price_history' 
                AND kcu.column_name = 'player_id'
                AND tc.constraint_type = 'FOREIGN KEY'
            )
        """)
        
        assert result is True, "price_history表的player_id外键约束不存在"
        
        # 检查messages表的player_id外键
        result = await db_connection.fetchval("""
            SELECT EXISTS (
                SELECT FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                ON tc.constraint_name = kcu.constraint_name
                WHERE tc.table_name = 'messages' 
                AND kcu.column_name = 'player_id'
                AND tc.constraint_type = 'FOREIGN KEY'
            )
        """)
        
        assert result is True, "messages表的player_id外键约束不存在"
    
    @pytest.mark.asyncio
    async def test_test_data_exists(self, db_connection):
        """测试测试数据是否存在"""
        # 检查是否有测试球员数据
        player_count = await db_connection.fetchval("SELECT COUNT(*) FROM players")
        assert player_count > 0, "没有找到测试球员数据"
        
        # 检查测试球员是否有正确的sorare_id格式
        test_players = await db_connection.fetch("""
            SELECT sorare_id FROM players 
            WHERE sorare_id LIKE 'test-player-%'
        """)
        
        assert len(test_players) > 0, "没有找到测试格式的球员数据"
    
    @pytest.mark.asyncio
    async def test_data_integrity(self, db_connection):
        """测试数据完整性"""
        # 检查所有price_history记录都有对应的球员
        orphaned_prices = await db_connection.fetchval("""
            SELECT COUNT(*) FROM price_history ph
            LEFT JOIN players p ON ph.player_id = p.id
            WHERE p.id IS NULL
        """)
        
        assert orphaned_prices == 0, f"发现 {orphaned_prices} 条价格记录没有对应的球员"
        
        # 检查所有messages记录都有对应的球员
        orphaned_messages = await db_connection.fetchval("""
            SELECT COUNT(*) FROM messages m
            LEFT JOIN players p ON m.player_id = p.id
            WHERE p.id IS NULL
        """)
        
        assert orphaned_messages == 0, f"发现 {orphaned_messages} 条消息记录没有对应的球员"
    
    @pytest.mark.asyncio
    async def test_jsonb_fields(self, db_connection):
        """测试JSONB字段功能"""
        # 插入带有JSONB数据的测试记录
        player_id = await db_connection.fetchval("""
            SELECT id FROM players LIMIT 1
        """)
        
        if player_id:
            # 插入AI分析记录
            await db_connection.execute("""
                INSERT INTO ai_analysis (player_id, analysis_type, score, confidence, factors)
                VALUES ($1, 'test_analysis', 85.5, 0.92, $2)
            """, player_id, '{"test_factor": 0.8, "performance": "good"}')
            
            # 验证JSONB查询功能
            result = await db_connection.fetchval("""
                SELECT factors->>'test_factor' FROM ai_analysis
                WHERE analysis_type = 'test_analysis' AND player_id = $1
            """, player_id)
            
            assert result == '0.8', f"JSONB查询失败，期望: 0.8, 实际: {result}"
            
            # 清理测试数据
            await db_connection.execute("""
                DELETE FROM ai_analysis 
                WHERE analysis_type = 'test_analysis' AND player_id = $1
            """, player_id)
    
    @pytest.mark.asyncio
    async def test_timestamp_defaults(self, db_connection):
        """测试时间戳默认值"""
        # 获取一个测试球员ID
        player_id = await db_connection.fetchval("SELECT id FROM players LIMIT 1")
        
        if player_id:
            # 插入不指定时间戳的消息
            await db_connection.execute("""
                INSERT INTO messages (player_id, message_type, title, content)
                VALUES ($1, 'test_message', 'Test Title', 'Test content')
            """, player_id)
            
            # 验证created_at字段有默认值
            result = await db_connection.fetchval("""
                SELECT created_at FROM messages
                WHERE message_type = 'test_message' AND player_id = $1
            """, player_id)
            
            assert result is not None, "created_at字段没有设置默认值"
            
            # 清理测试数据
            await db_connection.execute("""
                DELETE FROM messages 
                WHERE message_type = 'test_message' AND player_id = $1
            """, player_id)
    
    @pytest.mark.asyncio
    async def test_unique_constraints(self, db_connection):
        """测试唯一约束"""
        # 尝试插入重复的sorare_id
        try:
            await db_connection.execute("""
                INSERT INTO players (sorare_id, name, position)
                VALUES ('duplicate-test', 'Test Player', 'Forward')
            """)
            
            # 尝试插入相同的sorare_id，应该失败
            with pytest.raises(Exception):  # 应该抛出唯一约束违反异常
                await db_connection.execute("""
                    INSERT INTO players (sorare_id, name, position)
                    VALUES ('duplicate-test', 'Another Test Player', 'Midfielder')
                """)
                
            # 清理测试数据
            await db_connection.execute("""
                DELETE FROM players WHERE sorare_id = 'duplicate-test'
            """)
            
        except Exception as e:
            # 如果第一次插入就失败了，说明可能有其他问题
            if "duplicate" not in str(e).lower() and "unique" not in str(e).lower():
                raise e


if __name__ == "__main__":
    pytest.main([__file__, "-v"])