"""
转会监控服务简化测试
专注于核心功能测试，避免复杂的依赖问题
"""

import pytest
from datetime import datetime, date, timedelta
from unittest.mock import AsyncMock, patch, MagicMock

from packages.shared.services.transfer_monitor import (
    TransferMonitor,
    TransferRisk,
    TransferNews,
    MembershipAnalysis,
    TransferRiskLevel,
    ContractStatus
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


class TestTransferMonitorBasic:
    """TransferMonitor基础功能测试"""
    
    def test_monitor_initialization(self):
        """测试监控器初始化"""
        mock_client = AsyncMock()
        mock_cache = AsyncMock()
        
        monitor = TransferMonitor(
            sorare_client=mock_client,
            cache_service=mock_cache
        )
        
        assert not monitor.monitoring_active
        assert monitor.monitoring_task is None
        assert monitor.monitoring_interval == 7200
        assert monitor.risk_threshold_days == 180
        assert len(monitor.risk_weights) == 4
        assert monitor.risk_weights["contract_expiry"] == 0.4
    
    def test_membership_query_format(self):
        """测试合同查询格式"""
        mock_client = AsyncMock()
        mock_cache = AsyncMock()
        monitor = TransferMonitor(mock_client, mock_cache)
        
        query = monitor._get_membership_query()
        
        assert "GetPlayerMembership" in query
        assert "activeClub" in query
        assert "activeClubMembership" in query
        assert "loanDetails" in query
        assert "transferFee" in query
        assert "memberships" in query
    
    def test_injury_query_format(self):
        """测试伤病查询格式"""
        mock_client = AsyncMock()
        mock_cache = AsyncMock()
        monitor = TransferMonitor(mock_client, mock_cache)
        
        query = monitor._get_injury_query()
        
        assert "GetPlayerInjuries" in query
        assert "activeInjuries" in query
        assert "injuries" in query
        assert "activeSuspensions" in query
    
    @pytest.mark.asyncio
    async def test_parse_membership_data(self):
        """测试解析合同数据"""
        mock_client = AsyncMock()
        mock_cache = AsyncMock()
        monitor = TransferMonitor(mock_client, mock_cache)
        
        player_data = {
            "activeClub": {
                "name": "Test Club"
            },
            "activeClubMembership": {
                "startDate": "2023-01-01T00:00:00Z",
                "endDate": "2026-12-31T23:59:59Z",
                "contractType": "permanent",
                "loanDetails": None
            },
            "memberships": [
                {
                    "club": {"name": "Previous Club"},
                    "startDate": "2020-01-01T00:00:00Z",
                    "endDate": "2022-12-31T23:59:59Z",
                    "contractType": "permanent"
                }
            ]
        }
        
        membership = monitor._parse_membership_data(player_data, "test-player")
        
        assert membership.player_slug == "test-player"
        assert membership.current_club == "Test Club"
        assert membership.contract_type == "permanent"
        assert membership.is_loan == False
        assert len(membership.transfer_history) == 1
        assert membership.contract_status == ContractStatus.ACTIVE
    
    @pytest.mark.asyncio
    async def test_parse_membership_data_with_loan(self):
        """测试解析租借合同数据"""
        mock_client = AsyncMock()
        mock_cache = AsyncMock()
        monitor = TransferMonitor(mock_client, mock_cache)
        
        player_data = {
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
        
        membership = monitor._parse_membership_data(player_data, "test-player")
        
        assert membership.is_loan == True
        assert membership.loan_parent_club == "Parent Club"
        assert membership.current_club == "Loan Club"


class TestRiskAssessmentLogic:
    """风险评估逻辑测试"""
    
    @pytest.mark.asyncio
    async def test_injury_risk_multiple_injuries(self):
        """测试多重伤病风险计算"""
        mock_client = AsyncMock()
        mock_cache = AsyncMock()
        monitor = TransferMonitor(mock_client, mock_cache)
        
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
    async def test_injury_risk_no_injuries(self):
        """测试无伤病的风险评估"""
        mock_client = AsyncMock()
        mock_cache = AsyncMock()
        monitor = TransferMonitor(mock_client, mock_cache)
        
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


# 运行器
if __name__ == "__main__":
    pytest.main([__file__, "-v"])