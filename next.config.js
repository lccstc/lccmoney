/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  swcMinify: true,
  experimental: {
    appDir: true,
  },
  typescript: {
    // 忽略类型检查错误，因为我们有单独的typecheck命令
    ignoreBuildErrors: true,
  },
  eslint: {
    // ESLint配置已启用
    ignoreDuringBuilds: false,
  },
};

module.exports = nextConfig;