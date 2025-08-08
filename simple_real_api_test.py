# -*- coding: utf-8 -*-
"""
简化的真实API测试
"""

import asyncio
import os
import sys

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'packages', 'shared'))

try:
    from packages.shared.services.sorare_client import SorareClient, SorareClientConfig
except ImportError as e:
    print(f"导入错误: {e}")
    sys.exit(1)


async def test_api_with_key(api_key):
    """使用提供的API密钥测试"""
    print("测试Sorare API连接...")
    print(f"API密钥长度: {len(api_key)} 字符")
    
    config = SorareClientConfig(
        api_key=api_key,
        timeout=30,
        max_retries=2
    )
    
    client = SorareClient(config)
    
    # 测试简单查询
    query = """
    query TestConnection {
      currentUser {
        id
        nickname
      }
    }
    """
    
    try:
        response = await client.execute(query)
        
        if response.is_success:
            print("API连接成功!")
            
            if response.data and response.data.get('currentUser'):
                user = response.data['currentUser']
                print(f"用户: {user.get('nickname', 'N/A')}")
            else:
                print("连接成功，未认证用户")
                
            # 获取统计信息
            stats = client.get_stats()
            print(f"请求统计: {stats['total_requests']} 总计, {stats['successful_requests']} 成功")
            
            return True
        else:
            print(f"API错误: {response.errors}")
            return False
            
    except Exception as e:
        print(f"连接失败: {str(e)}")
        return False


def main():
    print("Sorare API真实连接测试")
    print("=" * 30)
    
    api_key = os.getenv('SORARE_API_KEY')
    
    if not api_key:
        print("环境变量SORARE_API_KEY未设置")
        print("请设置后重试:")
        print("set SORARE_API_KEY=your-api-key")
        return False
    
    try:
        return asyncio.run(test_api_with_key(api_key))
    except Exception as e:
        print(f"测试失败: {str(e)}")
        return False


if __name__ == "__main__":
    success = main()
    if success:
        print("测试成功!")
    else:
        print("测试失败!")
    sys.exit(0 if success else 1)