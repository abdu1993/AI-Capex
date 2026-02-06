'use client';

import React from 'react';

interface MetricCardProps {
  label: string;
  value: string | number;
  change?: number;
  unit?: string;
  confidence?: number;
}

export default function MetricCard({ label, value, change, unit, confidence }: MetricCardProps) {
  return (
    <div className="dash-card">
      <div className="text-xs text-slate-400 uppercase tracking-wider mb-1">{label}</div>
      <div className="flex items-baseline gap-2">
        <span className="text-2xl font-bold text-white">{value}</span>
        {unit && <span className="text-sm text-slate-400">{unit}</span>}
      </div>
      {change !== undefined && (
        <div className={`text-sm mt-1 ${change >= 0 ? 'text-green-400' : 'text-red-400'}`}>
          {change >= 0 ? '▲' : '▼'} {Math.abs(change).toFixed(1)}%
        </div>
      )}
      {confidence !== undefined && (
        <div className="mt-1">
          <div className="text-xs text-slate-500">Confidence</div>
          <div className="w-full bg-gray-700 rounded-full h-1 mt-0.5">
            <div
              className="h-1 rounded-full"
              style={{
                width: `${confidence * 100}%`,
                backgroundColor: confidence > 0.7 ? '#22c55e' : confidence > 0.4 ? '#eab308' : '#ef4444',
              }}
            />
          </div>
        </div>
      )}
    </div>
  );
}
