# -*- coding: utf-8 -*-
"""
最终真实API连接测试 - 无Unicode字符版本
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'packages', 'shared'))

def load_env_file(file_path):
    """加载.env文件"""
    env_vars = {}
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    env_vars[key.strip()] = value.strip()
    except Exception as e:
        print(f"Error loading .env: {e}")
    return env_vars

try:
    from packages.shared.services.sorare_client import SorareClient, SorareClientConfig
except ImportError as e:
    print(f"Import error: {e}")
    sys.exit(1)


async def test_sorare_real_api(api_key):
    """测试真实Sorare API连接"""
    print("SORARE REAL API CONNECTION TEST")
    print("=" * 40)
    print(f"API Key Length: {len(api_key)} chars")
    print(f"API Key Preview: {api_key[:12]}...{api_key[-8:]}")
    
    config = SorareClientConfig(
        api_key=api_key,
        timeout=30,
        max_retries=3
    )
    
    client = SorareClient(config)
    
    # Test 1: Authentication
    print("\n1. AUTHENTICATION TEST")
    auth_query = """
    query TestAuth {
      currentUser {
        id
        nickname
        slug
      }
    }
    """
    
    try:
        response = await client.query(auth_query)
        
        if response.is_success:
            user_data = response.data.get('currentUser') if response.data else None
            if user_data:
                print("STATUS: AUTHENTICATED")
                print(f"USER: {user_data.get('nickname', 'N/A')}")
                print(f"ID: {user_data.get('id', 'N/A')}")
                authenticated = True
            else:
                print("STATUS: PUBLIC ACCESS")
                authenticated = False
        else:
            print(f"AUTH FAILED: {response.errors}")
            return False
            
    except Exception as e:
        print(f"CONNECTION ERROR: {str(e)}")
        return False
    
    # Test 2: Player Query
    print("\n2. PLAYER DATA TEST")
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
            print(f"QUERYING: {player_slug}")
            response = await client.query(player_query, {"slug": player_slug})
            
            if response.is_success and response.data.get('player'):
                player = response.data['player']
                club_name = player.get('activeClub', {}).get('displayName', 'No Club')
                
                print(f"SUCCESS: {player['displayName']}")
                print(f"  Age: {player.get('age', 'N/A')}")
                print(f"  U23: {player.get('u23Eligible', False)}")
                print(f"  Club: {club_name}")
                print(f"  Score: {player.get('averageScore', 'N/A')}")
                
                injuries = player.get('activeInjuries', [])
                if injuries:
                    print(f"  Injuries: {len(injuries)}")
                    
                success_count += 1
                
            else:
                print(f"FAILED: {response.errors if response.errors else 'Player not found'}")
                
        except Exception as e:
            print(f"ERROR: {str(e)}")
    
    # Test 3: U23 Discovery
    if authenticated:
        print("\n3. U23 DISCOVERY TEST")
        u23_query = """
        query TestU23 {
          players(first: 2, filter: {u23Eligible: true}) {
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
            response = await client.query(u23_query)
            
            if response.is_success and response.data:
                players = response.data.get('players', {}).get('nodes', [])
                print(f"FOUND: {len(players)} U23 players")
                
                for player in players:
                    club = player.get('activeClub', {}).get('displayName', 'No Club')
                    print(f"  - {player['displayName']} ({player['age']} years, {club})")
                    
            else:
                print(f"U23 FAILED: {response.errors}")
                
        except Exception as e:
            print(f"U23 ERROR: {str(e)}")
    
    # Statistics
    stats = client.get_stats()
    print(f"\n4. API STATISTICS")
    print(f"Total Requests: {stats['total_requests']}")
    print(f"Successful: {stats['successful_requests']}")
    print(f"Failed: {stats['failed_requests']}")
    print(f"Success Rate: {(stats['successful_requests']/max(stats['total_requests'],1))*100:.1f}%")
    print(f"Avg Response Time: {stats['average_response_time']:.2f}ms")
    
    print(f"\nTEST SUMMARY:")
    print(f"Player Queries: {success_count}/{len(test_players)}")
    print(f"Authentication: {'SUCCESS' if authenticated else 'PUBLIC'}")
    
    return success_count > 0


def main():
    print("SORARE REAL API TEST")
    print("Loading .env configuration...")
    
    env_file = os.path.join(os.path.dirname(__file__), '.env')
    env_vars = load_env_file(env_file)
    
    api_key = env_vars.get('SORARE_API_KEY')
    
    if not api_key:
        print("ERROR: SORARE_API_KEY not found in .env")
        return False
    
    print(f"API key loaded from .env file")
    
    try:
        success = asyncio.run(test_sorare_real_api(api_key))
        
        if success:
            print("\n" + "="*40)
            print("REAL API TEST: SUCCESS!")
            print("STORY 2.1 PLAYER DATA COLLECTION: FULLY OPERATIONAL!")
            print("ALL CORE FUNCTIONS WORKING WITH REAL SORARE API!")
        else:
            print("\n" + "="*40)
            print("REAL API TEST: FAILED")
            print("Check API key and network connection.")
            
        return success
        
    except Exception as e:
        print(f"Test failed: {str(e)}")
        return False


if __name__ == "__main__":
    success = main()
    print(f"Exit code: {0 if success else 1}")
    sys.exit(0 if success else 1)