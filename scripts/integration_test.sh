#!/bin/bash
# 系统集成测试运行脚本
# 在开发前必须通过所有集成测试

echo "🧪 开始系统集成测试..."
echo "================================"

# 设置测试环境变量
export TEST_MODE=true
export DATABASE_URL="postgresql://test_user:test_pass@localhost:5432/sorare_test_db"
export SORARE_API_KEY="${SORARE_API_KEY}"  # 使用环境变量中的API密钥

# 创建测试数据库（如果不存在）
echo "📊 准备测试数据库..."
psql $DATABASE_URL -c "SELECT 1" > /dev/null 2>&1
if [ $? -ne 0 ]; then
    echo "❌ 测试数据库连接失败，请确保PostgreSQL正在运行并且测试数据库已创建"
    echo "创建测试数据库命令："
    echo "  createdb sorare_test_db"
    echo "  psql sorare_test_db -c 'CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\";'"
    exit 1
fi

# 运行数据库迁移（测试环境）
echo "🔄 运行测试数据库迁移..."
python -m alembic -c alembic_test.ini upgrade head

# 1. 检查Story 2.1数据收集功能
echo "🔍 Step 1: 验证现有Story 2.1数据收集功能..."
python -m pytest tests/services/test_sorare_client.py -v

if [ $? -ne 0 ]; then
    echo "❌ 现有Sorare客户端测试失败，必须先修复"
    exit 1
fi

echo "✅ Story 2.1数据收集功能正常"

# 2. 检查API连接和权限
echo "🔍 Step 2: 验证Sorare API连接和权限..."
python -c "
import asyncio
from packages.shared.services.sorare_client import get_sorare_client

async def test_api_connection():
    client = get_sorare_client()
    try:
        response = await client.query('''
            query TestConnection {
                viewer {
                    id
                    nickname
                }
            }
        ''')
        
        if response.is_success:
            print('✅ Sorare API连接成功')
            print(f'用户: {response.data.get(\"viewer\", {}).get(\"nickname\", \"匿名\")}')
            return True
        else:
            print('❌ Sorare API查询失败:')
            for error in response.error_messages:
                print(f'  - {error}')
            return False
    except Exception as e:
        print(f'❌ Sorare API连接错误: {e}')
        return False
    finally:
        await client.close()

success = asyncio.run(test_api_connection())
exit(0 if success else 1)
"

if [ $? -ne 0 ]; then
    echo "❌ Sorare API连接失败，请检查:"
    echo "  1. SORARE_API_KEY环境变量是否设置正确"
    echo "  2. API密钥是否有效"
    echo "  3. 网络连接是否正常"
    exit 1
fi

# 3. 运行完整的数据流集成测试
echo "🔍 Step 3: 运行数据流集成测试..."
python -m pytest tests/integration/test_data_flow_integration.py -v -s

if [ $? -ne 0 ]; then
    echo "❌ 数据流集成测试失败"
    exit 1
fi

echo "✅ 数据流集成测试通过"

# 4. 性能基准测试
echo "🔍 Step 4: 运行性能基准测试..."
python -c "
import asyncio
import time
from packages.shared.services.sorare_client import get_sorare_client

async def performance_test():
    client = get_sorare_client()
    
    print('测试API响应时间...')
    start_time = time.time()
    
    response = await client.get_player_complete('lionel-messi')
    
    end_time = time.time()
    response_time = end_time - start_time
    
    print(f'API响应时间: {response_time:.2f}秒')
    
    if response_time > 5.0:
        print('❌ API响应时间过长')
        return False
    
    print('✅ API性能测试通过')
    return True

success = asyncio.run(performance_test())
exit(0 if success else 1)
"

if [ $? -ne 0 ]; then
    echo "❌ 性能基准测试失败"
    exit 1
fi

# 5. 清理测试数据
echo "🧹 清理测试数据..."
python -c "
# 清理测试过程中创建的数据
print('清理测试数据...')
"

echo "================================"
echo "🎉 所有系统集成测试通过！"
echo "✅ Story 2.1数据收集功能正常"
echo "✅ Sorare API连接和权限验证通过" 
echo "✅ 数据流通道测试通过"
echo "✅ 性能基准满足要求"
echo ""
echo "系统已准备好进行新功能开发 🚀"