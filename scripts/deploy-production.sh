#!/bin/bash
# 生产环境部署脚本 - hyt66.com

echo "🚀 开始部署到 hyt66.com..."
echo "=================================="

# 检查必需的环境变量
if [ -z "$VERCEL_TOKEN" ]; then
    echo "❌ 请设置 VERCEL_TOKEN 环境变量"
    exit 1
fi

# 1. 构建检查
echo "🔨 Step 1: 构建检查..."
NODE_ENV=production npm run build

if [ $? -ne 0 ]; then
    echo "❌ 构建失败"
    exit 1
fi

echo "✅ 构建成功"

# 2. 运行测试
echo "🧪 Step 2: 运行测试..."
npm run test

if [ $? -ne 0 ]; then
    echo "⚠️ 测试失败，但继续部署"
fi

# 3. 类型检查
echo "📝 Step 3: TypeScript检查..."
npm run type-check

if [ $? -ne 0 ]; then
    echo "❌ TypeScript类型检查失败"
    exit 1
fi

echo "✅ TypeScript检查通过"

# 4. 安全检查
echo "🔒 Step 4: 安全检查..."
npm audit --audit-level high

if [ $? -ne 0 ]; then
    echo "⚠️ 发现安全漏洞，建议修复"
fi

# 5. 部署到 Vercel
echo "🌐 Step 5: 部署到 Vercel..."

# 安装 Vercel CLI (如果未安装)
if ! command -v vercel &> /dev/null; then
    echo "📦 安装 Vercel CLI..."
    npm install -g vercel
fi

# 部署
vercel --prod --token $VERCEL_TOKEN

if [ $? -eq 0 ]; then
    echo "✅ 前端部署成功"
    echo "🌐 主应用: https://sorare.hyt66.com"
else
    echo "❌ Vercel 部署失败"
    exit 1
fi

# 6. 配置自定义域名
echo "🔧 Step 6: 配置域名..."
vercel domains add sorare.hyt66.com --token $VERCEL_TOKEN 2>/dev/null || true

# 7. 验证部署
echo "🔍 Step 7: 验证部署..."

# 检查主站
echo "检查主站可用性..."
if curl -f -s https://sorare.hyt66.com > /dev/null; then
    echo "✅ 主站正常访问"
else
    echo "⚠️ 主站可能需要等待DNS传播"
fi

# 检查SSL证书
echo "检查SSL证书..."
if curl -I -s https://sorare.hyt66.com | grep -q "200 OK"; then
    echo "✅ SSL证书正常"
else
    echo "⚠️ SSL证书可能正在配置中"
fi

# 8. 性能检查
echo "⚡ Step 8: 性能检查..."
echo "请手动检查以下指标："
echo "- Google PageSpeed Insights: https://pagespeed.web.dev/"
echo "- 输入URL: https://sorare.hyt66.com"

# 9. Sentry发布标记
echo "📊 Step 9: 创建Sentry发布..."
if command -v sentry-cli &> /dev/null; then
    sentry-cli releases new "$(git rev-parse --short HEAD)"
    sentry-cli releases set-commits "$(git rev-parse --short HEAD)" --auto
    sentry-cli releases finalize "$(git rev-parse --short HEAD)"
    echo "✅ Sentry发布已标记"
else
    echo "⚠️ Sentry CLI未安装，跳过发布标记"
fi

echo ""
echo "=================================="
echo "🎉 部署完成！"
echo ""
echo "📋 部署信息:"
echo "  主应用: https://sorare.hyt66.com"
echo "  API地址: https://api.hyt66.com (需要单独部署)"
echo "  监控: https://sentry.io"
echo ""
echo "🔍 后续检查:"
echo "  1. 访问 https://sorare.hyt66.com 验证功能"
echo "  2. 检查 Sentry 监控数据"
echo "  3. 配置域名DNS记录(如果首次部署)"
echo ""
echo "📝 DNS配置说明:"
echo "  sorare.hyt66.com  CNAME  cname.vercel-dns.com"
echo "  api.hyt66.com     A      您的服务器IP"
echo "=================================="