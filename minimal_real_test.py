# -*- coding: utf-8 -*-
"""
最小化真实API测试 - 只使用最基础的查询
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


async def test_minimal_api(api_key):
    """最小化API测试"""
    print("MINIMAL REAL API TEST")
    print("=" * 30)
    print(f"API Key: {api_key[:10]}...{api_key[-6:]}")
    
    config = SorareClientConfig(
        api_key=api_key,
        timeout=20,
        max_retries=1
    )
    
    client = SorareClient(config)
    
    # Test 1: Simplest possible currentUser
    print("\n1. BASIC currentUser test")
    basic_user_query = """
    query BasicUser {
      currentUser {
        id
        nickname
      }
    }
    """
    
    try:
        response = await client.query(basic_user_query)
        
        if response.is_success:
            user = response.data.get('currentUser') if response.data else None
            if user:
                print(f"SUCCESS: User {user.get('nickname', 'N/A')}")
                authenticated = True
            else:
                print("SUCCESS: Public API access")
                authenticated = False
        else:
            print(f"FAILED: {response.errors}")
            return False
            
    except Exception as e:
        print(f"ERROR: {str(e)}")
        return False
    
    # Test 2: Try GraphQL introspection to verify endpoint
    print("\n2. INTROSPECTION test")
    introspect_query = """
    query Introspect {
      __schema {
        queryType {
          name
        }
      }
    }
    """
    
    try:
        response = await client.query(introspect_query)
        
        if response.is_success:
            schema_data = response.data.get('__schema', {})
            query_type = schema_data.get('queryType', {}).get('name', 'Unknown')
            print(f"SUCCESS: GraphQL working, root type: {query_type}")
        else:
            print(f"INTROSPECTION FAILED: {response.errors}")
            
    except Exception as e:
        print(f"INTROSPECTION ERROR: {str(e)}")
    
    # Test 3: Try to list available query fields
    print("\n3. QUERY FIELDS discovery")
    fields_query = """
    query QueryFields {
      __type(name: "Query") {
        fields {
          name
          description
        }
      }
    }
    """
    
    try:
        response = await client.query(fields_query)
        
        if response.is_success:
            query_type = response.data.get('__type', {})
            fields = query_type.get('fields', [])
            print(f"SUCCESS: Found {len(fields)} query fields")
            
            # Look for player-related fields
            player_fields = [f for f in fields if 'player' in f.get('name', '').lower()]
            print(f"Player-related fields: {len(player_fields)}")
            for field in player_fields[:5]:  # Show first 5
                print(f"  - {field.get('name')}: {field.get('description', 'No description')[:50]}")
                
        else:
            print(f"FIELDS DISCOVERY FAILED: {response.errors}")
            
    except Exception as e:
        print(f"FIELDS ERROR: {str(e)}")
    
    # Test 4: If we found player fields, try the simplest one
    if authenticated:
        print("\n4. AUTHENTICATED PLAYER TEST")
        simple_player_query = """
        query SimplePlayer($slug: String!) {
          player(slug: $slug) {
            slug
            displayName
          }
        }
        """
        
        try:
            response = await client.query(simple_player_query, {"slug": "lionel-messi"})
            
            if response.is_success and response.data.get('player'):
                player = response.data['player']
                print(f"SUCCESS: Found player {player.get('displayName')}")
            else:
                print(f"PLAYER QUERY FAILED: {response.errors}")
                
        except Exception as e:
            print(f"PLAYER ERROR: {str(e)}")
    
    # Stats
    stats = client.get_stats()
    print(f"\nSTATS:")
    print(f"Requests: {stats['total_requests']}")
    print(f"Success: {stats['successful_requests']}")
    print(f"Failed: {stats['failed_requests']}")
    
    return stats['successful_requests'] > 0


def main():
    print("MINIMAL SORARE API CONNECTION TEST")
    
    env_file = os.path.join(os.path.dirname(__file__), '.env')
    env_vars = load_env_file(env_file)
    
    api_key = env_vars.get('SORARE_API_KEY')
    
    if not api_key:
        print("ERROR: No API key in .env")
        return False
    
    try:
        success = asyncio.run(test_minimal_api(api_key))
        
        if success:
            print("\n" + "="*30)
            print("MINIMAL TEST: SUCCESS!")
            print("Basic API connectivity confirmed")
        else:
            print("\n" + "="*30)
            print("MINIMAL TEST: FAILED")
            print("Cannot establish basic connection")
            
        return success
        
    except Exception as e:
        print(f"Test failed: {str(e)}")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)