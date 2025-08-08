# Sorare Professional Terminal - 开发和测试工具

# 默认目标
.DEFAULT_GOAL := help

# 变量定义
PROJECT_NAME = sorare-professional-terminal
TEST_DB_NAME = sorare_test
DEV_DB_NAME = sorare_dev
DOCKER_COMPOSE_TEST = docker/docker-compose.test.yml

# 帮助信息
.PHONY: help
help: ## 显示帮助信息
	@echo "Sorare Professional Terminal - 开发工具"
	@echo "======================================="
	@echo ""
	@echo "可用命令："
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

# 环境设置
.PHONY: setup
setup: ## 设置完整开发环境
	@echo "🛠️  设置开发环境..."
	@bash scripts/setup-dev-environment.sh
	@echo "✅ 开发环境设置完成"

.PHONY: setup-test-db
setup-test-db: ## 配置测试数据库
	@echo "🗄️  配置测试数据库..."
	@python scripts/setup-test-database.py
	@echo "✅ 测试数据库配置完成"

.PHONY: reset-test-db
reset-test-db: ## 重置测试数据库
	@echo "🔄 重置测试数据库..."
	@bash scripts/reset-test-database.sh
	@echo "✅ 测试数据库重置完成"

# 验证和测试
.PHONY: verify
verify: ## 验证开发环境
	@echo "🔍 验证开发环境..."
	@python scripts/verify-environment.py

.PHONY: test
test: ## 运行所有测试
	@echo "🧪 运行测试套件..."
	@npm run test
	@python -m pytest tests/ -v

.PHONY: test-unit
test-unit: ## 运行单元测试
	@echo "🧪 运行单元测试..."
	@npm run test:unit

.PHONY: test-integration
test-integration: ## 运行集成测试
	@echo "🧪 运行集成测试..."
	@bash scripts/integration_test.sh

.PHONY: test-db
test-db: ## 运行数据库测试
	@echo "🧪 运行数据库测试..."
	@python -m pytest tests/database/ -v

.PHONY: test-coverage
test-coverage: ## 生成测试覆盖率报告
	@echo "📊 生成测试覆盖率报告..."
	@npm run test:coverage
	@python -m pytest tests/ --cov=packages/shared --cov-report=html

# 开发服务
.PHONY: dev
dev: ## 启动开发服务器
	@echo "🚀 启动开发服务器..."
	@npm run dev

.PHONY: build
build: ## 构建项目
	@echo "🔨 构建项目..."
	@npm run build

.PHONY: start
start: ## 启动生产服务器
	@echo "🚀 启动生产服务器..."
	@npm start

# 代码质量
.PHONY: lint
lint: ## 运行代码检查
	@echo "🔍 运行代码检查..."
	@npm run lint

.PHONY: lint-fix
lint-fix: ## 自动修复代码问题
	@echo "🔧 自动修复代码问题..."
	@npm run lint:fix

.PHONY: type-check
type-check: ## 运行TypeScript类型检查
	@echo "📝 运行TypeScript类型检查..."
	@npm run type-check

# Docker相关
.PHONY: docker-test-up
docker-test-up: ## 启动测试环境容器
	@echo "🐳 启动测试环境容器..."
	@docker-compose -f $(DOCKER_COMPOSE_TEST) up -d postgres-test redis-test
	@echo "等待服务启动..."
	@sleep 10

.PHONY: docker-test-down
docker-test-down: ## 停止测试环境容器
	@echo "🐳 停止测试环境容器..."
	@docker-compose -f $(DOCKER_COMPOSE_TEST) down

.PHONY: docker-test-logs
docker-test-logs: ## 查看测试容器日志
	@docker-compose -f $(DOCKER_COMPOSE_TEST) logs -f

.PHONY: docker-test-clean
docker-test-clean: ## 清理测试容器和数据
	@echo "🧹 清理测试环境..."
	@docker-compose -f $(DOCKER_COMPOSE_TEST) down -v
	@docker system prune -f

# 数据库操作
.PHONY: db-connect
db-connect: ## 连接到开发数据库
	@psql $(DEV_DB_NAME)

.PHONY: db-connect-test
db-connect-test: ## 连接到测试数据库
	@psql $(TEST_DB_NAME)

