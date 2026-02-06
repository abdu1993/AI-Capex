'use client';

import React from 'react';
import EChart from '../charts/EChart';
import type { EChartsOption } from 'echarts';

interface QuarterlyEntry {
  quarter: string;
  ai_capex_bn: number;
  ai_revenue_bn: number;
  conversion_velocity: number;
}

interface ProviderFinancials {
  provider: string;
  quarterly: QuarterlyEntry[];
}

interface Props {
  financialsData: ProviderFinancials[];
}

const PROVIDER_COLORS: Record<string, string> = {
  'Amazon/AWS': '#eab308',
  'Google/Alphabet': '#3b82f6',
  'Microsoft': '#22c55e',
  'Meta': '#6366f1',
};

export default function QuarterlyPanel({ financialsData }: Props) {
  const quarters = financialsData[0]?.quarterly.map(q => q.quarter) || [];

  // Capex comparison
  const capexOption: EChartsOption = {
    backgroundColor: 'transparent',
    grid: { top: 40, right: 20, bottom: 30, left: 50 },
    legend: {
      data: financialsData.map(d => d.provider),
      textStyle: { color: '#94a3b8', fontSize: 10 },
      top: 0,
    },
    xAxis: {
      type: 'category',
      data: quarters,
      axisLabel: { color: '#94a3b8', fontSize: 10 },
      axisLine: { lineStyle: { color: '#2a2d3a' } },
    },
    yAxis: {
      type: 'value',
      name: '$B',
      nameTextStyle: { color: '#94a3b8' },
      axisLabel: { color: '#94a3b8', fontSize: 10, formatter: '${value}B' },
      splitLine: { lineStyle: { color: '#2a2d3a' } },
    },
    series: financialsData.map(d => ({
      name: d.provider,
      data: d.quarterly.map(q => q.ai_capex_bn),
      type: 'bar' as const,
      stack: 'capex',
      itemStyle: {
        color: PROVIDER_COLORS[d.provider] || '#94a3b8',
        borderRadius: [2, 2, 0, 0],
      },
    })),
    tooltip: { trigger: 'axis' },
  };

  // Conversion velocity
  const velocityOption: EChartsOption = {
    backgroundColor: 'transparent',
    grid: { top: 40, right: 20, bottom: 30, left: 50 },
    legend: {
      data: financialsData.map(d => d.provider),
      textStyle: { color: '#94a3b8', fontSize: 10 },
      top: 0,
    },
    xAxis: {
      type: 'category',
      data: quarters,
      axisLabel: { color: '#94a3b8', fontSize: 10 },
      axisLine: { lineStyle: { color: '#2a2d3a' } },
    },
    yAxis: {
      type: 'value',
      name: 'Rev/Capex',
      nameTextStyle: { color: '#94a3b8' },
      axisLabel: { color: '#94a3b8', fontSize: 10 },
      splitLine: { lineStyle: { color: '#2a2d3a' } },
    },
    series: financialsData.map(d => ({
      name: d.provider,
      data: d.quarterly.map(q => q.conversion_velocity),
      type: 'line' as const,
      smooth: true,
      symbol: 'circle',
      symbolSize: 6,
      lineStyle: { color: PROVIDER_COLORS[d.provider] || '#94a3b8', width: 2 },
      itemStyle: { color: PROVIDER_COLORS[d.provider] || '#94a3b8' },
    })),
    tooltip: { trigger: 'axis' },
  };

  // Summary table
  const latestQuarter = quarters[quarters.length - 1];
  const summary = financialsData.map(d => {
    const latest = d.quarterly[d.quarterly.length - 1];
    const prev = d.quarterly.length > 1 ? d.quarterly[d.quarterly.length - 2] : latest;
    return {
      provider: d.provider,
      capex: latest?.ai_capex_bn || 0,
      revenue: latest?.ai_revenue_bn || 0,
      velocity: latest?.conversion_velocity || 0,
      capexGrowth: prev?.ai_capex_bn
        ? ((latest.ai_capex_bn - prev.ai_capex_bn) / prev.ai_capex_bn * 100)
        : 0,
    };
  });

  return (
    <div className="dash-card">
      <h2 className="text-lg font-semibold mb-4 text-white">Quarterly Fundamentals</h2>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div>
          <div className="text-xs text-slate-400 mb-1">AI Capex by Provider (Stacked)</div>
          <EChart option={capexOption} height="280px" />
        </div>
        <div>
          <div className="text-xs text-slate-400 mb-1">Capex → Revenue Conversion Velocity</div>
          <EChart option={velocityOption} height="280px" />
        </div>
      </div>

      {/* Summary Table */}
      <div className="mt-4">
        <div className="text-xs text-slate-400 mb-2">Latest Quarter: {latestQuarter}</div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-dash-border">
                <th className="text-left py-1 text-slate-400 font-medium">Provider</th>
                <th className="text-right py-1 text-slate-400 font-medium">AI Capex</th>
                <th className="text-right py-1 text-slate-400 font-medium">QoQ Growth</th>
                <th className="text-right py-1 text-slate-400 font-medium">AI Revenue</th>
                <th className="text-right py-1 text-slate-400 font-medium">Velocity</th>
              </tr>
            </thead>
            <tbody>
              {summary.map((d, i) => (
                <tr key={i} className="border-b border-dash-border/50">
                  <td className="py-1.5">
                    <span className="inline-block w-2 h-2 rounded-full mr-2" style={{ backgroundColor: PROVIDER_COLORS[d.provider] || '#94a3b8' }} />
                    <span className="text-white">{d.provider}</span>
                  </td>
                  <td className="py-1.5 text-right text-white">${d.capex.toFixed(1)}B</td>
                  <td className={`py-1.5 text-right ${d.capexGrowth >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                    {d.capexGrowth >= 0 ? '+' : ''}{d.capexGrowth.toFixed(1)}%
                  </td>
                  <td className="py-1.5 text-right text-white">${d.revenue.toFixed(1)}B</td>
                  <td className="py-1.5 text-right text-slate-300">{d.velocity.toFixed(3)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
