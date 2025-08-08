"""
转会监控服务测试
测试TransferMonitor的各种功能
"""

import pytest
import asyncio
from datetime import datetime, date, timedelta
from unittest.mock import AsyncMock, patch, MagicMock

from packages.shared.services.transfer_monitor import (
    TransferMonitor,
    TransferRisk,
    TransferNews,
    MembershipAnalysis,
    TransferRiskLevel,
    ContractStatus,
    get_transfer_monitor
)
from packages.shared.services.sorare_client import GraphQLResponse


class TestTransferRisk:
    """TransferRisk数据类测试"""
    
    def test_risk_creation(self):
        """测试风险对象创建"""
        risk = TransferRisk(
            player_slug="test-player",
            risk_level=TransferRiskLevel.HIGH,
            risk_score=75.0,
            risk_factors=["合同即将到期", "伤病风险"],
            contract_expires=date(2025, 12, 31)
        )
        
        assert risk.player_slug == "test-player"
        assert risk.risk_level == TransferRiskLevel.HIGH
        assert risk.risk_score == 75.0
        assert risk.is_high_risk == True
        assert len(risk.risk_factors) == 2
    
    def test_days_to_contract_expiry(self):
        """测试合同到期天数计算"""
        # 测试未来日期
        future_date = date.today() + timedelta(days=90)
        risk = TransferRisk(
            player_slug="test",
            risk_level=TransferRiskLevel.MEDIUM,
            risk_score=50.0,
            risk_factors=[],
            contract_expires=future_date
        )
        
        assert risk.days_to_contract_expiry == 90
        
        # 测试无合同到期日期
        risk_no_date = TransferRisk(
            player_slug="test",
            risk_level=TransferRiskLevel.LOW,
            risk_score=20.0,
            risk_factors=[]
        )
        
        assert risk_no_date.days_to_contract_expiry is None
    
    def test_high_risk_detection(self):
        """测试高风险检测"""
        high_risk = TransferRisk(
            player_slug="test",
            risk_level=TransferRiskLevel.HIGH,
            risk_score=80.0,
            risk_factors=[]
        )
        assert high_risk.is_high_risk == True
        
        critical_risk = TransferRisk(
            player_slug="test",
            risk_level=TransferRiskLevel.CRITICAL,
            risk_score=95.0,
            risk_factors=[]
        )
        assert critical_risk.is_high_risk == True
        
        low_risk = TransferRisk(
            player_slug="test",
            risk_level=TransferRiskLevel.LOW,
            risk_score=20.0,
            risk_factors=[]
        )
        assert low_risk.is_high_risk == False


class TestMembershipAnalysis:
    """MembershipAnalysis数据类测试"""
    
    def test_contract_status_active(self):
        """测试正常合同状态"""
        membership = MembershipAnalysis(
            player_slug="test-player",
            current_club="Test Club",
            contract_end=date.today() + timedelta(days=365)  # 1年后到期
        )
        
        assert membership.contract_status == ContractStatus.ACTIVE
        assert membership.is_free_agent_soon == False
    
    def test_contract_status_expiring_soon(self):
        """测试即将到期合同"""
        membership = MembershipAnalysis(
            player_slug="test-player",
            current_club="Test Club",
            contract_end=date.today() + timedelta(days=90)  # 3个月后到期
        )
        
        assert membership.contract_status == ContractStatus.EXPIRING_SOON
        assert membership.is_free_agent_soon == True
    
    def test_contract_status_expired(self):
        """测试已到期合同"""
        membership = MembershipAnalysis(
            player_slug="test-player",
            current_club="Test Club",
            contract_end=date.today() - timedelta(days=30)  # 已过期
        )
        
        assert membership.contract_status == ContractStatus.EXPIRED
        assert membership.is_free_agent_soon == True
    
    def test_contract_status_unknown(self):
        """测试未知合同状态"""
        membership = MembershipAnalysis(
            player_slug="test-player",
            current_club="Test Club"
            # 无合同到期日期
        )
        
        assert membership.contract_status == ContractStatus.UNKNOWN
        assert membership.is_free_agent_soon == False


