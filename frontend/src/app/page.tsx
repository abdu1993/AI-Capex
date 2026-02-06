'use client';

import React, { useEffect, useState } from 'react';
import PulseOverview from '@/components/panels/PulseOverview';
import PowerWaterPanel from '@/components/panels/PowerWaterPanel';
import ComputeMarketPanel from '@/components/panels/ComputeMarketPanel';
import TokenEconomicsPanel from '@/components/panels/TokenEconomicsPanel';
import BandwidthPanel from '@/components/panels/BandwidthPanel';
import OpsPanel from '@/components/panels/OpsPanel';
import QuarterlyPanel from '@/components/panels/QuarterlyPanel';
import AlertsPanel from '@/components/panels/AlertsPanel';
import ConnectorStatusPanel from '@/components/panels/ConnectorStatusPanel';

const BASE_PATH = process.env.NEXT_PUBLIC_BASE_PATH || '';

async function loadJSON(file: string) {
  const res = await fetch(`${BASE_PATH}/data/${file}`);
  if (!res.ok) throw new Error(`Failed to load ${file}`);
  return res.json();
}

type TabId = 'overview' | 'power' | 'compute' | 'tokens' | 'bandwidth' | 'ops' | 'quarterly' | 'system';

const TABS: { id: TabId; label: string }[] = [
  { id: 'overview', label: 'Pulse Overview' },
  { id: 'power', label: 'Power & Water' },
  { id: 'compute', label: 'Compute Market' },
  { id: 'tokens', label: 'Token Economics' },
  { id: 'bandwidth', label: 'Bandwidth' },
  { id: 'ops', label: 'Ops & Buildout' },
  { id: 'quarterly', label: 'Quarterly' },
  { id: 'system', label: 'System' },
];

export default function Dashboard() {
  const [activeTab, setActiveTab] = useState<TabId>('overview');
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function loadAll() {
      try {
        const [
          currentScore,
          scoreHistory,
          power,
          gpuSpot,
          tokenPricing,
          bandwidth,
          labor,
          alerts,
          quarterlyFinancials,
          connectorStatus,
        ] = await Promise.all([
          loadJSON('current_score.json'),
          loadJSON('score_history.json'),
          loadJSON('power.json'),
          loadJSON('gpu_spot.json'),
          loadJSON('token_pricing.json'),
          loadJSON('bandwidth.json'),
          loadJSON('labor.json'),
          loadJSON('alerts.json'),
          loadJSON('quarterly_financials.json'),
          loadJSON('connector_status.json'),
        ]);

        setData({
          currentScore,
          scoreHistory,
          power,
          gpuSpot,
          tokenPricing,
          bandwidth,
          labor,
          alerts,
          quarterlyFinancials,
          connectorStatus,
        });
      } catch (err: any) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }
    loadAll();
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="w-8 h-8 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
          <p className="text-slate-400 text-sm">Loading dashboard data...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center dash-card max-w-md">
          <p className="text-red-400 text-lg mb-2">Failed to load data</p>
          <p className="text-slate-400 text-sm">{error}</p>
          <p className="text-slate-500 text-xs mt-4">
            Run <code className="bg-dash-bg px-2 py-0.5 rounded">python scripts/generate_demo_data.py</code> to generate demo data.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-dash-bg">
      {/* Header */}
      <header className="border-b border-dash-border bg-dash-card/80 backdrop-blur-sm sticky top-0 z-50">
        <div className="max-w-[1600px] mx-auto px-4 py-3">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-lg font-bold text-white">AI Capex Efficiency Dashboard</h1>
              <p className="text-xs text-slate-400">Hyperscaler utilization signals in near real-time</p>
            </div>
            <div className="flex items-center gap-3">
              <div className="flex items-center gap-1.5">
                <span className="w-2 h-2 rounded-full bg-green-400 animate-pulse" />
                <span className="text-xs text-slate-400">Demo Mode</span>
              </div>
              <div className="text-right">
                <div className="text-2xl font-bold" style={{
                  color: data.currentScore.score >= 70 ? '#22c55e' : data.currentScore.score >= 45 ? '#eab308' : '#ef4444'
                }}>
                  {data.currentScore.score.toFixed(1)}
                </div>
                <div className="text-[10px] text-slate-500 uppercase tracking-wider">Confidence</div>
              </div>
            </div>
          </div>

          {/* Tabs */}
          <nav className="flex gap-1 mt-3 -mb-px overflow-x-auto">
            {TABS.map(tab => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`px-3 py-2 text-xs font-medium whitespace-nowrap transition-colors ${
                  activeTab === tab.id ? 'tab-active' : 'tab-inactive'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </nav>
        </div>
      </header>

      {/* Content */}
      <main className="max-w-[1600px] mx-auto px-4 py-6 space-y-6">
        {activeTab === 'overview' && (
          <>
            <PulseOverview
              currentScore={data.currentScore}
              scoreHistory={data.scoreHistory}
            />
            <AlertsPanel alerts={data.alerts} />
          </>
        )}

        {activeTab === 'power' && (
          <PowerWaterPanel powerData={data.power} />
        )}

        {activeTab === 'compute' && (
          <ComputeMarketPanel gpuSpotData={data.gpuSpot} />
        )}

        {activeTab === 'tokens' && (
          <TokenEconomicsPanel tokenPricingData={data.tokenPricing} />
        )}

        {activeTab === 'bandwidth' && (
          <BandwidthPanel bandwidthData={data.bandwidth} />
        )}

        {activeTab === 'ops' && (
          <OpsPanel laborData={data.labor} />
        )}

        {activeTab === 'quarterly' && (
          <QuarterlyPanel financialsData={data.quarterlyFinancials} />
        )}

        {activeTab === 'system' && (
          <ConnectorStatusPanel connectors={data.connectorStatus} />
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-dash-border mt-12 py-4">
        <div className="max-w-[1600px] mx-auto px-4">
          <p className="text-xs text-slate-500 text-center">
            AI Capex Efficiency Dashboard — Data from EIA, Cloudflare Radar, public pricing APIs, and manual inputs.
            Score weights are adjustable. Not financial advice.
          </p>
        </div>
      </footer>
    </div>
  );
}
