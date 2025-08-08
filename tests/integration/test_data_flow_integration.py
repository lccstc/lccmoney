"""
系统集成测试 - 数据流通道验证
确保新旧系统之间的数据流通道正常运行
"""

import pytest
import asyncio
import json
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch, MagicMock

from packages.shared.services.sorare_client import get_sorare_client
from packages.shared.models import Player, Message, UserMessageStatus


class TestDataFlowIntegration:
    """数据流集成测试套件"""
    
    @pytest.fixture
    async def setup_test_environment(self):
        """设置测试环境"""
        # 创建测试数据库连接
        # 初始化必要的服务
        # 设置mock数据
        return {
            "db": await self.get_test_db(),
            "sorare_client": get_sorare_client(),
            "test_players": await self.create_test_players()
        }
    
    async def get_test_db(self):
        """获取测试数据库连接"""
        # 这里应该连接到测试数据库
        # 确保不影响生产数据
        return MockDatabase()
    
    async def create_test_players(self):
        """创建测试球员数据"""
        return [
            {
                "id": "test-player-1",
                "slug": "hato-jorrel",
                "displayName": "Hato, Jorrel",
                "position": "DF",
                "club": "Ajax",
                "league": "Eredivisie",
                "age": 19,
                "so5_scores": [68.4, 72.1, 65.8, 71.2]
            },
            {
                "id": "test-player-2", 
                "slug": "gomes-angel",
                "displayName": "Gomes, Angel",
                "position": "MF",
                "club": "Lille",
                "league": "Ligue 1",
                "age": 23,
                "so5_scores": [75.2, 73.9, 77.1, 74.5]
            }
        ]

    @pytest.mark.asyncio
    async def test_story21_data_collection_to_message_flow(self, setup_test_environment):
        """
        测试Story 2.1数据收集到消息系统的完整数据流
        关键测试：确保现有数据收集功能与新消息系统正确集成
        """
        env = await setup_test_environment
        
        # 1. 模拟Story 2.1数据收集系统发现价格变动
        price_change_data = {
            "player_id": "test-player-1",
            "old_price": 45000,
            "new_price": 39000,
            "change_percentage": -13.3,
            "timestamp": datetime.now(),
            "source": "story21_data_collector"
        }
        
        # 2. 验证数据收集功能正常运行
        await self.verify_data_collection_works(env, price_change_data)
        
        # 3. 验证消息生成功能
        messages = await self.verify_message_generation(env, price_change_data)
        
        # 4. 验证消息数据结构正确
        assert len(messages) > 0
        message = messages[0]
        assert message.message_type == "PRICE_ALERT"
        assert message.priority == "HIGH"  # 大幅度变动应为高优先级
        assert "Hato, Jorrel" in message.title
        assert "-13.3%" in message.title
    
    async def verify_data_collection_works(self, env, price_data):
        """验证现有数据收集功能完全不受影响"""
        # 模拟现有数据收集系统的工作流程
        from packages.shared.services.data_collector import DataCollectorService
        
        data_collector = DataCollectorService()
        
        # 验证数据收集器能正常处理价格数据
        result = await data_collector.process_price_change(price_data)
        
        assert result.success is True
        assert result.player_id == price_data["player_id"]
        assert result.processed_at is not None
        
        # 验证数据写入数据库
        player_data = await env["db"].get_player_by_id(price_data["player_id"])
        assert player_data is not None
        assert player_data.last_price_update is not None
    
    async def verify_message_generation(self, env, price_data):
        """验证基于数据收集的消息生成"""
        # 这里测试新的消息管理系统
        from services.message_management import MessageManagementService
        
        message_service = MessageManagementService()
        
        # 模拟消息管理服务接收到数据收集系统的事件
        await message_service.handle_price_change_event(price_data)
        
        # 验证消息已创建
        messages = await message_service.get_messages_by_player(price_data["player_id"])
        return messages

    @pytest.mark.asyncio
    async def test_sorare_api_integration(self, setup_test_environment):
        """
        测试与Sorare官方API的集成
        验证API访问权限、查询模板、响应处理
        """
        env = await setup_test_environment
        client = env["sorare_client"]
        
        # 1. 测试基本API连接
        response = await client.query("""
            query TestConnection {
                viewer {
                    id
                    nickname
                }
            }
        """)
        
        if not response.is_success:
            pytest.skip("Sorare API连接失败，跳过集成测试")
        
        # 2. 测试球员查询功能
        player_response = await client.get_player_complete("hato-jorrel")
        
        assert player_response.is_success
        assert player_response.data["player"] is not None
        
        # 3. 测试价格数据查询
        price_response = await client.query("""
            query GetPlayerPrices($slug: String!) {
                player(slug: $slug) {
                    cards {
                        latestEnglishAuction {
                            currentPrice
                        }
                    }
                }
            }
        """, {"slug": "hato-jorrel"})
        
        assert price_response.is_success

    @pytest.mark.asyncio
    async def test_database_integration_consistency(self, setup_test_environment):
        """
        测试数据库集成一致性
        验证新增表与现有表的关联关系正确
        """
        env = await setup_test_environment
        db = env["db"]
        
        # 1. 创建测试球员数据（现有表）
        player_data = {
            "id": "integration-test-player",
            "name": "Integration Test Player",
            "position": "MF",
            "club": "Test Club"
        }
        
        player_id = await db.create_player(player_data)
        assert player_id is not None
        
        # 2. 创建关联的消息数据（新增表）
        message_data = {
            "title": "Test Integration Message",
            "content": "This is a test message for integration",
            "message_type": "SYSTEM",
            "priority": "NORMAL",
            "player_id": player_id
        }
        
        message_id = await db.create_message(message_data)
        assert message_id is not None
        
        # 3. 验证外键关联正确
        message = await db.get_message_with_player(message_id)
        assert message is not None
        assert message.player_id == player_id
        assert message.player_name == "Integration Test Player"
        
        # 4. 验证级联删除（如果配置了的话）
        await db.delete_player(player_id)
        
        # 消息应该也被删除（如果配置了CASCADE）
        message_after_delete = await db.get_message(message_id)
        assert message_after_delete is None

    @pytest.mark.asyncio 
    async def test_websocket_real_time_integration(self, setup_test_environment):
        """
        测试WebSocket实时通信集成
        验证消息实时推送功能
        """
        env = await setup_test_environment
        
        # 1. 创建模拟WebSocket连接
        mock_websocket = MockWebSocketConnection()
        
        # 2. 注册WebSocket到消息服务
        from services.message_management import MessageManagementService
        message_service = MessageManagementService()
        
        await message_service.register_websocket("test-user-1", mock_websocket)
        
        # 3. 创建新消息，应该自动推送
        message_data = {
            "title": "Real-time Test Message",
            "content": "This message should be pushed via WebSocket",
            "message_type": "PRICE_ALERT",
            "priority": "HIGH"
        }
        
        message = await message_service.create_message(message_data)
        
        # 4. 验证WebSocket推送被调用
        assert mock_websocket.messages_sent > 0
        assert mock_websocket.last_message is not None
        assert mock_websocket.last_message["type"] == "new_message"
        assert mock_websocket.last_message["message"]["id"] == str(message.id)

    @pytest.mark.asyncio
    async def test_api_quota_management_integration(self, setup_test_environment):
        """
        测试API配额管理集成
        验证智能配额管理和缓存策略
        """
        env = await setup_test_environment
        client = env["sorare_client"]
        
        # 1. 模拟高频API调用
        results = []
        
        for i in range(10):  # 短时间内多次请求
            result = await client.get_player_complete("test-player-slug")
            results.append(result)
        
        # 2. 验证缓存机制工作
        # 第一次请求应该是真实API调用
        # 后续请求应该从缓存获取
        
        # 验证统计信息
        stats = client.get_stats()
        
        # 如果缓存工作正常，实际API调用应该少于10次
        actual_requests = stats["total_requests"]
        assert actual_requests < 10  # 缓存应该减少实际请求数
        
        # 3. 验证配额管理
        # 模拟配额即将耗尽的情况
        await self.simulate_quota_exhaustion(client)

    async def simulate_quota_exhaustion(self, client):
        """模拟API配额耗尽情况"""
        # 这里可以mock API响应，模拟429状态码
        # 验证系统的降级策略是否正确工作
        pass

    @pytest.mark.asyncio
    async def test_performance_benchmarks(self, setup_test_environment):
        """
        性能基准测试
        验证新系统不会显著影响现有系统性能
        """
        env = await setup_test_environment
        
        # 1. 测试消息查询性能
        start_time = datetime.now()
        
        from services.message_management import MessageManagementService
        message_service = MessageManagementService()
        
        messages = await message_service.get_user_messages(
            "test-user", 
            {"limit": 100}
        )
        
        query_time = (datetime.now() - start_time).total_seconds()
        
        # 消息查询应该在2秒内完成
        assert query_time < 2.0
        
        # 2. 测试球员详情查询性能
        start_time = datetime.now()
        
        from services.player_detail import PlayerDetailService
        player_service = PlayerDetailService()
        
        player_detail = await player_service.get_player_detail("test-player-1")
        
        detail_query_time = (datetime.now() - start_time).total_seconds()
        
        # 球员详情查询应该在5秒内完成
        assert detail_query_time < 5.0

    @pytest.mark.asyncio
    async def test_error_handling_and_recovery(self, setup_test_environment):
        """
        错误处理和恢复测试
        验证系统在各种错误情况下的鲁棒性
        """
        env = await setup_test_environment
        
        # 1. 测试API错误恢复
        await self.test_api_error_recovery(env)
        
        # 2. 测试数据库错误恢复  
        await self.test_database_error_recovery(env)
        
        # 3. 测试WebSocket连接断开恢复
        await self.test_websocket_recovery(env)

    async def test_api_error_recovery(self, env):
        """测试API错误恢复机制"""
        client = env["sorare_client"]
        
        # 模拟API临时不可用
        with patch.object(client, 'query', side_effect=Exception("API temporarily unavailable")):
            # 系统应该能够优雅处理错误
            # 并且不影响其他功能的正常运行
            
            from services.message_management import MessageManagementService
            message_service = MessageManagementService()
            
            # 创建消息功能应该仍然工作
            message = await message_service.create_message({
                "title": "Test during API outage",
                "content": "This should still work",
                "message_type": "SYSTEM",
                "priority": "NORMAL"
            })
            
            assert message is not None

    async def test_database_error_recovery(self, env):
        """测试数据库错误恢复机制"""
        # 模拟数据库连接问题
        # 验证系统的错误处理和重试机制
        pass

    async def test_websocket_recovery(self, env):
        """测试WebSocket连接恢复机制"""
        # 模拟WebSocket连接断开
        # 验证自动重连和消息缓存机制
        pass


