/** @type {import('next').NextConfig} */

// 生产环境安全头配置
const securityHeaders = [
  {
    key: 'Strict-Transport-Security',
    value: 'max-age=31536000; includeSubDomains; preload'
  },
  {
    key: 'X-Content-Type-Options',
    value: 'nosniff'
  },
  {
    key: 'X-Frame-Options',
    value: 'DENY'
  },
  {
    key: 'X-XSS-Protection',
    value: '1; mode=block'
  },
  {
    key: 'Referrer-Policy',
    value: 'strict-origin-when-cross-origin'
  },
  {
    key: 'Permissions-Policy',
    value: 'camera=(), microphone=(), geolocation=()'
  }
];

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
  
  // 域名配置
  env: {
    CUSTOM_DOMAIN: process.env.NODE_ENV === 'production' ? 'sorare.hyt66.com' : 'localhost:3000',
    API_DOMAIN: process.env.NODE_ENV === 'production' ? 'api.hyt66.com' : 'localhost:8000'
  },
  
  // 生产环境安全头
  async headers() {
    if (process.env.NODE_ENV === 'production') {
      return [
        {
          source: '/(.*)',
          headers: securityHeaders,
        },
      ]
    }
    return []
  },
  
  // 重定向配置
  async redirects() {
    return [
      // 如果访问根域名，重定向到sorare子域名
      {
        source: '/:path*',
        has: [
          {
            type: 'host',
            value: 'hyt66.com',
          },
        ],
        destination: 'https://sorare.hyt66.com/:path*',
        permanent: true,
      },
    ]
  },
  
  // 图片优化配置
  images: {
    domains: [
      'api.hyt66.com',
      'sorare.hyt66.com', 
      'assets.sorare.com',
      'img.sorare.com'
    ],
    formats: ['image/webp', 'image/avif'],
  },
  
  // 压缩配置
  compress: true,
};

module.exports = nextConfig;

// Injected content via Sentry wizard below

const { withSentryConfig } = require("@sentry/nextjs");

module.exports = withSentryConfig(
  module.exports,
  {
    // For all available options, see:
    // https://www.npmjs.com/package/@sentry/webpack-plugin#options

    org: "hyt66",
    project: "sorare-professional-terminal",

    // Only print logs for uploading source maps in CI
    silent: !process.env.CI,

    // For all available options, see:
    // https://docs.sentry.io/platforms/javascript/guides/nextjs/manual-setup/

    // Upload a larger set of source maps for prettier stack traces (increases build time)
    widenClientFileUpload: true,

    // Route browser requests to Sentry through a Next.js rewrite to circumvent ad-blockers.
    // This can increase your server load as well as your hosting bill.
    // Note: Check that the configured route will not match with your Next.js middleware, otherwise reporting of client-
    // side errors will fail.
    tunnelRoute: "/monitoring",

    // Automatically tree-shake Sentry logger statements to reduce bundle size
    disableLogger: true,

    // Enables automatic instrumentation of Vercel Cron Monitors. (Does not yet work with App Router route handlers.)
    // See the following for more information:
    // https://docs.sentry.io/product/crons/
    // https://vercel.com/docs/cron-jobs
    automaticVercelMonitors: true,
  }
);
