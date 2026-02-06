'use client';

import React, { useState } from 'react';
import EChart from '../charts/EChart';
import type { EChartsOption } from 'echarts';

interface SpotDatapoint {
  timestamp: string;
  price: number;
  available: number;
  gpu: string;
  region: string;
}

interface Props {
  gpuSpotData: Record<string, SpotDatapoint[]>;
}

const GPU_COLORS: Record<string, string> = {
  H100: '#ef4444',
  A100: '#6366f1',
  A10G: '#22c55e',
  L4: '#eab308',
};

export default function ComputeMarketPanel({ gpuSpotData }: Props) {
  const gpuTypes = [...new Set(Object.values(gpuSpotData).flat().map(d => d.gpu))];
  const [selectedGPU, setSelectedGPU] = useState(gpuTypes[0] || 'H100');
  const region = 'us-east-1';

  const key = `${selectedGPU}/${region}`;
  const series = gpuSpotData[key] || [];
  // Downsample
  const display = series.filter((_, i) => i % 6 === 0);

  const priceOption: EChartsOption = {
    backgroundColor: 'transparent',
    grid: { top: 30, right: 20, bottom: 30, left: 50 },
    legend: { data: [`${selectedGPU} Spot Price`], textStyle: { color: '#94a3b8' }, top: 0 },
    xAxis: {
      type: 'category',
      data: display.map(d => {
        const dt = new Date(d.timestamp);
        return `${(dt.getMonth() + 1)}/${dt.getDate()} ${dt.getHours()}:00`;
      }),
      axisLabel: { color: '#94a3b8', fontSize: 9, rotate: 45 },
      axisLine: { lineStyle: { color: '#2a2d3a' } },
    },
    yAxis: {
      type: 'value',
      name: '$/hr',
      nameTextStyle: { color: '#94a3b8' },
      axisLabel: { color: '#94a3b8', fontSize: 10, formatter: '${value}' },
      splitLine: { lineStyle: { color: '#2a2d3a' } },
    },
    series: [{
      name: `${selectedGPU} Spot Price`,
      data: display.map(d => d.price),
      type: 'line',
      smooth: true,
      symbol: 'none',
      lineStyle: { color: GPU_COLORS[selectedGPU] || '#6366f1', width: 2 },
      areaStyle: {
        color: {
          type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
          colorStops: [
            { offset: 0, color: `${GPU_COLORS[selectedGPU] || '#6366f1'}30` },
            { offset: 1, color: `${GPU_COLORS[selectedGPU] || '#6366f1'}05` },
          ],
        },
      },
    }],
    tooltip: { trigger: 'axis', formatter: (params: any) => {
      const p = params[0];
      return `${p.name}<br/>${p.seriesName}: $${p.value.toFixed(2)}/hr`;
    }},
    dataZoom: [{ type: 'inside', start: 50, end: 100 }],
  };

  // Availability heatmap-like bars
  const availData: number[] = display.map(d => d.available ? 1 : 0);
  const availPercent = display.length > 0
    ? (availData.reduce((a: number, b: number) => a + b, 0) / display.length * 100).toFixed(1)
    : '0';

  // Multi-GPU comparison
  const comparisonOption: EChartsOption = {
    backgroundColor: 'transparent',
    grid: { top: 30, right: 20, bottom: 30, left: 50 },
    legend: { data: gpuTypes, textStyle: { color: '#94a3b8' }, top: 0 },
    xAxis: {
      type: 'category',
      data: (() => {
        const ref = gpuSpotData[`${gpuTypes[0]}/${region}`] || [];
        return ref.filter((_, i) => i % 24 === 0).map(d => {
          const dt = new Date(d.timestamp);
          return `${(dt.getMonth() + 1)}/${dt.getDate()}`;
        });
      })(),
      axisLabel: { color: '#94a3b8', fontSize: 10 },
      axisLine: { lineStyle: { color: '#2a2d3a' } },
    },
    yAxis: {
      type: 'value',
      name: '$/hr',
      nameTextStyle: { color: '#94a3b8' },
      axisLabel: { color: '#94a3b8', fontSize: 10, formatter: '${value}' },
      splitLine: { lineStyle: { color: '#2a2d3a' } },
    },
    series: gpuTypes.map(gpu => {
      const data = (gpuSpotData[`${gpu}/${region}`] || []).filter((_, i) => i % 24 === 0);
      return {
        name: gpu,
        data: data.map(d => d.price),
        type: 'line' as const,
        smooth: true,
        symbol: 'none',
        lineStyle: { color: GPU_COLORS[gpu] || '#94a3b8', width: 1.5 },
      };
    }),
    tooltip: { trigger: 'axis' },
  };

  return (
    <div className="dash-card">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-white">Compute Market Tightness</h2>
        <div className="flex gap-2">
          {gpuTypes.map(g => (
            <button
              key={g}
              onClick={() => setSelectedGPU(g)}
              className={`px-3 py-1 text-xs rounded-full transition-colors ${
                selectedGPU === g
                  ? 'bg-red-500/20 text-red-400 border border-red-500/30'
                  : 'text-slate-400 hover:text-white border border-transparent'
              }`}
            >
              {g}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div>
          <div className="flex items-center justify-between mb-1">
            <span className="text-xs text-slate-400">Spot Price — {selectedGPU} ({region})</span>
            <span className="text-xs text-slate-400">Availability: <span className="text-white font-medium">{availPercent}%</span></span>
          </div>
          <EChart option={priceOption} height="280px" />
        </div>
        <div>
          <div className="text-xs text-slate-400 mb-1">GPU Spot Comparison (Daily Avg)</div>
          <EChart option={comparisonOption} height="280px" />
        </div>
      </div>
    </div>
  );
}
