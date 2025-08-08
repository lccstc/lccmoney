/**
 * 自适应组件系统演示页面
 * 展示响应式布局和组件自适应缩放功能
 */

import React from 'react';
import TerminalLayout from '@/components/terminal/TerminalLayout';
import ResponsiveTestOverlay from '@/components/terminal/ResponsiveTestOverlay';
import {
  AdaptiveContainer,
  AdaptiveText,
  AdaptiveGrid,
  AdaptiveButton,
  AdaptiveSpacing
} from '@/components/terminal/AdaptiveComponents';
import { useResponsiveLayout } from '@/hooks/useResponsiveLayout';
import '../styles/terminal.css';

const AdaptiveDemoPage: React.FC = () => {
  const { 
    currentMode, 
    densityMode, 
    getGridColumns, 
    getVisibility, 
    getAdaptiveFontSize,
    setDensityMode 
  } = useResponsiveLayout();

  // 模拟指标数据
  const metricsData = [
    { id: 1, label: '总投资组合价值', value: '$2,456,789', change: '+3.42%', priority: 'high' as const },
    { id: 2, label: '24小时收益', value: '+$45,231', change: '+1.88%', priority: 'high' as const },
    { id: 3, label: '活跃持仓', value: '127', change: '+12', priority: 'medium' as const },
    { id: 4, label: '待处理警报', value: '8', change: '+3', priority: 'medium' as const },
    { id: 5, label: '市场覆盖度', value: '94.2%', change: '+2.1%', priority: 'low' as const },
    { id: 6, label: '系统延迟', value: '12ms', change: '-2ms', priority: 'low' as const }
  ];

  // 左侧面板
  const leftPanel = (
    <div className="space-y-4">
      <AdaptiveContainer priority="high">
        <AdaptiveText variant="title">控制面板</AdaptiveText>
        <AdaptiveSpacing size="md" />
        
        <div className="space-y-2">
          <AdaptiveText variant="label">信息密度设置</AdaptiveText>
          <div className="space-y-2">
            {(['compact', 'normal', 'comfortable'] as const).map((mode) => (
              <AdaptiveButton
                key={mode}
                onClick={() => setDensityMode(mode)}
                variant={densityMode === mode ? 'primary' : 'ghost'}
                size="sm"
                className="w-full justify-start"
              >
                {mode === 'compact' ? '紧凑' : mode === 'normal' ? '普通' : '舒适'}
              </AdaptiveButton>
            ))}
          </div>
        </div>

        <AdaptiveSpacing size="lg" />
        
        <div className="space-y-2">
          <AdaptiveText variant="label">快速操作</AdaptiveText>
          <div className="space-y-1">
            {['刷新数据', '导出报告', '设置警报', '查看历史'].map((action, i) => (
              <AdaptiveButton
                key={i}
                variant="secondary"
                size="sm"
                className="w-full justify-start"
              >
                {action}
              </AdaptiveButton>
            ))}
          </div>
        </div>
      </AdaptiveContainer>

      <AdaptiveContainer priority="medium">
        <AdaptiveText variant="label">系统状态</AdaptiveText>
        <AdaptiveSpacing size="sm" />
        <div className="space-y-2">
          <div className="flex justify-between">
            <AdaptiveText variant="caption">CPU使用率</AdaptiveText>
            <AdaptiveText variant="caption" className="text-success">23%</AdaptiveText>
          </div>
          <div className="flex justify-between">
            <AdaptiveText variant="caption">内存使用</AdaptiveText>
            <AdaptiveText variant="caption" className="text-warning">67%</AdaptiveText>
          </div>
          <div className="flex justify-between">
            <AdaptiveText variant="caption">网络延迟</AdaptiveText>
            <AdaptiveText variant="caption" className="text-success">12ms</AdaptiveText>
          </div>
        </div>
      </AdaptiveContainer>
    </div>
  );

  // 右侧面板（仅在桌面和超宽屏显示）
  const rightPanel = (
    <div className="space-y-4">
      <AdaptiveContainer priority="low">
        <AdaptiveText variant="title">实时数据流</AdaptiveText>
        <AdaptiveSpacing size="md" />
        
        <div className="space-y-3">
          {Array.from({ length: 10 }, (_, i) => (
            <div key={i} className="bg-terminal-panel p-3 border border-border-secondary">
              <div className="flex justify-between items-center">
                <AdaptiveText variant="body" className="font-bold">
                  STOCK_{i + 1}
                </AdaptiveText>
                <AdaptiveText 
                  variant="caption" 
                  className={i % 2 === 0 ? 'text-success' : 'text-danger'}
                >
                  {i % 2 === 0 ? '+' : '-'}{(Math.random() * 5).toFixed(2)}%
                </AdaptiveText>
              </div>
              <AdaptiveText variant="caption" className="text-text-muted">
                ${(Math.random() * 1000 + 100).toFixed(2)}
              </AdaptiveText>
            </div>
          ))}
        </div>
      </AdaptiveContainer>
    </div>
  );

  // 主内容
  const mainContent = (
    <div className="space-y-6">
      <AdaptiveContainer priority="high">
        <AdaptiveText variant="title">自适应组件系统演示</AdaptiveText>
        <AdaptiveSpacing size="md" />
        <AdaptiveText variant="body" className="text-text-secondary">
          当前模式: {currentMode} | 信息密度: {densityMode} | 网格列数: {getGridColumns(200)}
        </AdaptiveText>
      </AdaptiveContainer>

      <AdaptiveSpacing size="lg" />

      {/* 自适应指标网格 */}
      <AdaptiveContainer priority="high">
        <AdaptiveText variant="label" className="mb-4 block">
          关键指标 (自适应网格布局)
        </AdaptiveText>
        
        <AdaptiveGrid minItemWidth={250}>
          {metricsData
            .filter(metric => getVisibility(metric.priority))
            .map(metric => (
            <div key={metric.id} className="bg-terminal-panel border border-border-primary p-4">
              <AdaptiveText variant="caption" className="text-text-secondary block mb-2">
                {metric.label}
              </AdaptiveText>
              <AdaptiveText variant="title" className="block mb-1">
                {metric.value}
              </AdaptiveText>
              <AdaptiveText 
                variant="caption" 
                className={metric.change.startsWith('+') ? 'text-success' : 'text-danger'}
              >
                {metric.change}
              </AdaptiveText>
            </div>
          ))}
        </AdaptiveGrid>
      </AdaptiveContainer>

      <AdaptiveSpacing size="xl" />

      {/* 响应式表格示例 */}
      <AdaptiveContainer priority="medium">
        <AdaptiveText variant="label" className="mb-4 block">
          数据表格 (响应式列显示)
        </AdaptiveText>
        
        <div className="bg-terminal-panel border border-border-primary overflow-hidden">
          <table className="w-full">
            <thead className="bg-terminal-elevated">
              <tr>
                <th className="px-4 py-3 text-left">
                  <AdaptiveText variant="caption" className="font-bold text-text-secondary">
                    资产名称
                  </AdaptiveText>
                </th>
                <th className="px-4 py-3 text-right">
                  <AdaptiveText variant="caption" className="font-bold text-text-secondary">
                    当前价格
                  </AdaptiveText>
                </th>
                {getVisibility('medium') && (
                  <th className="px-4 py-3 text-right">
                    <AdaptiveText variant="caption" className="font-bold text-text-secondary">
                      24H变化
                    </AdaptiveText>
                  </th>
                )}
                {getVisibility('low') && (
                  <th className="px-4 py-3 text-right">
                    <AdaptiveText variant="caption" className="font-bold text-text-secondary">
                      成交量
                    </AdaptiveText>
                  </th>
                )}
              </tr>
            </thead>
            <tbody>
              {Array.from({ length: 8 }, (_, i) => (
                <tr key={i} className="border-t border-border-secondary hover:bg-terminal-elevated">
                  <td className="px-4 py-3">
                    <AdaptiveText variant="body" className="font-bold">
                      ASSET_{i + 1}
                    </AdaptiveText>
                  </td>
                  <td className="px-4 py-3 text-right">
                    <AdaptiveText variant="body">
                      ${(Math.random() * 1000 + 100).toFixed(2)}
                    </AdaptiveText>
                  </td>
                  {getVisibility('medium') && (
                    <td className="px-4 py-3 text-right">
                      <AdaptiveText 
                        variant="body" 
                        className={i % 2 === 0 ? 'text-success' : 'text-danger'}
                      >
                        {i % 2 === 0 ? '+' : '-'}{(Math.random() * 10).toFixed(2)}%
                      </AdaptiveText>
                    </td>
                  )}
                  {getVisibility('low') && (
                    <td className="px-4 py-3 text-right">
                      <AdaptiveText variant="body" className="text-text-muted">
                        {(Math.random() * 1000000).toFixed(0)}
                      </AdaptiveText>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </AdaptiveContainer>

      <AdaptiveSpacing size="xl" />

      {/* 操作按钮区域 */}
      <AdaptiveContainer priority="medium">
        <AdaptiveText variant="label" className="mb-4 block">
          操作面板 (自适应按钮尺寸)
        </AdaptiveText>
        
        <div className="flex flex-wrap gap-3">
          <AdaptiveButton variant="primary" size="lg">
            主要操作
          </AdaptiveButton>
          <AdaptiveButton variant="secondary" size="md">
            次要操作
          </AdaptiveButton>
          <AdaptiveButton variant="ghost" size="sm">
            辅助操作
          </AdaptiveButton>
          {getVisibility('low') && (
            <AdaptiveButton variant="secondary" size="md">
              高级设置
            </AdaptiveButton>
          )}
        </div>
      </AdaptiveContainer>
    </div>
  );

  return (
    <div className="min-h-screen bg-terminal-black">
      <TerminalLayout 
        leftPanel={leftPanel} 
        rightPanel={rightPanel}
      >
        {mainContent}
      </TerminalLayout>
      
      {/* 响应式调试覆盖层 */}
      <ResponsiveTestOverlay enabled={true} />
    </div>
  );
};

export default AdaptiveDemoPage;