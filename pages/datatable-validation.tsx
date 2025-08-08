/**
 * DataTable 切片验证页面
 * 用于测试专业数据表格的性能和功能
 */

import React, { useState, useMemo, useEffect } from 'react';
import DataTable, { DataTableColumn } from '@/components/terminal/DataTable';
import TerminalLayout from '@/components/terminal/TerminalLayout';

// 模拟球员数据类型
interface Player {
  id: string;
  name: string;
  age: number;
  position: string;
  club: string;
  league: string;
  currentPrice: number;
  dayChange: number;
  weekChange: number;
  monthChange: number;
  volume: number;
  marketCap: number;
  aiRating: number;
  recommendation: 'BUY' | 'SELL' | 'HOLD' | 'STRONG_BUY';
  lastUpdate: Date;
}

// 生成大量模拟数据
const generateMockData = (count: number): Player[] => {
  const names = [
    'HATO, Jorrel', 'HAALAND, Erling', 'MESSI, Lionel', 'NEYMAR, Jr.',
    'VAN_DIJK, Virgil', 'GOMES, Angel', 'BADIASHILE, Benoit', 'SIMONS, Xavi',
    'TIMBER, Quinten', 'KUDUS, Mohammed', 'MARTINEZ, Lautaro', 'ALVAREZ, Julian',
    'BELLINGHAM, Jude', 'PEDRI, González', 'VINICIUS, Jr.', 'MBAPPE, Kylian',
    'DE_BRUYNE, Kevin', 'SALAH, Mohamed', 'BENZEMA, Karim', 'MODRIC, Luka'
  ];
  
  const positions = ['GK', 'DEF', 'MID', 'FWD'];
  const clubs = ['Ajax', 'Barcelona', 'Real Madrid', 'PSG', 'Manchester City', 'Liverpool', 'Chelsea', 'Arsenal'];
  const leagues = ['EPL', 'LALIGA', 'BUNDESLIGA', 'SERIE_A', 'LIGUE_1', 'EREDIVISIE'];
  const recommendations: Player['recommendation'][] = ['BUY', 'SELL', 'HOLD', 'STRONG_BUY'];
  
  return Array.from({ length: count }, (_, i) => ({
    id: `player-${i}`,
    name: names[i % names.length] + (i >= names.length ? ` ${Math.floor(i / names.length) + 1}` : ''),
    age: Math.floor(Math.random() * 20) + 16,
    position: positions[Math.floor(Math.random() * positions.length)],
    club: clubs[Math.floor(Math.random() * clubs.length)],
    league: leagues[Math.floor(Math.random() * leagues.length)],
    currentPrice: Math.floor(Math.random() * 500000) + 5000,
    dayChange: (Math.random() - 0.5) * 20,
    weekChange: (Math.random() - 0.5) * 30,
    monthChange: (Math.random() - 0.5) * 50,
    volume: Math.floor(Math.random() * 10000000),
    marketCap: Math.floor(Math.random() * 1000000000),
    aiRating: Math.random() * 30 + 70,
    recommendation: recommendations[Math.floor(Math.random() * recommendations.length)],
    lastUpdate: new Date(Date.now() - Math.random() * 86400000)
  }));
};