.PHONY: db-backup
db-backup: ## 备份开发数据库
	@echo "💾 备份数据库..."
	@pg_dump $(DEV_DB_NAME) > backup_$(shell date +%Y%m%d_%H%M%S).sql
	@echo "✅ 数据库备份完成"

.PHONY: db-restore
db-restore: ## 从备份恢复数据库 (需要指定 FILE=backup_file.sql)
	@if [ -z "$(FILE)" ]; then echo "❌ 请指定备份文件: make db-restore FILE=backup.sql"; exit 1; fi
	@echo "🔄 从备份恢复数据库..."
	@dropdb $(DEV_DB_NAME) --if-exists
	@createdb $(DEV_DB_NAME)
	@psql $(DEV_DB_NAME) < $(FILE)
	@echo "✅ 数据库恢复完成"

# 日志和监控
.PHONY: logs
logs: ## 查看应用日志
	@tail -f logs/*.log 2>/dev/null || echo "没有找到日志文件"

.PHONY: monitor
monitor: ## 启动系统监控
	@echo "📊 启动系统监控..."
	@echo "前端服务: http://localhost:3000"
	@echo "后端服务: http://localhost:8000"
	@echo "数据库连接测试..."
	@pg_isready && echo "✅ PostgreSQL 正常" || echo "❌ PostgreSQL 异常"
	@redis-cli ping && echo "✅ Redis 正常" || echo "❌ Redis 异常"

# 清理操作
.PHONY: clean
clean: ## 清理构建文件和缓存
	@echo "🧹 清理构建文件..."
	@rm -rf .next
	@rm -rf node_modules/.cache
	@rm -rf coverage
	@rm -rf test-results
	@rm -rf *.log
	@echo "✅ 清理完成"

.PHONY: clean-all
clean-all: clean ## 清理所有文件（包括依赖）
	@echo "🧹 清理所有文件..."
	@rm -rf node_modules
	@rm -rf venv
	@rm -rf __pycache__
	@echo "✅ 全面清理完成"

# CI/CD相关
.PHONY: ci-test
ci-test: docker-test-up ## 运行CI测试流程
	@echo "🤖 运行CI测试流程..."
	@sleep 5  # 等待服务启动
	@make test-integration
	@make docker-test-down

.PHONY: pre-commit
pre-commit: ## 提交前检查
	@echo "🔍 运行提交前检查..."
	@make lint
	@make type-check
	@make test-unit
	@echo "✅ 提交前检查通过"

.PHONY: deploy-check
deploy-check: ## 部署前检查
	@echo "🚀 运行部署前检查..."
	@make build
	@make test
	@echo "✅ 部署检查通过"

# 开发辅助
.PHONY: install
install: ## 安装所有依赖
	@echo "📦 安装依赖..."
	@npm install
	@pip install -r requirements.txt
	@echo "✅ 依赖安装完成"

.PHONY: update
update: ## 更新依赖
	@echo "📦 更新依赖..."
	@npm update
	@pip install -r requirements.txt --upgrade
	@echo "✅ 依赖更新完成"

.PHONY: security-check
security-check: ## 运行安全检查
	@echo "🔒 运行安全检查..."
	@npm audit
	@pip check
	@echo "✅ 安全检查完成"

# 文档生成
.PHONY: docs
docs: ## 生成文档
	@echo "📚 生成文档..."
	@echo "当前可用文档："
	@find docs -name "*.md" -type f | head -10
	@echo "✅ 文档列表生成完成"

# 状态检查
.PHONY: status
status: ## 显示项目状态
	@echo "📊 项目状态检查"
	@echo "=================="
	@echo "Node.js 版本: $(shell node --version 2>/dev/null || echo '未安装')"
	@echo "Python 版本: $(shell python3 --version 2>/dev/null || echo '未安装')"
	@echo "PostgreSQL: $(shell pg_isready 2>/dev/null && echo '运行中' || echo '未运行')"
	@echo "Redis: $(shell redis-cli ping 2>/dev/null || echo '未运行')"
	@echo "项目文件:"
	@echo "  - package.json: $(shell test -f package.json && echo '✅' || echo '❌')"
	@echo "  - requirements.txt: $(shell test -f requirements.txt && echo '✅' || echo '❌')"
	@echo "  - .env.local: $(shell test -f .env.local && echo '✅' || echo '❌')"
	@echo "=================="