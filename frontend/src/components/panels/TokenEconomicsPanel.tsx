'use client';

import React, { useState } from 'react';
import EChart from '../charts/EChart';
import type { EChartsOption } from 'echarts';

interface TokenSnapshot {
  date: string;
  input_price: number;
  output_price: number;
}

interface ModelPricing {
  provider: string;
  model: string;
  family: string;
  snapshots: TokenSnapshot[];
}

interface Props {
  tokenPricingData: ModelPricing[];
}

const PROVIDER_COLORS: Record<string, string> = {
  OpenAI: '#22c55e',
  Anthropic: '#6366f1',
  Google: '#3b82f6',
  Amazon: '#eab308',
};

export default function TokenEconomicsPanel({ tokenPricingData }: Props) {
  const [priceType, setPriceType] = useState<'input' | 'output'>('input');

  const providers = [...new Set(tokenPricingData.map(d => d.provider))];

  // Price trends per model
  const trendOption: EChartsOption = {
    backgroundColor: 'transparent',
    grid: { top: 30, right: 20, bottom: 30, left: 60 },
    legend: {
      data: tokenPricingData.map(d => d.model),
      textStyle: { color: '#94a3b8', fontSize: 10 },
      top: 0,
      type: 'scroll',
    },
    xAxis: {
      type: 'category',
      data: tokenPricingData[0]?.snapshots
        .filter((_, i) => i % 7 === 0)
        .map(s => s.date.slice(5)) || [],
      axisLabel: { color: '#94a3b8', fontSize: 10 },
      axisLine: { lineStyle: { color: '#2a2d3a' } },
    },
    yAxis: {
      type: 'log',
      name: '$/1M tokens',
      nameTextStyle: { color: '#94a3b8' },
      axisLabel: { color: '#94a3b8', fontSize: 10, formatter: '${value}' },
      splitLine: { lineStyle: { color: '#2a2d3a' } },
    },
    series: tokenPricingData.map(d => ({
      name: d.model,
      data: d.snapshots
        .filter((_, i) => i % 7 === 0)
        .map(s => priceType === 'input' ? s.input_price : s.output_price),
      type: 'line' as const,
      smooth: true,
      symbol: 'none',
      lineStyle: {
        color: PROVIDER_COLORS[d.provider] || '#94a3b8',
        width: 1.5,
        type: d.model.includes('mini') || d.model.includes('lite') || d.model.includes('flash') ? 'dashed' as const : 'solid' as const,
      },
    })),
    tooltip: { trigger: 'axis' },
  };

  // Current pricing comparison bar chart
  const currentPrices = tokenPricingData.map(d => {
    const latest = d.snapshots[d.snapshots.length - 1];
    return {
      model: d.model,
      provider: d.provider,
      input: latest?.input_price || 0,
      output: latest?.output_price || 0,
    };
  }).sort((a, b) => a.input - b.input);

  const barOption: EChartsOption = {
    backgroundColor: 'transparent',
    grid: { top: 10, right: 20, bottom: 5, left: 100 },
    xAxis: {
      type: 'value',
      name: '$/1M tokens',
      nameTextStyle: { color: '#94a3b8' },
      axisLabel: { color: '#94a3b8', fontSize: 10, formatter: '${value}' },
      splitLine: { lineStyle: { color: '#2a2d3a' } },
    },
    yAxis: {
      type: 'category',
      data: currentPrices.map(d => d.model),
      axisLabel: { color: '#94a3b8', fontSize: 10 },
      axisLine: { show: false },
      axisTick: { show: false },
    },
    series: [
      {
        name: 'Input',
        type: 'bar',
        data: currentPrices.map(d => ({
          value: d.input,
          itemStyle: { color: PROVIDER_COLORS[d.provider] || '#94a3b8', borderRadius: [0, 3, 3, 0] },
        })),
        barWidth: 8,
        barGap: '30%',
      },
      {
        name: 'Output',
        type: 'bar',
        data: currentPrices.map(d => ({
          value: d.output,
          itemStyle: { color: `${PROVIDER_COLORS[d.provider] || '#94a3b8'}80`, borderRadius: [0, 3, 3, 0] },
        })),
        barWidth: 8,
      },
    ],
    tooltip: {
      trigger: 'axis',
      formatter: (params: any) => {
        const idx = params[0].dataIndex;
        const m = currentPrices[idx];
        return `${m.model} (${m.provider})<br/>Input: $${m.input}/1M<br/>Output: $${m.output}/1M`;
      },
    },
    legend: { data: ['Input', 'Output'], textStyle: { color: '#94a3b8' }, top: 0, show: false },
  };

  // Token deflation rates
  const deflationRates = tokenPricingData.map(d => {
    const snaps = d.snapshots;
    if (snaps.length < 30) return { model: d.model, provider: d.provider, rate30: 0, rate90: 0 };
    const latest = snaps[snaps.length - 1].input_price;
    const d30ago = snaps[Math.max(0, snaps.length - 30)].input_price;
    const d90ago = snaps[Math.max(0, snaps.length - 90)].input_price;
    const rate30 = d30ago > 0 ? ((latest - d30ago) / d30ago) * 100 : 0;
    const rate90 = d90ago > 0 ? ((latest - d90ago) / d90ago) * 100 : 0;
    return { model: d.model, provider: d.provider, rate30, rate90 };
  });

  return (
    <div className="dash-card">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-white">Token Economics</h2>
        <div className="flex gap-2">
          <button
            onClick={() => setPriceType('input')}
            className={`px-3 py-1 text-xs rounded-full ${priceType === 'input' ? 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/30' : 'text-slate-400 border border-transparent'}`}
          >Input</button>
          <button
            onClick={() => setPriceType('output')}
            className={`px-3 py-1 text-xs rounded-full ${priceType === 'output' ? 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/30' : 'text-slate-400 border border-transparent'}`}
          >Output</button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div>
          <div className="text-xs text-slate-400 mb-1">{priceType === 'input' ? 'Input' : 'Output'} Price Trends ($/1M tokens, log scale)</div>
          <EChart option={trendOption} height="280px" />
        </div>
        <div>
          <div className="text-xs text-slate-400 mb-1">Current Pricing by Model</div>
          <EChart option={barOption} height="280px" />
        </div>
      </div>

      {/* Deflation table */}
      <div className="mt-4">
        <div className="text-xs text-slate-400 mb-2">Token Deflation Rates (Input)</div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-dash-border">
                <th className="text-left py-1 text-slate-400 font-medium">Model</th>
                <th className="text-left py-1 text-slate-400 font-medium">Provider</th>
                <th className="text-right py-1 text-slate-400 font-medium">30d Change</th>
                <th className="text-right py-1 text-slate-400 font-medium">90d Change</th>
              </tr>
            </thead>
            <tbody>
              {deflationRates.map((d, i) => (
                <tr key={i} className="border-b border-dash-border/50">
                  <td className="py-1.5 text-white">{d.model}</td>
                  <td className="py-1.5 text-slate-300">{d.provider}</td>
                  <td className={`py-1.5 text-right ${d.rate30 < 0 ? 'text-green-400' : 'text-red-400'}`}>
                    {d.rate30 < 0 ? '' : '+'}{d.rate30.toFixed(1)}%
                  </td>
                  <td className={`py-1.5 text-right ${d.rate90 < 0 ? 'text-green-400' : 'text-red-400'}`}>
                    {d.rate90 < 0 ? '' : '+'}{d.rate90.toFixed(1)}%
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
