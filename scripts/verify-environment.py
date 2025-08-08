#!/usr/bin/env python3
"""
开发环境验证脚本
检查所有必需的服务和配置是否正确
"""

import asyncio
import os
import sys
import subprocess
import socket
import json
from pathlib import Path
from datetime import datetime

# 添加项目路径到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


class EnvironmentValidator:
    """环境验证器"""
    
    def __init__(self):
        self.results = {
            "passed": [],
            "failed": [],
            "warnings": []
        }
    
    def log_result(self, test_name: str, passed: bool, message: str = "", warning: bool = False):
        """记录测试结果"""
        result = {
            "test": test_name,
            "message": message,
            "timestamp": datetime.now().isoformat()
        }
        
        if warning:
            self.results["warnings"].append(result)
            print(f"⚠️  {test_name}: {message}")
        elif passed:
            self.results["passed"].append(result)
            print(f"✅ {test_name}")
        else:
            self.results["failed"].append(result)
            print(f"❌ {test_name}: {message}")
    
    def check_python_environment(self):
        """检查Python环境"""
        print("\n🐍 检查Python环境...")
        
        # Python版本
        version = sys.version_info
        if version.major >= 3 and version.minor >= 8:
            self.log_result("Python版本", True, f"Python {version.major}.{version.minor}")
        else:
            self.log_result("Python版本", False, f"需要Python 3.8+，当前: {version.major}.{version.minor}")
        
        # 虚拟环境
        if hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
            self.log_result("虚拟环境", True, "已激活虚拟环境")
        else:
            self.log_result("虚拟环境", False, "未激活虚拟环境", warning=True)
        
        # 必需的Python包
        required_packages = [
            'fastapi',
            'asyncpg',
            'httpx',
            'pydantic'
        ]
        
        for package in required_packages:
            try:
                __import__(package)
                self.log_result(f"Python包: {package}", True)
            except ImportError:
                self.log_result(f"Python包: {package}", False, "未安装")
    
    def check_node_environment(self):
        """检查Node.js环境"""
        print("\n📦 检查Node.js环境...")
        
        try:
            # Node.js版本
            result = subprocess.run(['node', '--version'], capture_output=True, text=True)
            if result.returncode == 0:
                version = result.stdout.strip()
                self.log_result("Node.js版本", True, version)
            else:
                self.log_result("Node.js版本", False, "Node.js未安装")
                return
            
            # npm包检查
            if Path('node_modules').exists():
                self.log_result("npm依赖", True, "node_modules存在")
            else:
                self.log_result("npm依赖", False, "请运行 npm install")
            
            # TypeScript检查
            result = subprocess.run(['npx', 'tsc', '--version'], capture_output=True, text=True)
            if result.returncode == 0:
                version = result.stdout.strip()
                self.log_result("TypeScript", True, version)
            else:
                self.log_result("TypeScript", False, "TypeScript未安装")
                
        except FileNotFoundError:
            self.log_result("Node.js", False, "Node.js未安装")
    
    def check_database_connection(self):
        """检查数据库连接"""
        print("\n🗄️  检查数据库连接...")
        
        try:
            import asyncpg
            
            # 从环境变量获取数据库URL
            db_url = os.getenv('DATABASE_URL', 'postgresql://postgres@localhost:5432/sorare_dev')
            
            async def test_db_connection():
                try:
                    conn = await asyncpg.connect(db_url)
                    await conn.execute('SELECT 1')
                    await conn.close()
                    return True
                except Exception as e:
                    return False, str(e)
            
            # 运行异步测试
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            result = loop.run_until_complete(test_db_connection())
            
            if isinstance(result, tuple):
                self.log_result("数据库连接", False, result[1])
            else:
                self.log_result("数据库连接", True)
            
            loop.close()
            
        except ImportError:
            self.log_result("数据库驱动", False, "asyncpg包未安装")
        except Exception as e:
            self.log_result("数据库连接", False, str(e))
    
    def check_redis_connection(self):
        """检查Redis连接"""
        print("\n🔴 检查Redis连接...")
        
        redis_host = os.getenv('REDIS_HOST', 'localhost')
        redis_port = int(os.getenv('REDIS_PORT', '6379'))
        
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(3)
            result = sock.connect_ex((redis_host, redis_port))
            sock.close()
            
            if result == 0:
                self.log_result("Redis连接", True)
            else:
                self.log_result("Redis连接", False, "连接失败", warning=True)
                
        except Exception as e:
            self.log_result("Redis连接", False, str(e), warning=True)
    
    def check_environment_variables(self):
        """检查环境变量"""
        print("\n🔧 检查环境变量...")
        
        required_vars = [
            'DATABASE_URL',
            'TEST_DATABASE_URL',
        ]
        
        optional_vars = [
            'SORARE_API_KEY',
            'REDIS_URL',
            'NEXT_PUBLIC_SENTRY_DSN',
            'SENTRY_DSN'
        ]
        
        # 检查必需变量
        for var in required_vars:
            value = os.getenv(var)
            if value:
                self.log_result(f"环境变量: {var}", True)
            else:
                self.log_result(f"环境变量: {var}", False, "未设置")
        
        # 检查可选变量
        for var in optional_vars:
            value = os.getenv(var)
            if value:
                self.log_result(f"环境变量: {var}", True)
            else:
                self.log_result(f"环境变量: {var}", False, "未设置", warning=True)
    
    def check_file_permissions(self):
        """检查文件权限"""
        print("\n📁 检查文件权限...")
        
        important_files = [
            'package.json',
            'requirements.txt',
            '.env.local',
            'scripts/setup-dev-environment.sh',
            'scripts/integration_test.sh'
        ]
        
        for file_path in important_files:
            path = Path(file_path)
            if path.exists():
                if os.access(path, os.R_OK):
                    self.log_result(f"文件权限: {file_path}", True)
                else:
                    self.log_result(f"文件权限: {file_path}", False, "无读取权限")
            else:
                if file_path == '.env.local':
                    self.log_result(f"配置文件: {file_path}", False, "不存在", warning=True)
                else:
                    self.log_result(f"项目文件: {file_path}", False, "不存在")
    
    async def check_api_connectivity(self):
        """检查API连接"""
        print("\n🌐 检查API连接...")
        
        try:
            # 检查Sorare API
            from packages.shared.services.sorare_client import get_sorare_client
            
            client = get_sorare_client()
            
            # 简单的连通性测试
            response = await client.query("""
                query TestConnection {
                    viewer {
                        id
                    }
                }
            """)
            
            if response.is_success:
                self.log_result("Sorare API连接", True)
            else:
                self.log_result("Sorare API连接", False, "API查询失败", warning=True)
                
            await client.close()
            
        except ImportError:
            self.log_result("Sorare客户端", False, "客户端模块未找到")
        except Exception as e:
            self.log_result("Sorare API连接", False, str(e), warning=True)
    
    def check_port_availability(self):
        """检查端口可用性"""
        print("\n🔌 检查端口可用性...")
        
        ports_to_check = [
            (3000, "Next.js开发服务器"),
            (8000, "FastAPI后端服务"),
            (5432, "PostgreSQL"),
            (6379, "Redis")
        ]
        
        for port, service in ports_to_check:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1)
            
            # 检查端口是否被占用
            result = sock.connect_ex(('localhost', port))
            sock.close()
            
            if result == 0:
                # 端口被占用，这对于数据库服务是好的，对于应用服务可能需要注意
                if port in [5432, 6379]:
                    self.log_result(f"{service}端口({port})", True, "服务运行中")
                else:
                    self.log_result(f"{service}端口({port})", False, "端口被占用", warning=True)
            else:
                # 端口未被占用
                if port in [3000, 8000]:
                    self.log_result(f"{service}端口({port})", True, "端口可用")
                else:
                    self.log_result(f"{service}端口({port})", False, "服务未运行", warning=True)
    
    def generate_report(self):
        """生成验证报告"""
        print("\n" + "="*50)
        print("🎯 环境验证报告")
        print("="*50)
        
        total_tests = len(self.results["passed"]) + len(self.results["failed"]) + len(self.results["warnings"])
        passed_tests = len(self.results["passed"])
        failed_tests = len(self.results["failed"])
        warning_tests = len(self.results["warnings"])
        
        print(f"总测试数: {total_tests}")
        print(f"✅ 通过: {passed_tests}")
        print(f"❌ 失败: {failed_tests}")
        print(f"⚠️  警告: {warning_tests}")
        
        success_rate = (passed_tests / total_tests * 100) if total_tests > 0 else 0
        print(f"成功率: {success_rate:.1f}%")
        
        if failed_tests > 0:
            print("\n❌ 失败的测试:")
            for result in self.results["failed"]:
                print(f"  - {result['test']}: {result['message']}")
        
        if warning_tests > 0:
            print("\n⚠️  警告项目:")
            for result in self.results["warnings"]:
                print(f"  - {result['test']}: {result['message']}")
        
        print("\n" + "="*50)
        
        if failed_tests == 0:
            print("🎉 环境验证通过！可以开始开发了。")
            return True
        else:
            print("❌ 环境验证失败，请修复上述问题后重新运行。")
            return False
    
    async def run_all_checks(self):
        """运行所有验证检查"""
        print("🔍 开始环境验证...")
        
        # 同步检查
        self.check_python_environment()
        self.check_node_environment()
        self.check_database_connection()
        self.check_redis_connection()
        self.check_environment_variables()
        self.check_file_permissions()
        self.check_port_availability()
        
        # 异步检查
        await self.check_api_connectivity()
        
        # 生成报告
        return self.generate_report()


async def main():
    """主函数"""
    validator = EnvironmentValidator()
    success = await validator.run_all_checks()
    
    # 保存详细报告
    report_file = Path("environment_validation_report.json")
    with open(report_file, 'w') as f:
        json.dump(validator.results, f, indent=2, ensure_ascii=False)
    
    print(f"\n📄 详细报告已保存到: {report_file}")
    
    return 0 if success else 1


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n⚠️  验证被用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 验证过程中发生错误: {e}")
        sys.exit(1)