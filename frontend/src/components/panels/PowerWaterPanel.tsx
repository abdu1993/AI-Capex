'use client';

import React, { useState } from 'react';
import EChart from '../charts/EChart';
import type { EChartsOption } from 'echarts';

interface PowerDatapoint {
  timestamp: string;
  value: number;
  unit: string;
}

interface NightBaseLoad {
  date: string;
  value: number;
}

interface Props {
  powerData: {
    timeseries: Record<string, PowerDatapoint[]>;
    night_base_load: Record<string, NightBaseLoad[]>;
  };
}

const REGION_COLORS: Record<string, string> = {
  PJM: '#6366f1',
  ERCO: '#22c55e',
  DUK: '#eab308',
};

export default function PowerWaterPanel({ powerData }: Props) {
  const regions = Object.keys(powerData.timeseries);
  const [selectedRegion, setSelectedRegion] = useState(regions[0] || 'PJM');

  const series = powerData.timeseries[selectedRegion] || [];
  const nightBase = powerData.night_base_load[selectedRegion] || [];

  // Downsample for display (every 4th point)
  const displaySeries = series.filter((_, i) => i % 4 === 0);

  const demandOption: EChartsOption = {
    backgroundColor: 'transparent',
    grid: { top: 30, right: 20, bottom: 30, left: 60 },
    legend: { data: ['Demand (MW)'], textStyle: { color: '#94a3b8' }, top: 0 },
    xAxis: {
      type: 'category',
      data: displaySeries.map(d => {
        const dt = new Date(d.timestamp);
        return `${(dt.getMonth() + 1).toString().padStart(2, '0')}/${dt.getDate().toString().padStart(2, '0')} ${dt.getHours().toString().padStart(2, '0')}:00`;
      }),
      axisLabel: { color: '#94a3b8', fontSize: 9, rotate: 45 },
      axisLine: { lineStyle: { color: '#2a2d3a' } },
    },
    yAxis: {
      type: 'value',
      name: 'MW',
      nameTextStyle: { color: '#94a3b8' },
      axisLabel: { color: '#94a3b8', fontSize: 10 },
      splitLine: { lineStyle: { color: '#2a2d3a' } },
    },
    series: [{
      name: 'Demand (MW)',
      data: displaySeries.map(d => d.value),
      type: 'line',
      smooth: true,
      symbol: 'none',
      lineStyle: { color: REGION_COLORS[selectedRegion] || '#6366f1', width: 1.5 },
      areaStyle: {
        color: {
          type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
          colorStops: [
            { offset: 0, color: `${REGION_COLORS[selectedRegion] || '#6366f1'}40` },
            { offset: 1, color: `${REGION_COLORS[selectedRegion] || '#6366f1'}05` },
          ],
        },
      },
    }],
    tooltip: { trigger: 'axis' },
    dataZoom: [{ type: 'inside', start: 70, end: 100 }],
  };

  const nightOption: EChartsOption = {
    backgroundColor: 'transparent',
    grid: { top: 30, right: 20, bottom: 30, left: 60 },
    legend: { data: ['Night Base Load (2-5AM)'], textStyle: { color: '#94a3b8' }, top: 0 },
    xAxis: {
      type: 'category',
      data: nightBase.map(d => d.date ? d.date.slice(5) : ''),
      axisLabel: { color: '#94a3b8', fontSize: 10 },
      axisLine: { lineStyle: { color: '#2a2d3a' } },
    },
    yAxis: {
      type: 'value',
      name: 'MW',
      nameTextStyle: { color: '#94a3b8' },
      axisLabel: { color: '#94a3b8', fontSize: 10 },
      splitLine: { lineStyle: { color: '#2a2d3a' } },
    },
    series: [{
      name: 'Night Base Load (2-5AM)',
      data: nightBase.map(d => d.value),
      type: 'bar',
      itemStyle: { color: '#a855f7', borderRadius: [4, 4, 0, 0] },
      barWidth: '60%',
    }],
    tooltip: { trigger: 'axis' },
  };

  return (
    <div className="dash-card">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-white">Power & Water</h2>
        <div className="flex gap-2">
          {regions.map(r => (
            <button
              key={r}
              onClick={() => setSelectedRegion(r)}
              className={`px-3 py-1 text-xs rounded-full transition-colors ${
                selectedRegion === r
                  ? 'bg-indigo-500/20 text-indigo-400 border border-indigo-500/30'
                  : 'text-slate-400 hover:text-white border border-transparent'
              }`}
            >
              {r}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div>
          <div className="text-xs text-slate-400 mb-1">Grid Demand — {selectedRegion}</div>
          <EChart option={demandOption} height="280px" />
        </div>
        <div>
          <div className="text-xs text-slate-400 mb-1">Night Base Load Trend — {selectedRegion}</div>
          <EChart option={nightOption} height="280px" />
        </div>
      </div>
    </div>
  );
}
