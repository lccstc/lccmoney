# -*- coding: utf-8 -*-
"""
简单的Sorare API连接测试
验证API密钥和基本查询功能
"""

import os
import asyncio
import sys
import httpx
import json
from typing import Optional


def check_environment():
    """检查环境变量配置"""
    print("检查环境变量配置...")
    
    api_key = os.getenv('SORARE_API_KEY')
    if api_key:
        print(f"SORARE_API_KEY: 已设置 (长度: {len(api_key)} 字符)")
        return api_key
    else:
        print("SORARE_API_KEY: 未设置")
        return None


def prompt_for_api_key() -> Optional[str]:
    """提示用户输入API密钥"""
    print("\n请输入您的Sorare API密钥:")
    print("(可以从 https://sorare.com/settings/api 获取)")
    print("(留空将使用无认证模式测试公共数据)")
    
    api_key = input("API密钥: ").strip()
    
    if api_key:
        os.environ['SORARE_API_KEY'] = api_key
        print(f"已设置API密钥 (长度: {len(api_key)} 字符)")
        return api_key
    else:
        print("将使用无认证模式")
        return None


async def test_sorare_api(api_key: Optional[str] = None):
    """测试Sorare API连接"""
    print("\n测试Sorare API连接...")
    
    # 设置请求头
    headers = {
        'Content-Type': 'application/json',
        'User-Agent': 'Sorare Professional Terminal/2.1.0'
    }
    
    if api_key:
        headers['APIKEY'] = api_key
    
    # 简单的测试查询
    query = """
    query TestConnection {
      competitions(first: 3) {
        nodes {
          id
          name
          displayName
          country {
            name
            code
          }
        }
      }
    }
    """
    
    # 执行查询
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            print("发送GraphQL查询...")
            response = await client.post(
                'https://api.sorare.com/graphql',
                headers=headers,
                json={'query': query}
            )
            
            if response.status_code == 200:
                data = response.json()
                
                if 'errors' in data and data['errors']:
                    print(f"GraphQL错误: {data['errors']}")
                    return False
                
                if 'data' in data and 'competitions' in data['data']:
                    competitions = data['data']['competitions']['nodes']
                    print(f"成功获取 {len(competitions)} 个联赛:")
                    
                    for comp in competitions:
                        country_name = comp.get('country', {}).get('name', 'Unknown')
                        print(f"  - {comp['displayName']} ({country_name})")
                    
                    return True
                else:
                    print("响应格式不正确")
                    return False
            else:
                print(f"HTTP错误: {response.status_code}")
                print(f"响应内容: {response.text}")
                return False
                
        except Exception as e:
            print(f"连接失败: {str(e)}")
            return False


async def test_player_query(api_key: Optional[str] = None):
    """测试球员查询"""
    print("\n测试球员数据查询...")
    
    headers = {
        'Content-Type': 'application/json',
        'User-Agent': 'Sorare Professional Terminal/2.1.0'
    }
    
    if api_key:
        headers['APIKEY'] = api_key
    
    # 球员查询
    query = """
    query TestPlayer($slug: String!) {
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
      }
    }
    """
    
    test_players = ["kylian-mbappe", "lionel-messi"]
    success_count = 0
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        for player_slug in test_players:
            try:
                print(f"查询球员: {player_slug}")
                response = await client.post(
                    'https://api.sorare.com/graphql',
                    headers=headers,
                    json={
                        'query': query,
                        'variables': {'slug': player_slug}
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    
                    if 'errors' not in data and 'data' in data and data['data']['player']:
                        player = data['data']['player']
                        club_name = player.get('activeClub', {}).get('displayName', 'N/A')
                        print(f"  成功: {player['displayName']} (年龄: {player.get('age', 'N/A')}, 俱乐部: {club_name})")
                        success_count += 1
                    else:
                        print(f"  未找到或错误: {data.get('errors', 'Unknown error')}")
                else:
                    print(f"  HTTP错误: {response.status_code}")
                    
            except Exception as e:
                print(f"  查询失败: {str(e)}")
    
    print(f"\n成功查询 {success_count}/{len(test_players)} 个球员")
    return success_count > 0


def print_setup_instructions():
    """打印设置说明"""
    print("\n环境变量设置说明:")
    print("Windows (命令提示符):")
    print("  set SORARE_API_KEY=your-api-key-here")
    print("  set ENVIRONMENT=development")
    print()
    print("Windows (PowerShell):")
    print("  $env:SORARE_API_KEY=\"your-api-key-here\"")
    print("  $env:ENVIRONMENT=\"development\"")
    print()
    print("Linux/Mac:")
    print("  export SORARE_API_KEY='your-api-key-here'")
    print("  export ENVIRONMENT='development'")
    print()
    print("API密钥获取:")
    print("  1. 访问 https://sorare.com/settings/api")
    print("  2. 登录您的Sorare账户")
    print("  3. 创建新的API密钥")


async def main():
    """主函数"""
    print("Sorare API连接测试")
    print("=" * 40)
    
    # 检查环境变量
    api_key = check_environment()
    
    # 如果没有API密钥，提示用户输入
    if not api_key:
        api_key = prompt_for_api_key()
    
    # 测试基本连接
    basic_success = await test_sorare_api(api_key)
    if not basic_success:
        print("\n基本连接测试失败")
        print_setup_instructions()
        return False
    
    # 测试球员查询
    player_success = await test_player_query(api_key)
    
    # 总结结果
    print("\n" + "=" * 40)
    print("测试结果总结:")
    print(f"基本连接: {'成功' if basic_success else '失败'}")
    print(f"球员查询: {'成功' if player_success else '失败'}")
    
    if basic_success:
        print("\nAPI连接正常！故事2.1的核心功能可以工作。")
        if api_key:
            print("建议将API密钥设置为环境变量以便后续使用。")
    else:
        print("\n连接存在问题，请检查网络和配置。")
        print_setup_instructions()
    
    return basic_success


if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n测试被用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n测试过程中发生错误: {str(e)}")
        sys.exit(1)