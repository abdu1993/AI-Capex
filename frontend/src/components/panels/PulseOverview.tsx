'use client';

import React from 'react';
import ScoreGauge from '../ui/ScoreGauge';
import EChart from '../charts/EChart';
import type { EChartsOption } from 'echarts';

interface ScoreComponent {
  score: number;
  confidence: number;
}

interface ScoreEntry {
  date: string;
  score: number;
  components: Record<string, ScoreComponent>;
}

interface Props {
  currentScore: {
    score: number;
    components: Record<string, ScoreComponent>;
    weights: Record<string, number>;
  };
  scoreHistory: ScoreEntry[];
}

const COMPONENT_LABELS: Record<string, string> = {
  power_baseload: 'Power Base Load',
  gpu_spot_tightness: 'GPU Spot Tightness',
  token_deflation: 'Token Deflation',
  bandwidth_proxy: 'Bandwidth Proxy',
  water_anomaly: 'Water Anomaly',
  labor_ops_ramp: 'Labor Ops Ramp',
  shadow_price_spread: 'Shadow Price',
  pue_cooling: 'PUE/Cooling',
};

export default function PulseOverview({ currentScore, scoreHistory }: Props) {
  const last7 = scoreHistory.slice(-7);
  const last30 = scoreHistory.slice(-30);
  const last90 = scoreHistory;

  const change7 = last7.length >= 2 ? last7[last7.length - 1].score - last7[0].score : 0;
  const change30 = last30.length >= 2 ? last30[last30.length - 1].score - last30[0].score : 0;
  const change90 = last90.length >= 2 ? last90[last90.length - 1].score - last90[0].score : 0;

  const trendOption: EChartsOption = {
    backgroundColor: 'transparent',
    grid: { top: 10, right: 10, bottom: 30, left: 40 },
    xAxis: {
      type: 'category',
      data: scoreHistory.map(d => d.date.slice(5)),
      axisLabel: { color: '#94a3b8', fontSize: 10 },
      axisLine: { lineStyle: { color: '#2a2d3a' } },
    },
    yAxis: {
      type: 'value',
      min: 0,
      max: 100,
      axisLabel: { color: '#94a3b8', fontSize: 10 },
      splitLine: { lineStyle: { color: '#2a2d3a' } },
    },
    series: [{
      data: scoreHistory.map(d => d.score),
      type: 'line',
      smooth: true,
      lineStyle: { color: '#6366f1', width: 2 },
      areaStyle: {
        color: {
          type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
          colorStops: [
            { offset: 0, color: 'rgba(99,102,241,0.3)' },
            { offset: 1, color: 'rgba(99,102,241,0.02)' },
          ],
        },
      },
      symbol: 'none',
    }],
    tooltip: { trigger: 'axis' },
  };

  const components = currentScore.components;
  const weights = currentScore.weights;

  const componentBars: EChartsOption = {
    backgroundColor: 'transparent',
    grid: { top: 5, right: 10, bottom: 5, left: 120 },
    xAxis: { type: 'value', max: 1, axisLabel: { show: false }, splitLine: { show: false } },
    yAxis: {
      type: 'category',
      data: Object.keys(components).map(k => COMPONENT_LABELS[k] || k),
      axisLabel: { color: '#94a3b8', fontSize: 11 },
      axisLine: { show: false },
      axisTick: { show: false },
    },
    series: [{
      type: 'bar',
      data: Object.entries(components).map(([k, v]) => ({
        value: v.score,
        itemStyle: {
          color: v.confidence > 0.5 ? '#6366f1' : '#4a4d5a',
          borderRadius: [0, 4, 4, 0],
        },
      })),
      barWidth: 14,
    }],
    tooltip: {
      trigger: 'axis',
      formatter: (params: any) => {
        const p = params[0];
        const key = Object.keys(components)[p.dataIndex];
        const comp = components[key];
        return `${COMPONENT_LABELS[key] || key}<br/>Score: ${(comp.score * 100).toFixed(1)}<br/>Confidence: ${(comp.confidence * 100).toFixed(0)}%<br/>Weight: ${weights[key] || 0}`;
      },
    },
  };

  return (
    <div className="dash-card">
      <h2 className="text-lg font-semibold mb-4 text-white">Pulse Overview</h2>
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Score Gauge */}
        <div className="flex flex-col items-center">
          <div className="relative">
            <ScoreGauge score={currentScore.score} size={180} />
          </div>
          <div className="text-sm font-medium text-slate-300 mt-2">Utilization Confidence</div>
          <div className="flex gap-4 mt-3 text-xs">
            <div className={change7 >= 0 ? 'text-green-400' : 'text-red-400'}>
              7d: {change7 >= 0 ? '+' : ''}{change7.toFixed(1)}
            </div>
            <div className={change30 >= 0 ? 'text-green-400' : 'text-red-400'}>
              30d: {change30 >= 0 ? '+' : ''}{change30.toFixed(1)}
            </div>
            <div className={change90 >= 0 ? 'text-green-400' : 'text-red-400'}>
              90d: {change90 >= 0 ? '+' : ''}{change90.toFixed(1)}
            </div>
          </div>
        </div>

        {/* Trend Chart */}
        <div>
          <div className="text-xs text-slate-400 mb-1">Score Trend (90d)</div>
          <EChart option={trendOption} height="180px" />
        </div>

        {/* Component Breakdown */}
        <div>
          <div className="text-xs text-slate-400 mb-1">Component Scores</div>
          <EChart option={componentBars} height="180px" />
        </div>
      </div>
    </div>
  );
}
