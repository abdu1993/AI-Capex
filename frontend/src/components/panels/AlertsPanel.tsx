'use client';

import React from 'react';
import AlertBadge from '../ui/AlertBadge';

interface Alert {
  id: number;
  type: string;
  severity: string;
  message: string;
  triggered_at: string;
  acknowledged: boolean;
}

interface Props {
  alerts: Alert[];
}

const ALERT_TYPE_LABELS: Record<string, string> = {
  capex_power_divergence: 'Capex-Power Divergence',
  overbuild: 'Overbuild Signal',
  tightness: 'Market Tightness',
  inference_ramp: 'Inference Ramp',
  shell_risk: 'Shell Risk',
};

export default function AlertsPanel({ alerts }: Props) {
  const sortedAlerts = [...alerts].sort((a, b) => {
    const sevOrder: Record<string, number> = { critical: 0, warning: 1, info: 2 };
    return (sevOrder[a.severity] || 3) - (sevOrder[b.severity] || 3);
  });

  return (
    <div className="dash-card">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-white">Active Alerts</h2>
        <span className="text-xs text-slate-400">{alerts.filter(a => !a.acknowledged).length} unacknowledged</span>
      </div>

      {sortedAlerts.length === 0 ? (
        <div className="text-sm text-slate-400 py-8 text-center">No active alerts</div>
      ) : (
        <div className="space-y-3">
          {sortedAlerts.map(alert => (
            <div
              key={alert.id}
              className={`p-3 rounded-lg border ${
                alert.acknowledged
                  ? 'border-dash-border/50 opacity-60'
                  : alert.severity === 'critical'
                    ? 'border-red-500/30 bg-red-500/5'
                    : alert.severity === 'warning'
                      ? 'border-yellow-500/30 bg-yellow-500/5'
                      : 'border-blue-500/30 bg-blue-500/5'
              }`}
            >
              <div className="flex items-center justify-between mb-1">
                <div className="flex items-center gap-2">
                  <AlertBadge severity={alert.severity} />
                  <span className="text-xs text-slate-400">
                    {ALERT_TYPE_LABELS[alert.type] || alert.type}
                  </span>
                </div>
                <span className="text-xs text-slate-500">
                  {new Date(alert.triggered_at).toLocaleString()}
                </span>
              </div>
              <p className="text-sm text-slate-200">{alert.message}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
