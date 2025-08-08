#!/usr/bin/env python3
"""
数据库测试环境配置脚本
创建和配置测试数据库，确保集成测试可以正常运行
"""

import asyncio
import os
import sys
import json
import subprocess
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


class DatabaseTestSetup:
    """数据库测试环境配置器"""
    
    def __init__(self):
        self.results = {
            "setup_steps": [],
            "errors": [],
            "warnings": []
        }
        
        # 数据库配置
        self.dev_db_name = "sorare_dev"
        self.test_db_name = "sorare_test"
        self.test_user = "test_user"
        self.test_password = "test_pass_123"
        
    def log_step(self, step: str, success: bool, message: str = "", warning: bool = False):
        """记录配置步骤"""
        result = {
            "step": step,
            "success": success,
            "message": message,
            "timestamp": datetime.now().isoformat()
        }
        
        if warning:
            self.results["warnings"].append(result)
            print(f"⚠️  {step}: {message}")
        elif success:
            self.results["setup_steps"].append(result)
            print(f"✅ {step}")
        else:
            self.results["errors"].append(result)
            print(f"❌ {step}: {message}")
    
    def check_postgresql_service(self) -> bool:
        """检查PostgreSQL服务状态"""
        try:
            result = subprocess.run(['pg_isready'], 
                                  capture_output=True, text=True)
            if result.returncode == 0:
                self.log_step("PostgreSQL服务检查", True, "服务正常运行")
                return True
            else:
                self.log_step("PostgreSQL服务检查", False, "服务未运行或无法连接")
                return False
        except FileNotFoundError:
            self.log_step("PostgreSQL服务检查", False, "PostgreSQL未安装或不在PATH中")
            return False
    
    def create_test_user(self):
        """创建测试用户"""
        try:
            # 检查用户是否已存在
            check_cmd = f"psql -t -c \"SELECT 1 FROM pg_roles WHERE rolname='{self.test_user}'\""
            result = subprocess.run(check_cmd, shell=True, capture_output=True, text=True)
            
            if result.returncode == 0 and result.stdout.strip():
                self.log_step("测试用户检查", True, f"用户 {self.test_user} 已存在")
            else:
                # 创建新用户
                create_cmd = f"""psql -c "CREATE USER {self.test_user} WITH PASSWORD '{self.test_password}' CREATEDB;\""""
                result = subprocess.run(create_cmd, shell=True, capture_output=True, text=True)
                
                if result.returncode == 0:
                    self.log_step("创建测试用户", True, f"用户 {self.test_user} 创建成功")
                else:
                    self.log_step("创建测试用户", False, result.stderr)
                    
        except Exception as e:
            self.log_step("创建测试用户", False, str(e))
    
    def create_test_databases(self):
        """创建测试数据库"""
        databases = [
            (self.dev_db_name, "开发数据库"),
            (self.test_db_name, "测试数据库")
        ]
        
        for db_name, db_desc in databases:
            try:
                # 检查数据库是否已存在
                check_cmd = f"psql -lqt | cut -d | -f 1 | grep -w {db_name}"
                result = subprocess.run(check_cmd, shell=True, capture_output=True, text=True)
                
                if result.returncode == 0 and result.stdout.strip():
                    self.log_step(f"{db_desc}检查", True, f"数据库 {db_name} 已存在")
                else:
                    # 创建数据库
                    create_cmd = f"createdb {db_name} --owner={self.test_user}"
                    result = subprocess.run(create_cmd, shell=True, capture_output=True, text=True)
                    
                    if result.returncode == 0:
                        self.log_step(f"创建{db_desc}", True, f"数据库 {db_name} 创建成功")
                    else:
                        self.log_step(f"创建{db_desc}", False, result.stderr)
                        continue
                
                # 安装必需的扩展
                self.setup_database_extensions(db_name)
                
            except Exception as e:
                self.log_step(f"创建{db_desc}", False, str(e))
    
    def setup_database_extensions(self, db_name: str):
        """配置数据库扩展"""
        extensions = [
            'uuid-ossp',
            'pg_trgm',
            'btree_gin'
        ]
        
        for ext in extensions:
            try:
                cmd = f'psql {db_name} -c "CREATE EXTENSION IF NOT EXISTS \\"{ext}\\";"'
                result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
                
                if result.returncode == 0:
                    self.log_step(f"安装扩展 {ext}", True, f"在 {db_name} 中安装成功")
                else:
                    self.log_step(f"安装扩展 {ext}", False, 
                                f"在 {db_name} 中安装失败: {result.stderr}", warning=True)
                    
            except Exception as e:
                self.log_step(f"安装扩展 {ext}", False, str(e), warning=True)
    
    def create_database_schema(self):
        """创建数据库架构"""
        schema_sql = """
        -- 球员信息表
        CREATE TABLE IF NOT EXISTS players (
            id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
            sorare_id VARCHAR(255) UNIQUE NOT NULL,
            name VARCHAR(255) NOT NULL,
            position VARCHAR(50),
            team VARCHAR(255),
            league VARCHAR(255),
            nationality VARCHAR(100),
            age INTEGER,
            current_price DECIMAL(15,2),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        -- 价格历史表
        CREATE TABLE IF NOT EXISTS price_history (
            id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
            player_id UUID REFERENCES players(id),
            price DECIMAL(15,2) NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            source VARCHAR(100) DEFAULT 'sorare_api'
        );
        
        -- 消息表
        CREATE TABLE IF NOT EXISTS messages (
            id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
            player_id UUID REFERENCES players(id),
            message_type VARCHAR(100) NOT NULL,
            title VARCHAR(500) NOT NULL,
            content TEXT,
            priority VARCHAR(20) DEFAULT 'normal',
            is_read BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            metadata JSONB DEFAULT '{}'::jsonb
        );
        
        -- AI分析结果表  
        CREATE TABLE IF NOT EXISTS ai_analysis (
            id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
            player_id UUID REFERENCES players(id),
            analysis_type VARCHAR(100) NOT NULL,
            score DECIMAL(5,2),
            confidence DECIMAL(5,2),
            factors JSONB,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        -- 创建索引
        CREATE INDEX IF NOT EXISTS idx_players_sorare_id ON players(sorare_id);
        CREATE INDEX IF NOT EXISTS idx_price_history_player_timestamp ON price_history(player_id, timestamp);
        CREATE INDEX IF NOT EXISTS idx_messages_player_created ON messages(player_id, created_at);
        CREATE INDEX IF NOT EXISTS idx_messages_unread ON messages(is_read, created_at) WHERE is_read = FALSE;
        CREATE INDEX IF NOT EXISTS idx_ai_analysis_player_type ON ai_analysis(player_id, analysis_type);
        """
        
        databases = [self.dev_db_name, self.test_db_name]
        
        for db_name in databases:
            try:
                # 将SQL写入临时文件
                schema_file = Path(f"/tmp/schema_{db_name}.sql")
                schema_file.write_text(schema_sql)
                
                # 执行SQL
                cmd = f"psql {db_name} -f {schema_file}"
                result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
                
                if result.returncode == 0:
                    self.log_step(f"创建数据库架构", True, f"在 {db_name} 中创建成功")
                else:
                    self.log_step(f"创建数据库架构", False, 
                                f"在 {db_name} 中失败: {result.stderr}")
                
                # 清理临时文件
                schema_file.unlink(missing_ok=True)
                
            except Exception as e:
                self.log_step(f"创建数据库架构", False, f"在 {db_name} 中失败: {str(e)}")
    
    def insert_test_data(self):
        """插入测试数据"""
        test_data_sql = """
        -- 插入测试球员数据
        INSERT INTO players (sorare_id, name, position, team, league, nationality, age, current_price) 
        VALUES 
            ('test-player-1', 'Kylian Mbappé', 'Forward', 'PSG', 'Ligue 1', 'France', 25, 45000.00),
            ('test-player-2', 'Erling Haaland', 'Forward', 'Manchester City', 'Premier League', 'Norway', 24, 52000.00),
            ('test-player-3', 'Pedri', 'Midfielder', 'FC Barcelona', 'La Liga', 'Spain', 21, 32000.00),
            ('test-player-4', 'Jude Bellingham', 'Midfielder', 'Real Madrid', 'La Liga', 'England', 21, 48000.00),
            ('test-player-5', 'Virgil van Dijk', 'Defender', 'Liverpool', 'Premier League', 'Netherlands', 32, 28000.00)
        ON CONFLICT (sorare_id) DO UPDATE SET
            name = EXCLUDED.name,
            current_price = EXCLUDED.current_price,
            updated_at = CURRENT_TIMESTAMP;
        
        -- 插入价格历史数据
        INSERT INTO price_history (player_id, price, timestamp)
        SELECT 
            p.id,
            p.current_price * (0.8 + random() * 0.4), -- 随机价格变化
            CURRENT_TIMESTAMP - INTERVAL '1 day' * generate_series(1, 30)
        FROM players p
        WHERE p.sorare_id LIKE 'test-player-%';
        
        -- 插入测试消息
        INSERT INTO messages (player_id, message_type, title, content, priority)
        SELECT 
            p.id,
            'price_alert',
            'Price Change Alert: ' || p.name,
            'Player price changed significantly. Current price: €' || p.current_price,
            CASE WHEN random() > 0.7 THEN 'high' ELSE 'normal' END
        FROM players p 
        WHERE p.sorare_id LIKE 'test-player-%'
        LIMIT 3;
        
        -- 插入AI分析数据
        INSERT INTO ai_analysis (player_id, analysis_type, score, confidence, factors)
        SELECT 
            p.id,
            'potential_score',
            60 + random() * 40, -- 60-100分
            0.7 + random() * 0.3, -- 70%-100%置信度
            jsonb_build_object(
                'form', random(),
                'consistency', random(),
                'market_trend', random()
            )
        FROM players p
        WHERE p.sorare_id LIKE 'test-player-%';
        """
        
        # 只在测试数据库中插入测试数据
        try:
            # 将SQL写入临时文件
            data_file = Path(f"/tmp/test_data.sql")
            data_file.write_text(test_data_sql)
            
            # 执行SQL
            cmd = f"psql {self.test_db_name} -f {data_file}"
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            
            if result.returncode == 0:
                self.log_step("插入测试数据", True, "测试数据插入成功")
            else:
                self.log_step("插入测试数据", False, result.stderr)
            
            # 清理临时文件
            data_file.unlink(missing_ok=True)
            
        except Exception as e:
            self.log_step("插入测试数据", False, str(e))
    
    def create_env_files(self):
        """创建环境变量配置文件"""
        env_configs = {
            ".env.test": {
                "DATABASE_URL": f"postgresql://{self.test_user}:{self.test_password}@localhost:5432/{self.dev_db_name}",
                "TEST_DATABASE_URL": f"postgresql://{self.test_user}:{self.test_password}@localhost:5432/{self.test_db_name}",
                "REDIS_URL": "redis://localhost:6379",
                "NODE_ENV": "test",
                "ENVIRONMENT": "test"
            },
            ".env.local": {
                "DATABASE_URL": f"postgresql://{self.test_user}:{self.test_password}@localhost:5432/{self.dev_db_name}",
                "TEST_DATABASE_URL": f"postgresql://{self.test_user}:{self.test_password}@localhost:5432/{self.test_db_name}",
                "REDIS_URL": "redis://localhost:6379",
                "SORARE_API_KEY": "your_api_key_here",
                "NEXT_PUBLIC_SENTRY_DSN": "your_sentry_dsn_here",
                "SENTRY_DSN": "your_sentry_dsn_here",
                "NODE_ENV": "development",
                "ENVIRONMENT": "development"
            }
        }
        
        for filename, config in env_configs.items():
            try:
                env_file = project_root / filename
                
                # 如果文件已存在，备份原文件
                if env_file.exists():
                    backup_file = env_file.with_suffix(f".backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}")
                    env_file.rename(backup_file)
                    self.log_step(f"备份环境文件", True, f"{filename} -> {backup_file.name}")
                
                # 创建新的环境文件
                env_content = "\n".join([f"{key}={value}" for key, value in config.items()])
                env_file.write_text(env_content + "\n")
                
                self.log_step(f"创建环境文件", True, f"{filename} 创建成功")
                
            except Exception as e:
                self.log_step(f"创建环境文件", False, f"{filename}: {str(e)}")
    
    async def test_database_connectivity(self):
        """测试数据库连接"""
        try:
            import asyncpg
            
            # 测试连接字符串
            test_connections = [
                (f"postgresql://{self.test_user}:{self.test_password}@localhost:5432/{self.dev_db_name}", "开发数据库"),
                (f"postgresql://{self.test_user}:{self.test_password}@localhost:5432/{self.test_db_name}", "测试数据库")
            ]
            
            for conn_str, db_desc in test_connections:
                try:
                    conn = await asyncpg.connect(conn_str)
                    
                    # 测试基本查询
                    result = await conn.fetchval("SELECT COUNT(*) FROM players")
                    await conn.close()
                    
                    self.log_step(f"{db_desc}连接测试", True, f"连接成功，球员数量: {result}")
                    
                except Exception as e:
                    self.log_step(f"{db_desc}连接测试", False, str(e))
                    
        except ImportError:
            self.log_step("数据库连接测试", False, "asyncpg包未安装", warning=True)
    
    def generate_setup_report(self):
        """生成配置报告"""
        print("\n" + "="*60)
        print("📊 数据库测试环境配置报告")
        print("="*60)
        
        total_steps = len(self.results["setup_steps"]) + len(self.results["errors"]) + len(self.results["warnings"])
        successful_steps = len(self.results["setup_steps"])
        failed_steps = len(self.results["errors"])
        warning_steps = len(self.results["warnings"])
        
        print(f"总配置步骤: {total_steps}")
        print(f"✅ 成功: {successful_steps}")
        print(f"❌ 失败: {failed_steps}")
        print(f"⚠️  警告: {warning_steps}")
        
        success_rate = (successful_steps / total_steps * 100) if total_steps > 0 else 0
        print(f"成功率: {success_rate:.1f}%")
        
        if failed_steps > 0:
            print("\n❌ 失败的配置步骤:")
            for error in self.results["errors"]:
                print(f"  - {error['step']}: {error['message']}")
        
        if warning_steps > 0:
            print("\n⚠️  警告项目:")
            for warning in self.results["warnings"]:
                print(f"  - {warning['step']}: {warning['message']}")
        
        print("\n📋 配置完成的服务:")
        print(f"  • 数据库用户: {self.test_user}")
        print(f"  • 开发数据库: {self.dev_db_name}")
        print(f"  • 测试数据库: {self.test_db_name}")
        print(f"  • 数据表: players, price_history, messages, ai_analysis")
        print(f"  • 环境文件: .env.test, .env.local")
        
        print("\n🚀 下一步操作:")
        print("  1. 运行 'python scripts/verify-environment.py' 验证完整环境")
        print("  2. 运行 'bash scripts/integration_test.sh' 执行集成测试")
        print("  3. 运行 'npm run test' 执行前端测试")
        print("  4. 如有API密钥，请更新 .env.local 文件")
        
        print("="*60)
        
        return failed_steps == 0
    
    async def run_full_setup(self):
        """运行完整配置流程"""
        print("🔧 开始数据库测试环境配置...")
        
        # 1. 检查PostgreSQL服务
        if not self.check_postgresql_service():
            print("\n❌ PostgreSQL服务未运行，无法继续配置")
            return False
        
        # 2. 创建测试用户
        self.create_test_user()
        
        # 3. 创建数据库
        self.create_test_databases()
        
        # 4. 创建数据库架构
        self.create_database_schema()
        
        # 5. 插入测试数据
        self.insert_test_data()
        
        # 6. 创建环境文件
        self.create_env_files()
        
        # 7. 测试连接
        await self.test_database_connectivity()
        
        # 8. 生成报告
        return self.generate_setup_report()


async def main():
    """主函数"""
    setup = DatabaseTestSetup()
    success = await setup.run_full_setup()
    
    # 保存详细配置报告
    report_file = Path("database_setup_report.json")
    with open(report_file, 'w') as f:
        json.dump(setup.results, f, indent=2, ensure_ascii=False)
    
    print(f"\n📄 详细配置报告已保存到: {report_file}")
    
    return 0 if success else 1


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n⚠️  配置被用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 配置过程中发生错误: {e}")
        sys.exit(1)