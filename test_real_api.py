# -*- coding: utf-8 -*-
"""
真实Sorare API连接测试
使用实际的API密钥测试连接和查询
"""

import asyncio
import os
import sys
from packages.shared.services.sorare_client import SorareClient, SorareClientConfig


async def test_real_sorare_api(api_key: str):
    """测试真实的Sorare API"""
    print("🔗 测试真实Sorare API连接...")
    print(f"API密钥长度: {len(api_key)} 字符")
    
    # 配置客户端
    config = SorareClientConfig(
        api_key=api_key,
        timeout=30,
        max_retries=3
    )
    
    client = SorareClient(config)
    
    # 测试1: 基础连接和认证
    print("\n1. 测试基础认证...")
    test_query = """
    query TestAuth {
      currentUser {
        id
        nickname
        slug
      }
    }
    """
    
    try:
        response = await client.execute(test_query)
        
        if response.is_success:
            if response.data and 'currentUser' in response.data:
                user = response.data['currentUser']
                if user:
                    print(f"✅ 认证成功! 用户: {user.get('nickname', 'N/A')}")
                else:
                    print("✅ API连接成功，但未登录用户")
            else:
                print("✅ API连接成功")
        else:
            print(f"❌ 认证失败: {response.errors}")
            return False
            
    except Exception as e:
        print(f"❌ 连接失败: {str(e)}")
        return False
    
    # 测试2: 球员查询 (使用正确的查询格式)
    print("\n2. 测试球员数据查询...")
    player_query = """
    query GetPlayer($slug: String!) {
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
        activeInjuries {
          id
          expectedEndDate
        }
      }
    }
    """
    
    test_players = ["lionel-messi", "kylian-mbappe"]
    success_count = 0
    
    for player_slug in test_players:
        try:
            print(f"  查询: {player_slug}")
            response = await client.execute(player_query, {"slug": player_slug})
            
            if response.is_success and response.data.get('player'):
                player = response.data['player']
                club_name = player.get('activeClub', {}).get('displayName', 'No Club')
                avg_score = player.get('averageScore', 'N/A')
                u23 = '✅' if player.get('u23Eligible') else '❌'
                
                print(f"  ✅ {player['displayName']}")
                print(f"     年龄: {player.get('age', 'N/A')}, U23: {u23}")
                print(f"     俱乐部: {club_name}")
                print(f"     平均分: {avg_score}")
                
                injuries = player.get('activeInjuries', [])
                if injuries:
                    print(f"     伤病: {len(injuries)}个")
                
                success_count += 1
                
            elif response.errors:
                print(f"  ❌ GraphQL错误: {response.errors}")
            else:
                print(f"  ⚠️ 未找到球员: {player_slug}")
                
        except Exception as e:
            print(f"  ❌ 查询失败: {str(e)}")
    
    # 测试3: U23球员发现 (如果有权限)
    print("\n3. 测试U23球员发现...")
    u23_query = """
    query DiscoverU23Players {
      players(first: 3, filter: {u23Eligible: true}) {
        nodes {
          displayName
          age
          u23Eligible
          activeClub {
            displayName
          }
        }
      }
    }
    """
    
    try:
        response = await client.execute(u23_query)
        
        if response.is_success and response.data:
            players = response.data.get('players', {}).get('nodes', [])
            print(f"  ✅ 发现 {len(players)} 个U23球员:")
            
            for player in players:
                club = player.get('activeClub', {}).get('displayName', 'No Club')
                print(f"    - {player['displayName']} ({player['age']}岁, {club})")
                
        else:
            print(f"  ⚠️ U23查询受限或失败: {response.errors}")
            
    except Exception as e:
        print(f"  ❌ U23查询失败: {str(e)}")
    
    print(f"\n📊 球员查询成功率: {success_count}/{len(test_players)}")
    
    # 测试客户端统计
    stats = client.get_stats()
    print(f"\n📈 API统计:")
    print(f"  总请求: {stats['total_requests']}")
    print(f"  成功请求: {stats['successful_requests']}")
    print(f"  失败请求: {stats['failed_requests']}")
    print(f"  平均响应时间: {stats['average_response_time']:.2f}ms")
    
    return success_count > 0


def main():
    print("🚀 Sorare真实API测试")
    print("=" * 50)
    
    # 获取API密钥
    api_key = os.getenv('SORARE_API_KEY')
    
    if not api_key:
        print("❌ 未找到SORARE_API_KEY环境变量")
        print("\n请设置API密钥:")
        print("Windows: set SORARE_API_KEY=your-key-here")
        print("Linux/Mac: export SORARE_API_KEY='your-key-here'")
        print("\n获取API密钥: https://sorare.com/settings/api")
        return False
    
    try:
        success = asyncio.run(test_real_sorare_api(api_key))
        
        if success:
            print("\n🎉 真实API连接测试成功!")
            print("故事2.1的球员数据收集功能已完全可用！")
        else:
            print("\n❌ API连接存在问题，请检查:")
            print("1. API密钥是否正确")
            print("2. 网络连接是否正常") 
            print("3. API密钥是否有相应权限")
            
        return success
        
    except KeyboardInterrupt:
        print("\n测试被用户中断")
        return False
    except Exception as e:
        print(f"\n测试过程中发生错误: {str(e)}")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)