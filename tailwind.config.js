/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './pages/**/*.{js,ts,jsx,tsx,mdx}',
    './components/**/*.{js,ts,jsx,tsx,mdx}',
    './app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      // 终端专用色彩系统
      colors: {
        // 背景色系
        'terminal-black': 'var(--terminal-black)',
        'terminal-dark': 'var(--terminal-dark)', 
        'terminal-panel': 'var(--terminal-panel)',
        'terminal-elevated': 'var(--terminal-elevated)',
        
        // 边框色系
        'border-primary': 'var(--border-primary)',
        'border-secondary': 'var(--border-secondary)',
        'border-accent': 'var(--border-accent)',
        
        // 文字色系
        'text-primary': 'var(--text-primary)',
        'text-secondary': 'var(--text-secondary)',
        'text-muted': 'var(--text-muted)',
        'text-accent': 'var(--text-accent)',
        
        // 状态色系
        'success': 'var(--success)',
        'danger': 'var(--danger)',
        'warning': 'var(--warning)',
        'info': 'var(--info)',
        
        // 价格色系
        'price-positive': 'var(--price-positive)',
        'price-negative': 'var(--price-negative)',
        'price-neutral': 'var(--price-neutral)',
      },
      
      // 终端专用字体
      fontFamily: {
        'mono': ['Consolas', 'Monaco', 'Courier New', 'monospace'],
        'terminal': ['Consolas', 'Monaco', 'Courier New', 'monospace'],
      },
      
      // 响应式断点 - 针对终端应用优化
      screens: {
        'terminal-sm': '768px',   // 平板最小宽度
        'terminal-md': '1024px',  // 桌面最小宽度  
        'terminal-lg': '1366px',  // 标准笔记本
        'terminal-xl': '1920px',  // 大屏显示器
        'terminal-2xl': '2560px', // 超宽显示器
        'terminal-3xl': '3440px', // 21:9 超宽显示器
      },
      
      // 专业间距系统 (基于8px网格)
      spacing: {
        '18': '4.5rem',   // 72px
        '88': '22rem',    // 352px  
        '128': '32rem',   // 512px
      },
      
      // 字体大小 - 终端优化
      fontSize: {
        'terminal-xs': ['9px', '12px'],   // 辅助信息
        'terminal-sm': ['10px', '14px'],  // 表格数据
        'terminal-base': ['11px', '16px'], // 基础文字
        'terminal-md': ['12px', '18px'],  // 标题文字
        'terminal-lg': ['14px', '20px'],  // 重要标题
        'terminal-xl': ['16px', '24px'],  // 主标题
      },
      
      // 动画 - 最小化分心
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'fade-in': 'fadeIn 0.2s ease-in-out',
        'slide-in': 'slideIn 0.3s ease-out',
      },
      
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideIn: {
          '0%': { transform: 'translateX(-10px)', opacity: '0' },
          '100%': { transform: 'translateX(0)', opacity: '1' },
        },
      },
    },
  },
  plugins: [
    // 自定义插件：终端专用工具类
    function({ addUtilities }) {
      const newUtilities = {
        '.terminal-base': {
          fontFamily: 'Consolas, Monaco, "Courier New", monospace',
          backgroundColor: 'var(--terminal-black)',
          color: 'var(--text-primary)',
          fontFeatureSettings: '"tnum" 1', // 等宽数字
        },
        '.terminal-glow': {
          textShadow: '0 0 10px currentColor',
        },
        '.terminal-border': {
          border: '1px solid var(--border-primary)',
        },
        '.terminal-hover': {
          '&:hover': {
            backgroundColor: 'var(--terminal-elevated)',
            transition: 'background-color 0.1s ease',
          },
        },
        // 信息密度工具类
        '.density-compact': {
          lineHeight: '1.2',
          fontSize: '10px',
        },
        '.density-normal': {
          lineHeight: '1.4', 
          fontSize: '11px',
        },
        '.density-comfortable': {
          lineHeight: '1.6',
          fontSize: '12px',
        },
        // 平板端触摸友好工具类
        '.touch-friendly': {
          minHeight: '48px',
          padding: '12px 16px',
          touchAction: 'manipulation',
        },
        '.touch-button': {
          minHeight: '44px',
          minWidth: '44px', 
          padding: '8px 16px',
          touchAction: 'manipulation',
          userSelect: 'none',
        },
        '.tablet-optimized': {
          '@media (min-width: 768px) and (max-width: 1024px)': {
            fontSize: '14px',
            lineHeight: '1.5',
            letterSpacing: '0.025em',
          },
        },
      }
      addUtilities(newUtilities)
    },
  ],
}