/**
 * 平板端演示页面
 * 展示平板横屏模式下的双栏布局和触摸优化
 */

import React from 'react';
import TerminalLayout from '@/components/terminal/TerminalLayout';
import TabletOptimizedTable from '@/components/terminal/TabletOptimizedTable';
import ResponsiveTestOverlay from '@/components/terminal/ResponsiveTestOverlay';
import '../styles/terminal.css';

// 模拟数据类型
interface PlayerData {
  name: string;
  age: number;
  price: number;
  change: number;
  position: string;
  rating: number;
}

const TabletDemoPage: React.FC = () => {
  // 模拟球员数据
  const playerData: PlayerData[] = Array.from({ length: 20 }, (_, i) => ({
    name: `PLAYER_${i + 1}`,
    age: 18 + Math.floor(Math.random() * 15),
    price: Math.floor(Math.random() * 100000 + 10000),
    change: (Math.random() - 0.5) * 20,
    position: ['FWD', 'MID', 'DEF', 'GK'][Math.floor(Math.random() * 4)],
    rating: Math.floor(Math.random() * 30 + 70)
  }));

  const columns = [
    {
      key: 'name' as keyof PlayerData,
      header: '球员',
      width: '25%',
    },
    {
      key: 'price' as keyof PlayerData,
      header: '价格',
      width: '25%',
      align: 'right' as const,
      format: (value: number) => `$${value.toLocaleString()}`
    },
    {
      key: 'change' as keyof PlayerData,
      header: '24H变化',
      width: '25%',
      align: 'right' as const,
      format: (value: number) => `${value >= 0 ? '+' : ''}${value.toFixed(1)}%`
    },
    {
      key: 'rating' as keyof PlayerData,
      header: '评分',
      width: '25%',
      align: 'center' as const,
      format: (value: number) => value.toString()
    }
  ];

  // 左侧面板内容
  const leftPanel = (
    <div className="space-y-4">
      <div>
        <h3 className="text-text-accent font-bold mb-3 tablet-optimized">导航菜单</h3>
        <div className="space-y-1">
          {['仪表板', '球探', '投资组合', '市场数据', '警报'].map((item, i) => (
            <button
              key={i}
              className="w-full text-left p-3 text-text-primary hover:bg-terminal-elevated transition-colors touch-button tablet-optimized rounded border border-transparent hover:border-border-primary"
            >
              {item}
            </button>
          ))}
        </div>
      </div>

      <div>
        <h3 className="text-text-accent font-bold mb-3 tablet-optimized">筛选器</h3>
        <div className="space-y-2">
          {['英超', '西甲', '德甲', '法甲'].map((league, i) => (
            <label key={i} className="flex items-center space-x-2 touch-friendly cursor-pointer">
              <input
                type="checkbox"
                className="w-4 h-4 text-text-accent bg-terminal-panel border-border-primary"
              />
              <span className="text-text-primary tablet-optimized">{league}</span>
            </label>
          ))}
        </div>
      </div>
    </div>
  );

  // 主内容区
  const mainContent = (
    <div className="space-y-6">
      <div>
        <h1 className="text-text-accent text-xl font-bold mb-2">平板端演示</h1>
        <p className="text-text-secondary text-sm mb-6">
          此演示展示768px-1024px平板横屏模式下的双栏布局和触摸优化功能
        </p>
      </div>

      {/* 关键指标卡片 */}
      <div className="grid grid-cols-2 gap-4 mb-6">
        {[
          { label: '总价值', value: '$756K', change: '+1.67%', positive: true },
          { label: '日盈亏', value: '+$12K', change: '+1.8%', positive: true },
          { label: '持仓数', value: '23', change: '+2', positive: true },
          { label: '警报', value: '5', change: '+3', positive: false }
        ].map((metric, i) => (
          <div key={i} className="bg-terminal-panel border border-border-primary p-4 touch-friendly">
            <div className="text-text-secondary text-xs font-bold uppercase mb-2 tablet-optimized">
              {metric.label}
            </div>
            <div className="text-text-primary text-lg font-bold mb-1 tablet-optimized">
              {metric.value}
            </div>
            <div className={`text-xs tablet-optimized ${metric.positive ? 'text-success' : 'text-danger'}`}>
              {metric.change}
            </div>
          </div>
        ))}
      </div>

      {/* 平板优化表格 */}
      <div>
        <h2 className="text-text-accent font-bold mb-4 tablet-optimized">市场数据 - 实时</h2>
        <TabletOptimizedTable
          data={playerData}
          columns={columns}
          onRowClick={(player) => console.log('Selected player:', player)}
        />
      </div>

      {/* 触摸友好操作按钮 */}
      <div className="flex flex-wrap gap-3 mt-6">
        {['刷新数据', '导出', '设置', '帮助'].map((action, i) => (
          <button
            key={i}
            className="touch-button bg-terminal-panel border border-border-primary text-text-primary hover:bg-terminal-elevated transition-colors tablet-optimized"
          >
            {action}
          </button>
        ))}
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-terminal-black">
      <TerminalLayout leftPanel={leftPanel}>
        {mainContent}
      </TerminalLayout>
      
      {/* 显示响应式调试信息 */}
      <ResponsiveTestOverlay enabled={true} />
    </div>
  );
};

export default TabletDemoPage;