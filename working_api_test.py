# -*- coding: utf-8 -*-
"""
基于发现的有效API模式测试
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


async def test_working_patterns(api_key):
    """测试有效的API模式"""
    print("TESTING WORKING SORARE API PATTERNS")
    print("=" * 40)
    
    config = SorareClientConfig(
        api_key=api_key,
        timeout=20,
        max_retries=1
    )
    
    client = SorareClient(config)
    
    # Test 1: anyCards (API suggested this)
    print("\n1. TESTING anyCards (API suggested)")
    cards_query = """
    query TestAnyCards {
      anyCards(first: 2) {
        ... on Card {
          player {
            displayName
            age
            slug
          }
        }
      }
    }
    """
    
    try:
        response = await client.query(cards_query)
        
        if response.is_success and response.data:
            cards = response.data.get('anyCards', [])
            print(f"   SUCCESS: Found {len(cards)} cards")
            
            for i, card in enumerate(cards):
                if isinstance(card, dict) and 'player' in card:
                    player = card['player']
                    print(f"     Card {i+1}: {player.get('displayName')} (age: {player.get('age')})")
                    print(f"              slug: {player.get('slug')}")
        else:
            print(f"   FAILED: {response.errors}")
            
    except Exception as e:
        print(f"   ERROR: {str(e)}")
    
    # Test 2: searchPlayers without nodes
    print("\n2. TESTING searchPlayers direct")
    search_query = """
    query TestSearchPlayers {
      searchPlayers(first: 2) {
        totalCount
      }
    }
    """
    
    try:
        response = await client.query(search_query)
        
        if response.is_success and response.data:
            search_result = response.data.get('searchPlayers', {})
            total = search_result.get('totalCount', 0)
            print(f"   SUCCESS: searchPlayers available, total: {total}")
        else:
            print(f"   FAILED: {response.errors}")
            
    except Exception as e:
        print(f"   ERROR: {str(e)}")
    
    # Test 3: Try simpler football query
    print("\n3. TESTING football direct")
    football_query = """
    query TestFootball {
      football {
        competitions(first: 1) {
          name
        }
      }
    }
    """
    
    try:
        response = await client.query(football_query)
        
        if response.is_success and response.data:
            football = response.data.get('football', {})
            competitions = football.get('competitions', [])
            print(f"   SUCCESS: Football available, {len(competitions)} competitions")
            if competitions:
                print(f"            First: {competitions[0].get('name')}")
        else:
            print(f"   FAILED: {response.errors}")
            
    except Exception as e:
        print(f"   ERROR: {str(e)}")
    
    # Test 4: Try market
    print("\n4. TESTING market")
    market_query = """
    query TestMarket {
      market {
        cardEditions(first: 1) {
          name
        }
      }
    }
    """
    
    try:
        response = await client.query(market_query)
        
        if response.is_success and response.data:
            market = response.data.get('market', {})
            editions = market.get('cardEditions', [])
            print(f"   SUCCESS: Market available, {len(editions)} editions")
            if editions:
                print(f"            First edition: {editions[0].get('name')}")
        else:
            print(f"   FAILED: {response.errors}")
            
    except Exception as e:
        print(f"   ERROR: {str(e)}")
    
    # Test 5: Try nodes with a real card ID format
    print("\n5. TESTING nodes with proper ID")
    nodes_query = """
    query TestNodes {
      nodes(ids: ["player-1", "player-2"]) {
        __typename
        ... on Player {
          displayName
          slug
        }
      }
    }
    """
    
    try:
        response = await client.query(nodes_query)
        
        if response.is_success and response.data:
            nodes = response.data.get('nodes', [])
            print(f"   SUCCESS: nodes query works, {len(nodes)} results")
            for node in nodes:
                if node:
                    print(f"            Type: {node.get('__typename')}")
                    if 'displayName' in node:
                        print(f"            Player: {node.get('displayName')}")
        else:
            print(f"   FAILED: {response.errors}")
            
    except Exception as e:
        print(f"   ERROR: {str(e)}")
    
    # Stats
    stats = client.get_stats()
    success_rate = (stats['successful_requests'] / max(stats['total_requests'], 1)) * 100
    print(f"\nAPI STATS:")
    print(f"Total requests: {stats['total_requests']}")
    print(f"Successful: {stats['successful_requests']}")
    print(f"Success rate: {success_rate:.1f}%")
    
    return stats['successful_requests'] > 1  # Need more than just currentUser


def main():
    print("SORARE API WORKING PATTERNS TEST")
    
    env_file = os.path.join(os.path.dirname(__file__), '.env')
    env_vars = load_env_file(env_file)
    
    api_key = env_vars.get('SORARE_API_KEY')
    
    if not api_key:
        print("ERROR: No API key found")
        return False
    
    try:
        success = asyncio.run(test_working_patterns(api_key))
        
        if success:
            print("\n" + "="*40)
            print("WORKING PATTERNS FOUND!")
            print("Can access player data through working queries")
        else:
            print("\n" + "="*40)
            print("LIMITED ACCESS")
            print("Only basic queries are working")
            
        return success
        
    except Exception as e:
        print(f"Test failed: {str(e)}")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)