'use client';

import React from 'react';
import EChart from '../charts/EChart';
import type { EChartsOption } from 'echarts';

interface BandwidthDatapoint {
  date: string;
  value: number;
  unit: string;
}

interface Props {
  bandwidthData: Record<string, BandwidthDatapoint[]>;
}

const LOC_COLORS: Record<string, string> = {
  US: '#6366f1',
  'US-VA': '#ef4444',
  'US-TX': '#22c55e',
  'US-CA': '#eab308',
  'US-OR': '#06b6d4',
};

const LOC_LABELS: Record<string, string> = {
  US: 'United States',
  'US-VA': 'Virginia (DC Alley)',
  'US-TX': 'Texas',
  'US-CA': 'California',
  'US-OR': 'Oregon',
};

export default function BandwidthPanel({ bandwidthData }: Props) {
  const locations = Object.keys(bandwidthData);

  // All locations on one chart
  const trendOption: EChartsOption = {
    backgroundColor: 'transparent',
    grid: { top: 40, right: 20, bottom: 30, left: 50 },
    legend: {
      data: locations.map(l => LOC_LABELS[l] || l),
      textStyle: { color: '#94a3b8', fontSize: 10 },
      top: 0,
    },
    xAxis: {
      type: 'category',
      data: (bandwidthData[locations[0]] || []).map(d => d.date.slice(5)),
      axisLabel: { color: '#94a3b8', fontSize: 10 },
      axisLine: { lineStyle: { color: '#2a2d3a' } },
    },
    yAxis: {
      type: 'value',
      name: 'Traffic Index',
      nameTextStyle: { color: '#94a3b8' },
      axisLabel: { color: '#94a3b8', fontSize: 10 },
      splitLine: { lineStyle: { color: '#2a2d3a' } },
    },
    series: locations.map(loc => ({
      name: LOC_LABELS[loc] || loc,
      data: (bandwidthData[loc] || []).map(d => d.value),
      type: 'line' as const,
      smooth: true,
      symbol: 'none',
      lineStyle: { color: LOC_COLORS[loc] || '#94a3b8', width: 2 },
    })),
    tooltip: { trigger: 'axis' },
    dataZoom: [{ type: 'inside', start: 0, end: 100 }],
  };

  // Growth rates
  const growthData = locations.map(loc => {
    const series = bandwidthData[loc] || [];
    if (series.length < 7) return { location: loc, growth7d: 0, growth30d: 0 };
    const latest = series[series.length - 1].value;
    const d7 = series[Math.max(0, series.length - 7)].value;
    const d30 = series[Math.max(0, series.length - 30)].value;
    return {
      location: loc,
      growth7d: d7 > 0 ? ((latest - d7) / d7) * 100 : 0,
      growth30d: d30 > 0 ? ((latest - d30) / d30) * 100 : 0,
    };
  });

  const growthOption: EChartsOption = {
    backgroundColor: 'transparent',
    grid: { top: 10, right: 20, bottom: 5, left: 110 },
    xAxis: {
      type: 'value',
      name: '% Growth',
      nameTextStyle: { color: '#94a3b8' },
      axisLabel: { color: '#94a3b8', fontSize: 10 },
      splitLine: { lineStyle: { color: '#2a2d3a' } },
    },
    yAxis: {
      type: 'category',
      data: growthData.map(d => LOC_LABELS[d.location] || d.location),
      axisLabel: { color: '#94a3b8', fontSize: 10 },
      axisLine: { show: false },
      axisTick: { show: false },
    },
    series: [
      {
        name: '7d Growth',
        type: 'bar',
        data: growthData.map(d => ({
          value: parseFloat(d.growth7d.toFixed(2)),
          itemStyle: { color: '#6366f1', borderRadius: [0, 3, 3, 0] },
        })),
        barWidth: 10,
        barGap: '30%',
      },
      {
        name: '30d Growth',
        type: 'bar',
        data: growthData.map(d => ({
          value: parseFloat(d.growth30d.toFixed(2)),
          itemStyle: { color: '#06b6d4', borderRadius: [0, 3, 3, 0] },
        })),
        barWidth: 10,
      },
    ],
    tooltip: { trigger: 'axis' },
    legend: { data: ['7d Growth', '30d Growth'], textStyle: { color: '#94a3b8' }, show: false },
  };

  return (
    <div className="dash-card">
      <h2 className="text-lg font-semibold mb-4 text-white">Bandwidth / Inference Exhaust</h2>
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2">
          <div className="text-xs text-slate-400 mb-1">HTTP Traffic Trends by Region (Cloudflare Radar)</div>
          <EChart option={trendOption} height="280px" />
        </div>
        <div>
          <div className="text-xs text-slate-400 mb-1">Traffic Growth Rates</div>
          <EChart option={growthOption} height="280px" />
        </div>
      </div>
    </div>
  );
}
