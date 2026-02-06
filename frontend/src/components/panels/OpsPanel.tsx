'use client';

import React, { useState } from 'react';
import EChart from '../charts/EChart';
import type { EChartsOption } from 'echarts';

interface LaborDatapoint {
  date: string;
  ops_roles: number;
  construction_roles: number;
  cooling_roles: number;
}

interface Props {
  laborData: Record<string, LaborDatapoint[]>;
}

export default function OpsPanel({ laborData }: Props) {
  const regions = Object.keys(laborData);
  const [selectedRegion, setSelectedRegion] = useState(regions[0] || 'Ashburn/Loudoun');

  const series = laborData[selectedRegion] || [];

  const chartOption: EChartsOption = {
    backgroundColor: 'transparent',
    grid: { top: 40, right: 20, bottom: 30, left: 50 },
    legend: {
      data: ['Ops Roles', 'Construction Roles', 'Cooling Specialists'],
      textStyle: { color: '#94a3b8', fontSize: 10 },
      top: 0,
    },
    xAxis: {
      type: 'category',
      data: series.map(d => d.date.slice(5)),
      axisLabel: { color: '#94a3b8', fontSize: 10 },
      axisLine: { lineStyle: { color: '#2a2d3a' } },
    },
    yAxis: {
      type: 'value',
      name: 'Postings',
      nameTextStyle: { color: '#94a3b8' },
      axisLabel: { color: '#94a3b8', fontSize: 10 },
      splitLine: { lineStyle: { color: '#2a2d3a' } },
    },
    series: [
      {
        name: 'Ops Roles',
        data: series.map(d => d.ops_roles),
        type: 'line',
        smooth: true,
        symbol: 'none',
        lineStyle: { color: '#6366f1', width: 2 },
        areaStyle: {
          color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
            colorStops: [
              { offset: 0, color: 'rgba(99,102,241,0.2)' },
              { offset: 1, color: 'rgba(99,102,241,0.02)' },
            ],
          },
        },
      },
      {
        name: 'Construction Roles',
        data: series.map(d => d.construction_roles),
        type: 'line',
        smooth: true,
        symbol: 'none',
        lineStyle: { color: '#eab308', width: 2 },
      },
      {
        name: 'Cooling Specialists',
        data: series.map(d => d.cooling_roles),
        type: 'line',
        smooth: true,
        symbol: 'none',
        lineStyle: { color: '#06b6d4', width: 2 },
      },
    ],
    tooltip: { trigger: 'axis' },
  };

  // Ratio chart: ops vs construction
  const ratioData = series.map(d => ({
    date: d.date,
    ratio: d.construction_roles > 0 ? d.ops_roles / d.construction_roles : 0,
  }));

  const ratioOption: EChartsOption = {
    backgroundColor: 'transparent',
    grid: { top: 20, right: 20, bottom: 30, left: 50 },
    xAxis: {
      type: 'category',
      data: ratioData.map(d => d.date.slice(5)),
      axisLabel: { color: '#94a3b8', fontSize: 10 },
      axisLine: { lineStyle: { color: '#2a2d3a' } },
    },
    yAxis: {
      type: 'value',
      name: 'Ops/Construction',
      nameTextStyle: { color: '#94a3b8' },
      axisLabel: { color: '#94a3b8', fontSize: 10 },
      splitLine: { lineStyle: { color: '#2a2d3a' } },
    },
    series: [{
      data: ratioData.map(d => parseFloat(d.ratio.toFixed(3))),
      type: 'line',
      smooth: true,
      symbol: 'none',
      lineStyle: { color: '#a855f7', width: 2 },
      areaStyle: {
        color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
          colorStops: [
            { offset: 0, color: 'rgba(168,85,247,0.2)' },
            { offset: 1, color: 'rgba(168,85,247,0.02)' },
          ],
        },
      },
    }],
    tooltip: {
      trigger: 'axis',
      formatter: (params: any) => `Ops/Construction Ratio: ${params[0].value}`,
    },
  };

  return (
    <div className="dash-card">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-white">Ops & Buildout</h2>
        <div className="flex gap-2 flex-wrap">
          {regions.map(r => (
            <button
              key={r}
              onClick={() => setSelectedRegion(r)}
              className={`px-3 py-1 text-xs rounded-full transition-colors ${
                selectedRegion === r
                  ? 'bg-purple-500/20 text-purple-400 border border-purple-500/30'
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
          <div className="text-xs text-slate-400 mb-1">Job Postings — {selectedRegion}</div>
          <EChart option={chartOption} height="280px" />
        </div>
        <div>
          <div className="text-xs text-slate-400 mb-1">Ops/Construction Ratio (↑ = operationalization)</div>
          <EChart option={ratioOption} height="280px" />
        </div>
      </div>
    </div>
  );
}