class TestTransferNews:
    """TransferNews数据类测试"""
    
    def test_news_creation(self):
        """测试新闻对象创建"""
        news = TransferNews(
            id="news123",
            player_slug="test-player",
            headline="Player linked with move",
            summary="Test transfer news",
            source="Sky Sports",
            published_at=datetime.now(),
            sentiment="positive",
            reliability_score=85.0,
            mentioned_clubs=["Barcelona", "Real Madrid"]
        )
        
        assert news.player_slug == "test-player"
        assert news.is_reliable == True  # 85.0 >= 70.0
        assert len(news.mentioned_clubs) == 2
        assert news.is_recent() == True
    
    def test_news_reliability(self):
        """测试新闻可靠性判断"""
        reliable_news = TransferNews(
            id="1",
            player_slug="test",
            headline="Test",
            summary="Test",
            source="Test",
            published_at=datetime.now(),
            sentiment="neutral",
            reliability_score=75.0,
            mentioned_clubs=[]
        )
        assert reliable_news.is_reliable == True
        
        unreliable_news = TransferNews(
            id="2",
            player_slug="test",
            headline="Test",
            summary="Test",
            source="Test",
            published_at=datetime.now(),
            sentiment="neutral",
            reliability_score=60.0,
            mentioned_clubs=[]
        )
        assert unreliable_news.is_reliable == False
    
    def test_news_recency(self):
        """测试新闻时效性"""
        # 最近新闻
        recent_news = TransferNews(
            id="1",
            player_slug="test",
            headline="Test",
            summary="Test",
            source="Test",
            published_at=datetime.now() - timedelta(hours=2),
            sentiment="neutral",
            reliability_score=70.0,
            mentioned_clubs=[]
        )
        assert recent_news.is_recent(hours=24) == True
        assert recent_news.is_recent(hours=1) == False
        
        # 过时新闻
        old_news = TransferNews(
            id="2",
            player_slug="test",
            headline="Test",
            summary="Test",
            source="Test",
            published_at=datetime.now() - timedelta(days=2),
            sentiment="neutral",
            reliability_score=70.0,
            mentioned_clubs=[]
        )
        assert old_news.is_recent() == False


