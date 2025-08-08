/**
 * 设计切片验证页面
 * 用于测试TerminalLayout组件的响应式行为和信息密度
 */

import React, { useState } from 'react';
import TerminalLayout from '@/components/terminal/TerminalLayout';
import ResponsiveTestOverlay from '@/components/terminal/ResponsiveTestOverlay';
import '../styles/terminal.css';

type TestMode = 'desktop' | 'tablet' | 'mobile';
type DensityMode = 'high' | 'medium' | 'low';

const DesignValidationPage: React.FC = () => {
  const [testMode, setTestMode] = useState<TestMode>('desktop');
  const [densityMode, setDensityMode] = useState<DensityMode>('medium');
  const [showWarnings, setShowWarnings] = useState(true);

  // 模拟侧边栏内容
  const leftPanel = (
    <div className="p-4">
      <h3 className="text-text-accent text-xs font-bold mb-4">NAVIGATION</h3>
      <div className="space-y-2">
        {['DASHBOARD', 'SCOUTING', 'PORTFOLIO', 'MARKET_DATA', 'ALERTS'].map((item) => (
          <div key={item} className={`p-2 text-xs border-l-2 border-transparent hover:border-text-accent cursor-pointer density-test-${densityMode}`}>
            {item}
          </div>
        ))}
      </div>
      
      <h3 className="text-text-accent text-xs font-bold mb-4 mt-6">FILTERS</h3>
      <div className="space-y-1">
        {['EPL', 'LALIGA', 'BUNDESLIGA', 'EREDIVISIE'].map((league) => (
          <div key={league} className={`p-1 text-xs text-text-muted density-test-${densityMode}`}>
            {league}
          </div>
        ))}
      </div>
    </div>
  );

  // 模拟右侧面板内容
  const rightPanel = (
    <div className="p-4">
      <h3 className="text-text-accent text-xs font-bold mb-4">LIVE DATA</h3>
      <div className="space-y-3">
        {Array.from({length: 8}).map((_, i) => (
          <div key={i} className={`bg-terminal-panel p-3 border border-border-secondary density-test-${densityMode}`}>
            <div className="flex justify-between items-center mb-2">
              <span className="text-text-primary text-xs font-bold">PLAYER_{i + 1}</span>
              <span className={`text-xs ${i % 2 === 0 ? 'text-success' : 'text-danger'}`}>
                {i % 2 === 0 ? '+' : '-'}{(Math.random() * 10).toFixed(1)}%
              </span>
            </div>
            <div className="text-[10px] text-text-muted">
              Price: ${(Math.random() * 50000 + 10000).toLocaleString()}
            </div>
          </div>
        ))}
      </div>
    </div>
  );

  // 模拟主内容区
  const mainContent = (
    <div className="p-4">
      <div className="perf-test-marker">PERF_TEST</div>
      
      <h2 className="text-text-accent text-lg font-bold mb-6">DESIGN VALIDATION DASHBOARD</h2>
      
      {/* 模拟数据表格 */}
      <div className="bg-terminal-panel border border-border-primary mb-6">
        <div className="bg-terminal-elevated border-b border-border-secondary p-3">
          <h3 className="text-text-accent text-sm font-bold">MARKET DATA - REAL TIME</h3>
        </div>
        
        <div className="overflow-auto">
          <table className="w-full">
            <thead className="bg-terminal-elevated sticky top-0">
              <tr>
                {['PLAYER', 'AGE', 'PRICE', '24H_CHG', 'VOLUME', 'RATING'].map((header) => (
                  <th key={header} className={`px-3 py-2 text-left text-xs font-bold text-text-secondary uppercase tracking-wide border-r border-border-secondary density-test-${densityMode}`}>
                    {header}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {Array.from({length: 15}).map((_, i) => (
                <tr key={i} className="border-b border-border-secondary hover:bg-terminal-elevated transition-colors">
                  <td className={`px-3 py-2 text-text-primary font-bold density-test-${densityMode}`}>PLAYER_{i + 1}</td>
                  <td className={`px-3 py-2 text-text-muted density-test-${densityMode}`}>{18 + i}</td>
                  <td className={`px-3 py-2 text-text-primary density-test-${densityMode}`}>
                    ${(Math.random() * 100000 + 10000).toFixed(0)}
                  </td>
                  <td className={`px-3 py-2 ${i % 3 === 0 ? 'text-success' : i % 3 === 1 ? 'text-danger' : 'text-text-muted'} density-test-${densityMode}`}>
                    {i % 3 === 0 ? '+' : i % 3 === 1 ? '-' : ''}{(Math.random() * 15).toFixed(1)}%
                  </td>
                  <td className={`px-3 py-2 text-text-muted density-test-${densityMode}`}>
                    ${(Math.random() * 5000000).toFixed(0)}
                  </td>
                  <td className={`px-3 py-2 text-success density-test-${densityMode}`}>
                    {(Math.random() * 30 + 70).toFixed(1)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      
      {/* 指标卡片网格 */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { label: 'TOTAL_VALUE', value: '$756,231.45', change: '+1.67%', positive: true },
          { label: 'DAY_PNL', value: '+$12,431.67', change: '+1.8%', positive: true },
          { label: 'POSITIONS', value: '23', change: '+2', positive: true },
          { label: 'ALERTS', value: '5', change: '+3', positive: false }
        ].map((metric, i) => (
          <div key={i} className="bg-terminal-panel border border-border-primary p-4">
            <div className={`text-text-secondary text-xs font-bold uppercase mb-2 density-test-${densityMode}`}>
              {metric.label}
            </div>
            <div className={`text-text-primary text-lg font-bold mb-1 density-test-${densityMode}`}>
              {metric.value}
            </div>
            <div className={`text-xs ${metric.positive ? 'text-success' : 'text-danger'} density-test-${densityMode}`}>
              {metric.change}
            </div>
          </div>
        ))}
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-terminal-black">
      {/* 设计验证控制面板 */}
      <div className="bg-warning text-terminal-black p-3 sticky top-0 z-50">
        <div className="flex flex-wrap items-center gap-4 text-xs font-bold">
          <span>设计切片验证控制台:</span>
          
          <div className="flex gap-2">
            <span>屏幕尺寸:</span>
            {(['desktop', 'tablet', 'mobile'] as TestMode[]).map((mode) => (
              <button
                key={mode}
                onClick={() => setTestMode(mode)}
                className={`px-2 py-1 border ${testMode === mode ? 'bg-terminal-black text-warning' : 'bg-transparent'}`}
              >
                {mode.toUpperCase()}
              </button>
            ))}
          </div>
          
          <div className="flex gap-2">
            <span>信息密度:</span>
            {(['high', 'medium', 'low'] as DensityMode[]).map((mode) => (
              <button
                key={mode}
                onClick={() => setDensityMode(mode)}
                className={`px-2 py-1 border ${densityMode === mode ? 'bg-terminal-black text-warning' : 'bg-transparent'}`}
              >
                {mode.toUpperCase()}
              </button>
            ))}
          </div>
          
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={showWarnings}
              onChange={(e) => setShowWarnings(e.target.checked)}
            />
            显示密度警告
          </label>
        </div>
      </div>

      {/* 主终端布局 */}
      <div className={`responsive-test-${testMode}`}>
        <TerminalLayout
          leftPanel={leftPanel}
          rightPanel={rightPanel}
        >
          {mainContent}
        </TerminalLayout>
        
        {/* 响应式测试覆盖层 */}
        <ResponsiveTestOverlay enabled={showWarnings} />
      </div>
    </div>
  );
};

export default DesignValidationPage;