const DataTableValidationPage: React.FC = () => {
  const [dataSize, setDataSize] = useState(1000);
  const [virtualized, setVirtualized] = useState(true);
  const [density, setDensity] = useState<'compact' | 'normal' | 'comfortable'>('normal');
  const [realTimeUpdates, setRealTimeUpdates] = useState(true);
  const [selectedPlayers, setSelectedPlayers] = useState<Player[]>([]);
  const [highlightedPlayer, setHighlightedPlayer] = useState<Player | undefined>();
  
  // 生成数据
  const mockData = useMemo(() => generateMockData(dataSize), [dataSize]);
  
  // 性能测量
  const [renderTime, setRenderTime] = useState<number>(0);
  
  useEffect(() => {
    const startTime = performance.now();
    // 模拟渲染完成
    const timeoutId = setTimeout(() => {
      const endTime = performance.now();
      setRenderTime(endTime - startTime);
    }, 100);
    
    return () => clearTimeout(timeoutId);
  }, [mockData, virtualized, density]);

  // 定义表格列
  const columns: DataTableColumn<Player>[] = [
    {
      key: 'name',
      header: 'PLAYER',
      accessor: 'name',
      width: 200,
      sortable: true,
      formatter: (value, item) => (
        <div className="flex flex-col">
          <span className="font-bold text-text-primary">{value}</span>
          <span className="text-[9px] text-text-muted">{item.club} • {item.position}</span>
        </div>
      )
    },
    {
      key: 'age',
      header: 'AGE',
      accessor: 'age',
      width: 60,
      align: 'center',
      sortable: true
    },
    {
      key: 'league',
      header: 'LEAGUE',
      accessor: 'league',
      width: 80,
      align: 'center',
      sortable: true,
      cellClassName: 'text-text-accent font-bold'
    },
    {
      key: 'currentPrice',
      header: 'CURRENT PRICE',
      accessor: 'currentPrice',
      width: 120,
      align: 'right',
      sortable: true
    },
    {
      key: 'dayChange',
      header: '24H CHANGE',
      accessor: 'dayChange',
      width: 100,
      align: 'right',
      sortable: true
    },
    {
      key: 'weekChange',
      header: '7D CHANGE',
      accessor: 'weekChange',
      width: 100,
      align: 'right',
      sortable: true
    },
    {
      key: 'volume',
      header: 'VOLUME',
      accessor: 'volume',
      width: 120,
      align: 'right',
      sortable: true,
      formatter: (value) => `$${(value / 1000000).toFixed(1)}M`
    },
    {
      key: 'aiRating',
      header: 'AI RATING',
      accessor: 'aiRating',
      width: 100,
      align: 'center',
      sortable: true,
      formatter: (value) => (
        <span className={
          value >= 90 ? 'text-success font-bold' :
          value >= 80 ? 'text-warning font-bold' :
          'text-text-muted'
        }>
          {value.toFixed(1)}
        </span>
      )
    },
    {
      key: 'recommendation',
      header: 'ACTION',
      accessor: 'recommendation',
      width: 100,
      align: 'center',
      formatter: (value) => (
        <span className={cn(
          'px-2 py-1 rounded text-[9px] font-bold',
          value === 'STRONG_BUY' && 'bg-success text-terminal-black',
          value === 'BUY' && 'bg-success/70 text-terminal-black',
          value === 'HOLD' && 'bg-border-primary text-text-primary',
          value === 'SELL' && 'bg-danger text-white'
        )}>
          {value.replace('_', ' ')}
        </span>
      )
    }
  ];

  const handleRowClick = (player: Player, index: number) => {
    console.log('Row clicked:', player.name, index);
    setHighlightedPlayer(player);
  };

  const handleSelectionChange = (selected: Player[]) => {
    setSelectedPlayers(selected);
  };

  // 控制面板
  const controlPanel = (
    <div className="p-4 space-y-4">
      <h3 className="text-text-accent text-sm font-bold mb-4">DATATABLE 验证控制</h3>
      
      <div className="space-y-3">
        <div>
          <label className="block text-text-secondary text-xs mb-2">数据量:</label>
          <div className="flex gap-2">
            {[100, 500, 1000, 5000, 10000].map((size) => (
              <button
                key={size}
                onClick={() => setDataSize(size)}
                className={cn(
                  'px-2 py-1 text-xs border rounded',
                  dataSize === size 
                    ? 'bg-text-accent text-terminal-black border-text-accent' 
                    : 'bg-transparent text-text-muted border-border-primary hover:border-text-accent'
                )}
              >
                {size >= 1000 ? `${size/1000}K` : size}
              </button>
            ))}
          </div>
        </div>
        
        <div>
          <label className="block text-text-secondary text-xs mb-2">信息密度:</label>
          <div className="flex gap-2">
            {(['compact', 'normal', 'comfortable'] as const).map((d) => (
              <button
                key={d}
                onClick={() => setDensity(d)}
                className={cn(
                  'px-2 py-1 text-xs border rounded',
                  density === d 
                    ? 'bg-text-accent text-terminal-black border-text-accent' 
                    : 'bg-transparent text-text-muted border-border-primary hover:border-text-accent'
                )}
              >
                {d.toUpperCase()}
              </button>
            ))}
          </div>
        </div>
        
        <div className="space-y-2">
          <label className="flex items-center gap-2 text-xs">
            <input
              type="checkbox"
              checked={virtualized}
              onChange={(e) => setVirtualized(e.target.checked)}
              className="w-3 h-3"
            />
            <span className="text-text-secondary">虚拟化滚动</span>
          </label>
          
          <label className="flex items-center gap-2 text-xs">
            <input
              type="checkbox"
              checked={realTimeUpdates}
              onChange={(e) => setRealTimeUpdates(e.target.checked)}
              className="w-3 h-3"
            />
            <span className="text-text-secondary">实时数据更新</span>
          </label>
        </div>
      </div>
      
      <div className="border-t border-border-secondary pt-3">
        <h4 className="text-text-accent text-xs font-bold mb-2">性能指标</h4>
        <div className="text-[10px] text-text-muted space-y-1">
          <div>渲染时间: <span className="text-text-primary">{renderTime.toFixed(2)}ms</span></div>
          <div>数据行数: <span className="text-text-primary">{mockData.length.toLocaleString()}</span></div>
          <div>选中行数: <span className="text-text-primary">{selectedPlayers.length}</span></div>
          <div>虚拟化: <span className={virtualized ? 'text-success' : 'text-danger'}>{virtualized ? '开启' : '关闭'}</span></div>
        </div>
      </div>
    </div>
  );

  // 右侧分析面板
  const analysisPanel = (
    <div className="p-4">
      <h3 className="text-text-accent text-sm font-bold mb-4">分析结果</h3>
      
      {highlightedPlayer && (
        <div className="bg-terminal-panel border border-border-primary p-3 mb-4">
          <h4 className="text-text-primary font-bold text-xs mb-2">选中球员详情</h4>
          <div className="text-[10px] text-text-muted space-y-1">
            <div><span className="text-text-secondary">姓名:</span> {highlightedPlayer.name}</div>
            <div><span className="text-text-secondary">年龄:</span> {highlightedPlayer.age}</div>
            <div><span className="text-text-secondary">俱乐部:</span> {highlightedPlayer.club}</div>
            <div><span className="text-text-secondary">当前价格:</span> ${highlightedPlayer.currentPrice.toLocaleString()}</div>
            <div><span className="text-text-secondary">AI评分:</span> {highlightedPlayer.aiRating.toFixed(1)}</div>
            <div><span className="text-text-secondary">建议:</span> 
              <span className={cn(
                'ml-1',
                highlightedPlayer.recommendation.includes('BUY') ? 'text-success' : 
                highlightedPlayer.recommendation === 'SELL' ? 'text-danger' : 'text-warning'
              )}>
                {highlightedPlayer.recommendation}
              </span>
            </div>
          </div>
        </div>
      )}
      
      <div className="space-y-3">
        <div className="bg-terminal-panel border border-border-primary p-3">
          <h4 className="text-text-accent text-xs font-bold mb-2">性能评估</h4>
          <div className="text-[10px] text-text-muted space-y-1">
            <div>渲染性能: 
              <span className={cn(
                'ml-1',
                renderTime < 100 ? 'text-success' : renderTime < 200 ? 'text-warning' : 'text-danger'
              )}>
                {renderTime < 100 ? '优秀' : renderTime < 200 ? '良好' : '需要优化'}
              </span>
            </div>
            <div>内存效率: 
              <span className={cn(
                'ml-1',
                virtualized ? 'text-success' : dataSize > 1000 ? 'text-danger' : 'text-warning'
              )}>
                {virtualized ? '高效' : dataSize > 1000 ? '可能过载' : '可接受'}
              </span>
            </div>
            <div>用户体验: 
              <span className={cn(
                'ml-1',
                density === 'normal' ? 'text-success' : density === 'comfortable' ? 'text-warning' : 'text-danger'
              )}>
                {density === 'normal' ? '最佳' : density === 'comfortable' ? '良好' : '过于密集'}
              </span>
            </div>
          </div>
        </div>
        
        <div className="text-[10px] text-text-muted">
          <h4 className="text-text-accent text-xs font-bold mb-2">验证建议</h4>
          <ul className="space-y-1 list-disc list-inside">
            <li>推荐使用虚拟化处理大数据集</li>
            <li>中等密度提供最佳可读性</li>
            <li>实时更新提升用户体验</li>
            <li>行选择功能便于批量操作</li>
          </ul>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-terminal-black">
      {/* 验证标题栏 */}
      <div className="bg-info/20 text-info p-3 border-b border-border-primary">
        <h1 className="text-sm font-bold">🎯 DATATABLE 切片验证 - 第2个任务</h1>
        <p className="text-xs opacity-80">
          测试专业数据表格的大数据渲染性能、虚拟化滚动和用户交互功能
        </p>
      </div>

      <TerminalLayout
        leftPanel={controlPanel}
        rightPanel={analysisPanel}
      >
        <div className="p-4">
          <div className="mb-4">
            <h2 className="text-text-accent text-lg font-bold mb-2">专业数据表格验证</h2>
            <p className="text-text-secondary text-xs mb-4">
              当前配置: {dataSize.toLocaleString()}行数据 | 
              {virtualized ? '虚拟化' : '完整渲染'} | 
              {density}密度 | 
              {realTimeUpdates ? '实时更新' : '静态数据'}
            </p>
          </div>
          
          <DataTable
            data={mockData}
            columns={columns}
            virtualized={virtualized}
            density={density}
            enableRealTimeUpdates={realTimeUpdates}
            selectable={true}
            selectedRows={selectedPlayers}
            highlightedRow={highlightedPlayer}
            onRowClick={handleRowClick}
            onSelectionChange={handleSelectionChange}
            maxHeight={600}
            showStripes={true}
            className="mb-4"
          />
        </div>
      </TerminalLayout>
    </div>
  );
};

// 工具函数导入
function cn(...inputs: (string | undefined | null | boolean)[]): string {
  return inputs.filter(Boolean).join(' ');
}

export default DataTableValidationPage;