class TestTransferMonitor:
    """TransferMonitor主类测试"""
    
    @pytest.fixture
    def mock_client(self):
        """模拟Sorare客户端"""
        client = AsyncMock()
        return client
    
    @pytest.fixture
    def mock_cache(self):
        """模拟缓存服务"""
        cache = AsyncMock()
        cache.get.return_value = None
        cache.set.return_value = True
        return cache
    
    @pytest.fixture
    def monitor(self, mock_client, mock_cache):
        """TransferMonitor实例"""
        monitor = TransferMonitor(
            sorare_client=mock_client,
            cache_service=mock_cache
        )
        return monitor
    
    @pytest.mark.asyncio
    async def test_monitor_initialization(self, monitor):
        """测试监控器初始化"""
        await monitor.initialize()
        assert not monitor.monitoring_active
        assert monitor.monitoring_task is None
        assert monitor.monitoring_interval == 7200
        assert monitor.risk_threshold_days == 180
        assert len(monitor.risk_weights) == 4
    
    @pytest.mark.asyncio
    async def test_get_membership_details_success(self, monitor, mock_client):
        """测试成功获取合同详情"""
        await monitor.initialize()
        # 模拟API响应
        mock_response = GraphQLResponse(
            data={
                "player": {
                    "id": "player123",
                    "slug": "test-player",
                    "displayName": "Test Player",
                    "activeClub": {
                        "name": "Test Club"
                    },
                    "activeClubMembership": {
                        "startDate": "2023-01-01T00:00:00Z",
                        "endDate": "2026-12-31T23:59:59Z",
                        "contractType": "permanent",
                        "loanDetails": None
                    },
                    "memberships": []
                }
            }
        )
        
        mock_client.query.return_value = mock_response
        
        membership = await monitor.get_player_membership_details("test-player")
        
        assert membership is not None
        assert membership.player_slug == "test-player"
        assert membership.current_club == "Test Club"
        assert membership.contract_type == "permanent"
        assert membership.is_loan == False
        assert membership.contract_status == ContractStatus.ACTIVE
    
    @pytest.mark.asyncio 
    async def test_get_membership_details_with_loan(self, monitor, mock_client):
        """测试租借合同详情"""
        await monitor.initialize()
        mock_response = GraphQLResponse(
            data={
                "player": {
                    "id": "player123",
                    "slug": "test-player",
                    "displayName": "Test Player",
                    "activeClub": {
                        "name": "Loan Club"
                    },
                    "activeClubMembership": {
                        "startDate": "2024-01-01T00:00:00Z",
                        "endDate": "2025-06-30T23:59:59Z",
                        "contractType": "loan",
                        "loanDetails": {
                            "parentClub": {
                                "name": "Parent Club"
                            }
                        }
                    },
                    "memberships": []
                }
            }
        )
        
        mock_client.query.return_value = mock_response
        
        membership = await monitor.get_player_membership_details("test-player")
        
        assert membership.is_loan == True
        assert membership.loan_parent_club == "Parent Club"
    
    @pytest.mark.asyncio
    async def test_assess_transfer_risk_high_risk(self, monitor):
        """测试高风险评估"""
        await monitor.initialize()
        # 模拟合同即将到期的情况
        with patch.object(monitor, 'get_player_membership_details') as mock_membership:
            mock_membership.return_value = MembershipAnalysis(
                player_slug="test-player",
                current_club="Test Club",
                contract_end=date.today() + timedelta(days=60)  # 2个月后到期
            )
            
            # 模拟其他风险评估方法 - 调整分数达到高风险阈值
            with patch.object(monitor, '_assess_injury_risk', return_value=50.0), \
                 patch.object(monitor, '_assess_news_sentiment_risk', return_value=60.0), \
                 patch.object(monitor, '_assess_club_financial_risk', return_value=40.0):
                
                risk = await monitor.assess_transfer_risk("test-player")
                
                assert risk.player_slug == "test-player"
                assert risk.is_high_risk == True
                assert "合同60天后到期" in risk.risk_factors
    
    @pytest.mark.asyncio
    async def test_assess_transfer_risk_low_risk(self, monitor):
        """测试低风险评估"""
        await monitor.initialize()
        # 模拟合同正常的情况
        with patch.object(monitor, 'get_player_membership_details') as mock_membership:
            mock_membership.return_value = MembershipAnalysis(
                player_slug="test-player",
                current_club="Test Club",
                contract_end=date.today() + timedelta(days=730)  # 2年后到期
            )
            
            # 模拟低风险情况
            with patch.object(monitor, '_assess_injury_risk', return_value=10.0), \
                 patch.object(monitor, '_assess_news_sentiment_risk', return_value=15.0), \
                 patch.object(monitor, '_assess_club_financial_risk', return_value=10.0):
                
                risk = await monitor.assess_transfer_risk("test-player")
                
                assert risk.risk_level == TransferRiskLevel.LOW
                assert risk.is_high_risk == False
    
    @pytest.mark.asyncio
    async def test_injury_risk_assessment(self, monitor, mock_client):
        """测试伤病风险评估"""
        await monitor.initialize()
        # 模拟有伤病的API响应
        mock_response = GraphQLResponse(
            data={
                "player": {
                    "activeInjuries": [
                        {
                            "id": "injury1",
                            "injuryType": "muscle",
                            "severity": "minor"
                        },
                        {
                            "id": "injury2", 
                            "injuryType": "knee",
                            "severity": "major"
                        }
                    ]
                }
            }
        )
        
        mock_client.query.return_value = mock_response
        
        risk = await monitor._assess_injury_risk("test-player")
        
        # 2个伤病 × 25分 = 50分
        assert risk == 50.0
    
    @pytest.mark.asyncio
    async def test_injury_risk_no_injuries(self, monitor, mock_client):
        """测试无伤病的风险评估"""
        await monitor.initialize()
        mock_response = GraphQLResponse(
            data={
                "player": {
                    "activeInjuries": []
                }
            }
        )
        
        mock_client.query.return_value = mock_response
        
        risk = await monitor._assess_injury_risk("test-player")
        
        assert risk == 10.0  # 无伤病低风险
    
    @pytest.mark.asyncio
    async def test_start_stop_monitoring(self, monitor):
        """测试启动和停止监控"""
        await monitor.initialize()
        # 启动监控
        await monitor.start_monitoring()
        assert monitor.monitoring_active
        assert monitor.monitoring_task is not None
        
        # 等待一小段时间
        await asyncio.sleep(0.1)
        
        # 停止监控
        await monitor.stop_monitoring()
        assert not monitor.monitoring_active
        assert monitor.monitoring_task is None
    
    @pytest.mark.asyncio
    async def test_membership_query_format(self, monitor):
        """测试合同查询格式"""
        await monitor.initialize()
        query = monitor._get_membership_query()
        
        assert "GetPlayerMembership" in query
        assert "activeClub" in query
        assert "activeClubMembership" in query
        assert "loanDetails" in query
        assert "transferFee" in query
        assert "memberships" in query
    
    @pytest.mark.asyncio
    async def test_injury_query_format(self, monitor):
        """测试伤病查询格式"""
        await monitor.initialize()
        query = monitor._get_injury_query()
        
        assert "GetPlayerInjuries" in query
        assert "activeInjuries" in query
        assert "injuries" in query
        assert "activeSuspensions" in query


class TestGlobalFunctions:
    """测试全局函数"""
    
    @pytest.mark.asyncio
    async def test_get_transfer_monitor_singleton(self):
        """测试全局监控器单例模式"""
        # 清理可能存在的实例
        import packages.shared.services.transfer_monitor as monitor_module
        monitor_module._transfer_monitor_instance = None
        
        monitor1 = await get_transfer_monitor()
        monitor2 = await get_transfer_monitor()
        
        assert monitor1 is monitor2  # 应该是同一个实例
        assert isinstance(monitor1, TransferMonitor)


# 运行器
if __name__ == "__main__":
    pytest.main([__file__, "-v"])