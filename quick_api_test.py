# -*- coding: utf-8 -*-
"""
快速API测试 - 无交互版本
"""

import asyncio
import httpx
import os
import json


async def test_public_api():
    """测试公共API访问"""
    print("Testing Sorare public API access...")
    
    # 使用单个球员查询测试API连接
    query = """
    query TestPublicAPI($slug: String!) {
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
    
    headers = {
        'Content-Type': 'application/json',
        'User-Agent': 'Sorare Professional Terminal/2.1.0'
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.post(
                'https://api.sorare.com/graphql',
                headers=headers,
                json={'query': query}
            )
            
            print(f"HTTP Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                
                if 'data' in data and 'player' in data['data'] and data['data']['player']:
                    player = data['data']['player']
                    print(f"SUCCESS: Retrieved player data")
                    club_name = player.get('activeClub', {}).get('displayName', 'N/A')
                    print(f"  - {player['displayName']} (age: {player.get('age', 'N/A')}, club: {club_name})")
                    
                    return True
                else:
                    print(f"RESPONSE FORMAT ERROR: {data}")
                    return False
            else:
                print(f"HTTP ERROR: {response.text}")
                return False
                
        except Exception as e:
            print(f"CONNECTION ERROR: {str(e)}")
            return False


async def test_with_api_key():
    """测试带API密钥的查询"""
    api_key = os.getenv('SORARE_API_KEY')
    
    if not api_key:
        print("\nSORARE_API_KEY not set, skipping authenticated test")
        return True
    
    print(f"\nTesting with API key (length: {len(api_key)} chars)...")
    
    query = """
    query TestAuthenticatedAPI {
      players(first: 1, filter: {u23Eligible: true}) {
        nodes {
          displayName
          age
          u23Eligible
        }
      }
    }
    """
    
    headers = {
        'Content-Type': 'application/json',
        'APIKEY': api_key,
        'User-Agent': 'Sorare Professional Terminal/2.1.0'
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.post(
                'https://api.sorare.com/graphql',
                headers=headers,
                json={'query': query}
            )
            
            print(f"Authenticated HTTP Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                
                if 'errors' in data and data['errors']:
                    print(f"GraphQL Errors: {data['errors']}")
                    return False
                
                if 'data' in data and 'players' in data['data']:
                    players = data['data']['players']['nodes']
                    print(f"SUCCESS: Retrieved {len(players)} U23 players")
                    
                    for player in players:
                        print(f"  - {player['displayName']} (age: {player['age']})")
                    
                    return True
                else:
                    print(f"Unexpected response format: {data}")
                    return False
            else:
                print(f"HTTP ERROR: {response.text}")
                return False
                
        except Exception as e:
            print(f"AUTHENTICATED TEST ERROR: {str(e)}")
            return False


async def main():
    """主测试函数"""
    print("Sorare API Quick Test")
    print("=" * 30)
    
    # 测试公共API
    public_success = await test_public_api()
    
    # 测试认证API (如果有密钥)
    auth_success = await test_with_api_key()
    
    print("\n" + "=" * 30)
    print("RESULTS:")
    print(f"Public API:        {'PASS' if public_success else 'FAIL'}")
    print(f"Authenticated API: {'PASS' if auth_success else 'SKIP/FAIL'}")
    
    overall_success = public_success
    
    if overall_success:
        print("\nBASIC API CONNECTIVITY IS WORKING!")
        print("STORY 2.1 CORE FUNCTIONALITY SHOULD WORK PROPERLY.")
        
        api_key = os.getenv('SORARE_API_KEY')
        if not api_key:
            print("\nTo test advanced features, set your API key:")
            print("   Windows: set SORARE_API_KEY=your-key-here")
            print("   Linux/Mac: export SORARE_API_KEY='your-key-here'")
    else:
        print("\nBASIC API CONNECTIVITY FAILED.")
        print("PLEASE CHECK YOUR INTERNET CONNECTION.")
    
    return overall_success


if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\nTest interrupted by user")
        exit(1)
    except Exception as e:
        print(f"\nUnexpected error: {str(e)}")
        exit(1)