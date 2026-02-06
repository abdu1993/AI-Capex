'use client';

import React from 'react';

interface ConnectorInfo {
  name: string;
  status: string;
  last_success: string | null;
  last_row_count: number;
  rate_limit_events: number;
  schema_version: string;
}

interface Props {
  connectors: ConnectorInfo[];
}

const STATUS_COLORS: Record<string, string> = {
  ok: 'text-green-400',
  error: 'text-red-400',
  rate_limited: 'text-yellow-400',
  stub: 'text-slate-500',
  new: 'text-blue-400',
  unknown: 'text-slate-500',
};

const STATUS_DOTS: Record<string, string> = {
  ok: 'bg-green-400',
  error: 'bg-red-400',
  rate_limited: 'bg-yellow-400',
  stub: 'bg-slate-600',
  new: 'bg-blue-400',
  unknown: 'bg-slate-600',
};

export default function ConnectorStatusPanel({ connectors }: Props) {
  return (
    <div className="dash-card">
      <h2 className="text-lg font-semibold mb-4 text-white">Connector Status</h2>
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr className="border-b border-dash-border">
              <th className="text-left py-1.5 text-slate-400 font-medium">Connector</th>
              <th className="text-center py-1.5 text-slate-400 font-medium">Status</th>
              <th className="text-right py-1.5 text-slate-400 font-medium">Last Pull</th>
              <th className="text-right py-1.5 text-slate-400 font-medium">Rows</th>
              <th className="text-right py-1.5 text-slate-400 font-medium">Rate Limits</th>
              <th className="text-right py-1.5 text-slate-400 font-medium">Version</th>
            </tr>
          </thead>
          <tbody>
            {connectors.map((c, i) => (
              <tr key={i} className="border-b border-dash-border/50">
                <td className="py-2 text-white font-mono">{c.name}</td>
                <td className="py-2 text-center">
                  <span className="inline-flex items-center gap-1.5">
                    <span className={`w-1.5 h-1.5 rounded-full ${STATUS_DOTS[c.status] || 'bg-slate-600'}`} />
                    <span className={STATUS_COLORS[c.status] || 'text-slate-500'}>{c.status}</span>
                  </span>
                </td>
                <td className="py-2 text-right text-slate-300">
                  {c.last_success
                    ? new Date(c.last_success).toLocaleString(undefined, {
                        hour: '2-digit', minute: '2-digit', month: 'short', day: 'numeric',
                      })
                    : '—'}
                </td>
                <td className="py-2 text-right text-slate-300">{c.last_row_count || '—'}</td>
                <td className="py-2 text-right text-slate-300">{c.rate_limit_events || 0}</td>
                <td className="py-2 text-right text-slate-400">{c.schema_version}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
