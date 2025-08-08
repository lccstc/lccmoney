"use client";

import { TerminalLayout } from "@/components/terminal/TerminalLayout";
import { MetricCard } from "@/components/terminal/MetricCard";
import { DataTable } from "@/components/terminal/DataTableNew";
import { KeyboardNavigationProvider } from "@/contexts/KeyboardNavigationContext";
import { ColumnDef } from "@tanstack/react-table";

interface SampleData {
  id: string;
  name: string;
  price: number;
  change: number;
  volume: number;
}

const sampleData: SampleData[] = [
  {
    id: "1",
    name: "Kylian Mbappé",
    price: 1250.45,
    change: 5.67,
    volume: 125000,
  },
  {
    id: "2", 
    name: "Lionel Messi",
    price: 2100.30,
    change: -2.34,
    volume: 89000,
  },
  {
    id: "3",
    name: "Cristiano Ronaldo", 
    price: 1980.75,
    change: 1.23,
    volume: 156000,
  },
];

const columns: ColumnDef<SampleData>[] = [
  {
    accessorKey: "name",
    header: "球员名称",
  },
  {
    accessorKey: "price",
    header: "价格 (€)",
    cell: ({ row }) => `€${row.getValue("price")}`,
  },
  {
    accessorKey: "change",
    header: "24小时涨跌",
    cell: ({ row }) => {
      const change = row.getValue("change") as number;
      return (
        <span className={change >= 0 ? "text-success" : "text-danger"}>
          {change >= 0 ? "+" : ""}{change}%
        </span>
      );
    },
  },
  {
    accessorKey: "volume",
    header: "成交量",
    cell: ({ row }) => (row.getValue("volume") as number).toLocaleString(),
  },
];

export default function HomePage() {
  return (
    <KeyboardNavigationProvider>
      <TerminalLayout
        leftPanel={
          <div>
            <h3 className="text-text-accent font-bold mb-4 uppercase">导航菜单</h3>
            <div className="space-y-2 text-sm">
              <div className="p-2 hover:bg-terminal-elevated cursor-pointer">
仪表板
              </div>
              <div className="p-2 hover:bg-terminal-elevated cursor-pointer">
投资组合
              </div>
              <div className="p-2 hover:bg-terminal-elevated cursor-pointer">
市场数据
              </div>
              <div className="p-2 hover:bg-terminal-elevated cursor-pointer">
数据分析
              </div>
            </div>
          </div>
        }
        rightPanel={
          <div>
            <h3 className="text-text-accent font-bold mb-4 uppercase">快速统计</h3>
            <div className="space-y-3">
              <MetricCard
                title="组合价值"
                value="€756,231"
                change={1.67}
                changeLabel="24h"
                status="positive"
                size="sm"
              />
              <MetricCard
                title="日盈亏"
                value="€12,431"
                change={3.45}
                status="positive"
                size="sm"
              />
              <MetricCard
                title="活跃仓位"
                value="47"
                status="neutral"
                size="sm"
              />
            </div>
          </div>
        }
      >
        <div className="space-y-6">
          <div>
            <h1 className="text-text-accent text-lg font-bold mb-4 uppercase">
足球卡牌专业终端
            </h1>
            <p className="text-text-muted text-sm mb-6">
              专业足球卡牌交易终端 - 实时数据分析与交易管理平台
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
            <MetricCard
              title="市值"
              value="€2.5M"
              change={2.34}
              status="positive"
            />
            <MetricCard
              title="24小时成交量"
              value="€456K"
              change={-1.23}
              status="negative"
            />
            <MetricCard
              title="活跃交易者"
              value="1,247"
              change={5.67}
              status="positive"
            />
          </div>

          <div>
            <h2 className="text-text-accent font-bold mb-4 uppercase">热门球员</h2>
            <DataTable
              data={sampleData}
              columns={columns}
              className="h-96"
            />
          </div>

          <div className="text-xs text-text-muted">
            <p>按 F1 或 ? 查看键盘快捷键</p>
          </div>
        </div>
      </TerminalLayout>
    </KeyboardNavigationProvider>
  );
}