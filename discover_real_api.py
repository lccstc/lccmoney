# -*- coding: utf-8 -*-
"""
发现真实API可用字段和查询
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


async def discover_api_capabilities(api_key):
    """发现API的实际能力"""
    print("DISCOVERING REAL SORARE API CAPABILITIES")
    print("=" * 45)
    
    config = SorareClientConfig(
        api_key=api_key,
        timeout=20,
        max_retries=1
    )
    
    client = SorareClient(config)
    
    # Test various query patterns to find what works
    test_queries = [
        # Test 1: Basic working query
        {
            "name": "currentUser (known working)",
            "query": """
            query Test1 {
              currentUser {
                id
                nickname
              }
            }
            """
        },
        
        # Test 2: Try football specific queries
        {
            "name": "football root",  
            "query": """
            query Test2 {
              football {
                players(first: 1) {
                  nodes {
                    displayName
                  }
                }
              }
            }
            """
        },
        
        # Test 3: Try searchPlayers (might be the correct way)
        {
            "name": "searchPlayers",
            "query": """
            query Test3 {
              searchPlayers(first: 1) {
                nodes {
                  player {
                    displayName
                  }
                }
              }
            }
            """
        },
        
        # Test 4: Try nodes query with player IDs
        {
            "name": "nodes query",
            "query": """
            query Test4 {
              nodes(ids: ["player_slug_test"]) {
                ... on Player {
                  displayName
                }
              }
            }
            """
        },
        
        # Test 5: Try allCards approach
        {
            "name": "allCards with players", 
            "query": """
            query Test5 {
              allCards(first: 1) {
                nodes {
                  player {
                    displayName
                  }
                }
              }
            }
            """
        },
        
        # Test 6: Try market approach
        {
            "name": "market players",
            "query": """
            query Test6 {
              market {
                players(first: 1) {
                  nodes {
                    displayName
                  }
                }
              }
            }
            """
        },
        
        # Test 7: Try so5 approach
        {
            "name": "so5 players",
            "query": """
            query Test7 {
              so5 {
                players(first: 1) {
                  nodes {
                    displayName
                  }
                }
              }
            }
            """
        }
    ]
    
    working_queries = []
    
    for i, test in enumerate(test_queries, 1):
        print(f"\n{i}. TESTING: {test['name']}")
        
        try:
            response = await client.query(test['query'])
            
            if response.is_success:
                print(f"   SUCCESS: {test['name']} works!")
                working_queries.append(test['name'])
                
                # Try to extract useful info from response
                if response.data:
                    data_keys = list(response.data.keys())
                    print(f"   Available fields: {data_keys}")
                    
                    # If we found players, show some details
                    for key, value in response.data.items():
                        if isinstance(value, dict) and 'nodes' in value:
                            nodes = value.get('nodes', [])
                            print(f"   Found {len(nodes)} items in {key}")
                            if nodes and isinstance(nodes[0], dict):
                                first_item_keys = list(nodes[0].keys())
                                print(f"   Item fields: {first_item_keys[:5]}")
                        elif isinstance(value, list):
                            print(f"   {key}: list with {len(value)} items")
                        elif value:
                            print(f"   {key}: {type(value).__name__}")
                            
            else:
                print(f"   FAILED: {response.errors}")
                
        except Exception as e:
            print(f"   ERROR: {str(e)}")
    
    print(f"\n" + "="*45)
    print(f"WORKING QUERIES: {len(working_queries)}")
    for query in working_queries:
        print(f"  - {query}")
    
    if len(working_queries) > 1:
        print(f"\nRECOMMENDATION: Use these working queries to access player data")
        print(f"The 'player(slug)' query in the schema may be deprecated or restricted")
    
    # Final stats
    stats = client.get_stats()
    success_rate = (stats['successful_requests'] / max(stats['total_requests'], 1)) * 100
    print(f"\nAPI STATS:")
    print(f"Success rate: {success_rate:.1f}% ({stats['successful_requests']}/{stats['total_requests']})")
    
    return len(working_queries) > 0


def main():
    print("SORARE API CAPABILITY DISCOVERY")
    
    env_file = os.path.join(os.path.dirname(__file__), '.env')
    env_vars = load_env_file(env_file)
    
    api_key = env_vars.get('SORARE_API_KEY')
    
    if not api_key:
        print("ERROR: No API key found")
        return False
    
    try:
        success = asyncio.run(discover_api_capabilities(api_key))
        
        if success:
            print("\nDISCOVERY COMPLETE!")
            print("Found working API patterns for player data access")
        else:
            print("\nDISCOVERY FAILED")
            print("Could not find working player data queries")
            
        return success
        
    except Exception as e:
        print(f"Discovery failed: {str(e)}")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)