class MockDatabase:
    """模拟数据库连接"""
    
    def __init__(self):
        self.players = {}
        self.messages = {}
        self.next_id = 1
    
    async def create_player(self, player_data):
        player_id = f"mock-player-{self.next_id}"
        self.next_id += 1
        self.players[player_id] = {**player_data, "id": player_id}
        return player_id
    
    async def get_player_by_id(self, player_id):
        return self.players.get(player_id)
    
    async def create_message(self, message_data):
        message_id = f"mock-message-{self.next_id}"
        self.next_id += 1
        self.messages[message_id] = {**message_data, "id": message_id}
        return message_id
    
    async def get_message(self, message_id):
        return self.messages.get(message_id)
    
    async def get_message_with_player(self, message_id):
        message = self.messages.get(message_id)
        if message and message.get("player_id"):
            player = self.players.get(message["player_id"])
            if player:
                return type('Message', (), {
                    **message,
                    "player_name": player["name"]
                })()
        return None
    
    async def delete_player(self, player_id):
        if player_id in self.players:
            del self.players[player_id]
            
            # 模拟级联删除
            messages_to_delete = [
                msg_id for msg_id, msg in self.messages.items() 
                if msg.get("player_id") == player_id
            ]
            
            for msg_id in messages_to_delete:
                del self.messages[msg_id]


class MockWebSocketConnection:
    """模拟WebSocket连接"""
    
    def __init__(self):
        self.messages_sent = 0
        self.last_message = None
        self.is_connected = True
    
    async def send_json(self, data):
        self.messages_sent += 1
        self.last_message = data
    
    async def close(self):
        self.is_connected = False


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])