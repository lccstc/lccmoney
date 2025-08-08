#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sorare API连接测试脚本
用于验证API密钥设置和基本连接功能
"""

import os
import asyncio
import sys
from typing import Optional

# 添加项目路径
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(project_root, 'packages', 'shared'))

try:
    from packages.shared.services.sorare_client import SorareClient, SorareClientConfig
    from packages.shared.config.sorare_config import get_config
except ImportError as e:
    print("导入错误:", str(e))
    print("请确保你在项目根目录运行此脚本")
    sys.exit(1)


def check_environment():
    """检查环境变量配置"""
    print("🔍 检查环境变量配置...")
    
    api_key = os.getenv('SORARE_API_KEY')
    if api_key:
        print(f"✅ SORARE_API_KEY: 已设置 (长度: {len(api_key)} 字符)")
        return api_key
    else:
        print("❌ SORARE_API_KEY: 未设置")
        return None


def prompt_for_api_key() -> Optional[str]:
    """提示用户输入API密钥"""
    print("\n📝 请输入您的Sorare API密钥:")
    print("   (可以从 https://sorare.com/settings/api 获取)")
    print("   (留空将使用无认证模式测试公共数据)")
    
    api_key = input("API密钥: ").strip()
    
    if api_key:
        # 临时设置环境变量
        os.environ['SORARE_API_KEY'] = api_key
        print(f"✅ 已设置API密钥 (长度: {len(api_key)} 字符)")
        return api_key
    else:
        print("⚠️ 将使用无认证模式")
        return None


async def test_basic_connection(api_key: Optional[str] = None):
    """测试基本API连接"""
    print("\n🔗 测试基本API连接...")
    
    config = SorareClientConfig(
        api_key=api_key,
        timeout=15,
        max_retries=2
    )
    
    client = SorareClient(config)
    
    # 测试1: 简单的公共查询
    simple_query = """
    query TestConnection {
      competitions(first: 1) {
        nodes {
          id
          name
          displayName
        }
      }
    }
    """
    
    try:
        print("   测试公共数据查询...")
        response = await client.execute(simple_query)
        
        if response.is_success:
            competitions = response.data.get('competitions', {}).get('nodes', [])
            if competitions:
                comp = competitions[0]
                print(f"   ✅ 连接成功! 获取到联赛: {comp.get('displayName', comp.get('name'))}")
            else:
                print("   ✅ 连接成功但无数据返回")
        else:
            print(f"   ❌ 查询失败: {response.errors}")
            return False
            
    except Exception as e:
        print(f"   ❌ 连接失败: {str(e)}")
        return False
    
    return True


async def test_player_query(api_key: Optional[str] = None):
    """测试球员数据查询"""
    print("\n⚽ 测试球员数据查询...")
    
    config = SorareClientConfig(
        api_key=api_key,
        timeout=15,
        max_retries=2
    )
    
    client = SorareClient(config)
    
    # 测试热门球员查询
    player_query = """
    query TestPlayerQuery($slug: String!) {
      player(slug: $slug) {
        id
        slug
        displayName
        age
        u23Eligible
        activeClub {
          name
          displayName
        }
        averageScore(type: LAST_FIFTEEN_SO5_AVERAGE_SCORE)
      }
    }
    """
    
    # 测试几个知名球员
    test_players = ["kylian-mbappe", "erling-haaland", "lionel-messi"]
    
    success_count = 0
    for player_slug in test_players:
        try:
            print(f"   查询球员: {player_slug}")
            response = await client.execute(player_query, {"slug": player_slug})
            
            if response.is_success and response.data.get('player'):
                player = response.data['player']
                print(f"   ✅ {player['displayName']} (年龄: {player.get('age', 'N/A')}, "
                      f"俱乐部: {player.get('activeClub', {}).get('displayName', 'N/A')})")
                success_count += 1
            else:
                print(f"   ⚠️ 未找到球员 {player_slug}")
                
        except Exception as e:
            print(f"   ❌ 查询 {player_slug} 失败: {str(e)}")
    
    print(f"\n   📊 成功查询 {success_count}/{len(test_players)} 个球员")
    return success_count > 0


async def test_u23_discovery(api_key: Optional[str] = None):
    """测试U23球员发现功能"""
    print("\n🌟 测试U23球员发现功能...")
    
    if not api_key:
        print("   ⚠️ 需要API密钥才能进行高级查询，跳过此测试")
        return True
    
    config = SorareClientConfig(api_key=api_key, timeout=20)
    client = SorareClient(config)
    
    # U23发现查询
    u23_query = """
    query TestU23Discovery {
      players(first: 5, filter: {
        u23Eligible: true
        activeClub: {exists: true}
      }) {
        nodes {
          id
          slug
          displayName
          age
          u23Eligible
          activeClub {
            name
            displayName
          }
          averageScore(type: LAST_FIFTEEN_SO5_AVERAGE_SCORE)
        }
      }
    }
    """
    
    try:
        response = await client.execute(u23_query)
        
        if response.is_success:
            players = response.data.get('players', {}).get('nodes', [])
            print(f"   ✅ 发现 {len(players)} 个U23球员:")
            
            for player in players[:3]:  # 只显示前3个
                club_name = player.get('activeClub', {}).get('displayName', 'N/A')
                avg_score = player.get('averageScore', 'N/A')
                print(f"     - {player['displayName']} ({player['age']}岁, {club_name}, 评分: {avg_score})")
                
            return True
        else:
            print(f"   ❌ U23查询失败: {response.errors}")
            return False
            
    except Exception as e:
        print(f"   ❌ U23发现测试失败: {str(e)}")
        return False


def print_recommendations():
    """打印配置建议"""
    print("\n📋 配置建议:")
    print("   1. 设置环境变量:")
    print("      export SORARE_API_KEY='your-api-key-here'")
    print("      export ENVIRONMENT='development'")
    print("      export DEBUG='true'")
    print()
    print("   2. Windows用户请使用:")
    print("      set SORARE_API_KEY=your-api-key-here")
    print("      set ENVIRONMENT=development")
    print("      set DEBUG=true")
    print()
    print("   3. API密钥获取:")
    print("      访问 https://sorare.com/settings/api")
    print("      登录后创建新的API密钥")


async def main():
    """主测试函数"""
    print("🚀 Sorare API连接测试")
    print("=" * 50)
    
    # 检查环境变量
    api_key = check_environment()
    
    # 如果没有API密钥，提示用户输入
    if not api_key:
        api_key = prompt_for_api_key()
    
    print("\n📋 开始API功能测试...")
    
    # 测试基本连接
    basic_success = await test_basic_connection(api_key)
    if not basic_success:
        print("\n❌ 基本连接测试失败，请检查网络连接")
        print_recommendations()
        return False
    
    # 测试球员查询
    player_success = await test_player_query(api_key)
    if not player_success:
        print("\n⚠️ 球员查询测试部分失败")
    
    # 测试U23功能
    u23_success = await test_u23_discovery(api_key)
    
    # 总结
    print("\n" + "=" * 50)
    print("📊 测试结果总结:")
    print(f"   基本连接: {'✅ 成功' if basic_success else '❌ 失败'}")
    print(f"   球员查询: {'✅ 成功' if player_success else '❌ 失败'}")
    print(f"   U23发现:  {'✅ 成功' if u23_success else '⚠️ 跳过/失败'}")
    
    if basic_success and player_success:
        print("\n🎉 API连接测试通过！故事2.1的核心功能可以正常工作。")
        if not u23_success and api_key:
            print("💡 U23功能需要进一步调试，但不影响核心功能。")
    else:
        print("\n⚠️ 部分功能存在问题，建议检查配置。")
        print_recommendations()
    
    return basic_success and player_success


if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n👋 测试被用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 测试过程中发生意外错误: {str(e)}")
        sys.exit(1)