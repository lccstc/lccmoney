# -*- coding: utf-8 -*-
"""
最终API测试 - 验证Sorare连接
"""

import asyncio
import httpx
import os


async def test_sorare_connection():
    """测试Sorare API连接"""
    print("Testing Sorare API Connection...")
    print("=" * 40)
    
    # 单个球员查询
    query = """
    query TestConnection($slug: String!) {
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
    
    headers = {
        'Content-Type': 'application/json',
        'User-Agent': 'Sorare Professional Terminal/2.1.0'
    }
    
    # 如果有API密钥就使用
    api_key = os.getenv('SORARE_API_KEY')
    if api_key:
        headers['APIKEY'] = api_key
        print(f"Using API key (length: {len(api_key)} chars)")
    else:
        print("No API key found, testing public access")
    
    test_players = ["lionel-messi", "kylian-mbappe", "erling-haaland"]
    success_count = 0
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        for player_slug in test_players:
            try:
                print(f"\nQuerying player: {player_slug}")
                
                response = await client.post(
                    'https://api.sorare.com/graphql',
                    headers=headers,
                    json={
                        'query': query,
                        'variables': {'slug': player_slug}
                    }
                )
                
                print(f"HTTP Status: {response.status_code}")
                
                if response.status_code == 200:
                    data = response.json()
                    
                    if 'errors' in data and data['errors']:
                        print(f"GraphQL Errors: {data['errors']}")
                        continue
                    
                    if 'data' in data and data['data']['player']:
                        player = data['data']['player']
                        club_name = player.get('activeClub', {}).get('displayName', 'No club')
                        avg_score = player.get('averageScore', 'N/A')
                        
                        print(f"SUCCESS: {player['displayName']}")
                        print(f"  Age: {player.get('age', 'N/A')}")
                        print(f"  Club: {club_name}")
                        print(f"  U23 Eligible: {player.get('u23Eligible', False)}")
                        print(f"  Average Score: {avg_score}")
                        
                        success_count += 1
                    else:
                        print(f"Player not found: {data}")
                else:
                    print(f"HTTP Error: {response.text}")
                    
            except Exception as e:
                print(f"Error querying {player_slug}: {str(e)}")
    
    print("\n" + "=" * 40)
    print("RESULTS:")
    print(f"Successfully queried: {success_count}/{len(test_players)} players")
    
    if success_count > 0:
        print("\nSUCCESS: API connection is working!")
        print("Story 2.1 core functionality is operational.")
        
        if not api_key:
            print("\nRECOMMENDATION: Set API key for full functionality:")
            print("  Windows: set SORARE_API_KEY=your-key-here")
            print("  Linux/Mac: export SORARE_API_KEY='your-key-here'")
            print("  Get key from: https://sorare.com/settings/api")
    else:
        print("\nFAILED: Could not connect to Sorare API")
        print("Check your internet connection and try again.")
    
    return success_count > 0


async def main():
    """主函数"""
    try:
        return await test_sorare_connection()
    except KeyboardInterrupt:
        print("\nTest interrupted by user")
        return False
    except Exception as e:
        print(f"\nUnexpected error: {str(e)}")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)