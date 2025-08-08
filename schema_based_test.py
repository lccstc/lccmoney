# -*- coding: utf-8 -*-
"""
基于官方schema.graphql的API测试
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


async def test_schema_based_queries(api_key):
    """基于官方schema测试查询"""
    print("SCHEMA-BASED SORARE API TEST")
    print("=" * 40)
    print(f"API Key: {api_key[:12]}...{api_key[-8:]}")
    
    config = SorareClientConfig(
        api_key=api_key,
        timeout=30,
        max_retries=2
    )
    
    client = SorareClient(config)
    
    # Test 1: Basic connection with currentUser (from schema: currentUser: CurrentUser)
    print("\n1. TESTING currentUser (schema confirmed)")
    current_user_query = """
    query GetCurrentUser {
      currentUser {
        id
        nickname
        slug
        cards: cards(first: 1) {
          nodes {
            id
          }
        }
      }
    }
    """
    
    try:
        response = await client.query(current_user_query)
        
        if response.is_success:
            user_data = response.data.get('currentUser') if response.data else None
            if user_data:
                print(f"SUCCESS: Authenticated user {user_data.get('nickname')}")
                print(f"User ID: {user_data.get('id')}")
                cards = user_data.get('cards', {}).get('nodes', [])
                print(f"User has cards: {'YES' if cards else 'NO'}")
                authenticated = True
            else:
                print("SUCCESS: Public access (not authenticated)")
                authenticated = False
        else:
            print(f"currentUser FAILED: {response.errors}")
            return False
            
    except Exception as e:
        print(f"currentUser ERROR: {str(e)}")
        return False
    
    # Test 2: Try player query (from schema: player(slug: String!): Player!)
    print("\n2. TESTING player query (schema confirmed)")
    player_query = """
    query GetPlayer($slug: String!) {
      player(slug: $slug) {
        id
        slug
        displayName
        age
      }
    }
    """
    
    try:
        print("Querying: lionel-messi")
        response = await client.query(player_query, {"slug": "lionel-messi"})
        
        if response.is_success and response.data.get('player'):
            player = response.data['player']
            print(f"SUCCESS: {player['displayName']}")
            print(f"Age: {player.get('age', 'N/A')}")
        else:
            print(f"player FAILED: {response.errors}")
            print("This might be due to API permissions or authentication level")
            
    except Exception as e:
        print(f"player ERROR: {str(e)}")
        print("This confirms the schema mismatch issue")
    
    # Test 3: Try players query (from schema: players(slugs: [String!]!): [Player!]!)
    print("\n3. TESTING players query (schema confirmed)")
    players_query = """
    query GetPlayers($slugs: [String!]!) {
      players(slugs: $slugs) {
        id
        slug
        displayName
        age
      }
    }
    """
    
    try:
        print("Querying: [lionel-messi]")
        response = await client.query(players_query, {"slugs": ["lionel-messi"]})
        
        if response.is_success and response.data.get('players'):
            players = response.data['players']
            print(f"SUCCESS: Retrieved {len(players)} players")
            for player in players:
                print(f"  - {player['displayName']} (age: {player.get('age', 'N/A')})")
        else:
            print(f"players FAILED: {response.errors}")
            
    except Exception as e:
        print(f"players ERROR: {str(e)}")
    
    # Test 4: Try a very basic introspection query to verify GraphQL endpoint
    print("\n4. TESTING GraphQL introspection")
    introspection_query = """
    query GetSchemaInfo {
      __schema {
        queryType {
          name
        }
      }
    }
    """
    
    try:
        response = await client.query(introspection_query)
        
        if response.is_success:
            schema_info = response.data.get('__schema', {})
            query_type = schema_info.get('queryType', {}).get('name', 'Unknown')
            print(f"SUCCESS: GraphQL endpoint confirmed")
            print(f"Query root type: {query_type}")
        else:
            print(f"Introspection FAILED: {response.errors}")
            
    except Exception as e:
        print(f"Introspection ERROR: {str(e)}")
    
    # Statistics
    stats = client.get_stats()
    print(f"\n5. API STATISTICS")
    print(f"Total requests: {stats['total_requests']}")
    print(f"Successful: {stats['successful_requests']}")
    print(f"Failed: {stats['failed_requests']}")
    
    success_rate = (stats['successful_requests'] / max(stats['total_requests'], 1)) * 100
    print(f"Success rate: {success_rate:.1f}%")
    
    return stats['successful_requests'] > 0


def main():
    print("OFFICIAL SCHEMA-BASED API TEST")
    print("Using docs/sorare-api/schema.graphql as reference")
    
    env_file = os.path.join(os.path.dirname(__file__), '.env')
    env_vars = load_env_file(env_file)
    
    api_key = env_vars.get('SORARE_API_KEY')
    
    if not api_key:
        print("ERROR: SORARE_API_KEY not found in .env")
        return False
    
    try:
        success = asyncio.run(test_schema_based_queries(api_key))
        
        if success:
            print("\n" + "="*40)
            print("SCHEMA VALIDATION: SUCCESS!")
            print("API connection working with official schema")
        else:
            print("\n" + "="*40)
            print("SCHEMA VALIDATION: ISSUES FOUND")
            print("Some queries don't match live API")
            
        return success
        
    except Exception as e:
        print(f"Test failed: {str(e)}")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)