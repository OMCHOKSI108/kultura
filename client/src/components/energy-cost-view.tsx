"use client";

import React, { useState, useEffect, useCallback } from "react";
import { Zap, DollarSign, Cpu, ArrowLeft, RefreshCw, Filter, ShieldCheck, Clock } from "lucide-react";

interface LedgerItem {
  id: string;
  request_id: string;
  user_id: string;
  api_key_id?: string;
  provider: string;
  model: string;
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  duration_ms: number;
  energy_j: number;
  idle_share_j: number;
  cost: number;
  tariff_snapshot: number;
  method: string;
  created_at: string;
}

interface OverheadPool {
  idle_energy_j: number;
  idle_kwh: number;
  idle_cost: number;
  currency: string;
  idle_power_w: number;
  tariff_per_kwh: number;
  method: string;
  is_calibrated: boolean;
}

interface ModelCostStat {
  model: string;
  provider: string;
  request_count: number;
  total_tokens: number;
  total_energy_j: number;
  total_cost: number;
  cost_per_1m_tokens: number;
  joules_per_token: number;
  currency: string;
}

export function EnergyCostView({ onClose }: { onClose: () => void }) {
  const [ledgerItems, setLedgerItems] = useState<LedgerItem[]>([]);
  const [overhead, setOverhead] = useState<OverheadPool | null>(null);
  const [modelStats, setModelStats] = useState<ModelCostStat[]>([]);
  const [summary, setSummary] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [modelFilter, setModelFilter] = useState("");
  const [providerFilter, setProviderFilter] = useState("");

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      // 1. Fetch Ledger entries
      const params = new URLSearchParams();
      if (modelFilter) params.set("model", modelFilter);
      if (providerFilter) params.set("provider", providerFilter);

      const [ledgerRes, overheadRes, modelsRes] = await Promise.all([
        fetch(`/api/ledger?${params.toString()}`, { credentials: "include" }),
        fetch("/api/ledger/overhead", { credentials: "include" }),
        fetch("/api/ledger/models/cost-per-1m", { credentials: "include" }),
      ]);

      if (ledgerRes.ok) {
        const data = await ledgerRes.json();
        setLedgerItems(data.items || []);
        setSummary(data.summary || null);
      }
      if (overheadRes.ok) {
        setOverhead(await overheadRes.json());
      }
      if (modelsRes.ok) {
        const mData = await modelsRes.json();
        setModelStats(mData.models || []);
      }
    } catch (err) {
      console.error("Failed loading energy ledger:", err);
    } finally {
      setLoading(false);
    }
  }, [modelFilter, providerFilter]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return (
    <div className="flex-1 flex flex-col h-full bg-[#111113] text-zinc-100 overflow-y-auto">
      {/* Header */}
      <div className="px-8 py-5 border-b border-zinc-800/80 flex items-center justify-between sticky top-0 bg-[#111113]/90 backdrop-blur-md z-10">
        <div className="flex items-center gap-3">
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-zinc-400 hover:text-zinc-100 hover:bg-zinc-800/60 transition-colors"
            title="Back to Chat"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <h1 className="text-xl font-bold flex items-center gap-2">
              <Zap className="w-5 h-5 text-amber-400 fill-amber-400/20" /> Energy & GPU Cost Ledger
            </h1>
            <p className="text-xs text-zinc-400 mt-0.5">
              High-frequency NVML (~10 Hz) power sampling, trapezoidal integration & electricity accounting
            </p>
          </div>
        </div>

        <button
          onClick={fetchData}
          disabled={loading}
          className="flex items-center gap-2 px-3.5 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700/80 text-xs font-medium text-zinc-200 transition-colors border border-zinc-700/60"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} /> Refresh
        </button>
      </div>

      <div className="px-8 py-6 space-y-6 max-w-7xl w-full mx-auto">
        {/* KPI Summary Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="p-4 rounded-xl bg-zinc-900/70 border border-zinc-800/80">
            <span className="text-[11px] font-mono text-zinc-400 uppercase tracking-wider flex items-center gap-1.5">
              <Zap className="w-3.5 h-3.5 text-amber-400" /> Attributed Energy
            </span>
            <div className="text-2xl font-bold text-zinc-100 mt-2">
              {summary ? `${summary.total_energy_j.toLocaleString()} J` : "0 J"}
            </div>
            <p className="text-[11px] text-zinc-500 mt-1">
              Active inference energy (P - P_idle)
            </p>
          </div>

          <div className="p-4 rounded-xl bg-zinc-900/70 border border-zinc-800/80">
            <span className="text-[11px] font-mono text-zinc-400 uppercase tracking-wider flex items-center gap-1.5">
              <DollarSign className="w-3.5 h-3.5 text-emerald-400" /> Inference Electricity Cost
            </span>
            <div className="text-2xl font-bold text-emerald-400 mt-2">
              ${summary ? summary.total_cost.toFixed(6) : "0.000000"}
            </div>
            <p className="text-[11px] text-zinc-500 mt-1">
              Tariff: ${overhead?.tariff_per_kwh ?? 0.15}/kWh
            </p>
          </div>

          <div className="p-4 rounded-xl bg-zinc-900/70 border border-zinc-800/80">
            <span className="text-[11px] font-mono text-zinc-400 uppercase tracking-wider flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5 text-indigo-400" /> Idle Overhead Pool
            </span>
            <div className="text-2xl font-bold text-indigo-300 mt-2">
              {overhead ? `${overhead.idle_energy_j.toLocaleString()} J` : "0 J"}
            </div>
            <p className="text-[11px] text-zinc-500 mt-1">
              P_idle: {overhead?.idle_power_w ?? 25.0} W · ${overhead ? overhead.idle_cost.toFixed(4) : "0.0000"} idle cost
            </p>
          </div>

          <div className="p-4 rounded-xl bg-zinc-900/70 border border-zinc-800/80">
            <span className="text-[11px] font-mono text-zinc-400 uppercase tracking-wider flex items-center gap-1.5">
              <Cpu className="w-3.5 h-3.5 text-pink-400" /> Sensor Verification
            </span>
            <div className="mt-2">
              <span
                className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold ${
                  overhead?.method === "measured"
                    ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/30"
                    : "bg-amber-500/10 text-amber-400 border border-amber-500/30"
                }`}
              >
                <ShieldCheck className="w-3.5 h-3.5" />
                {overhead?.method === "measured" ? "MEASURED (NVML)" : "ESTIMATED (TDP Model)"}
              </span>
            </div>
            <p className="text-[11px] text-zinc-500 mt-2">
              {summary?.measured_count ?? 0} measured · {summary?.estimated_count ?? 0} estimated requests
            </p>
          </div>
        </div>

        {/* Cost per 1M Tokens per Model */}
        {modelStats.length > 0 && (
          <div className="p-5 rounded-xl bg-zinc-900/50 border border-zinc-800/80">
            <h2 className="text-sm font-semibold text-zinc-200 mb-3 flex items-center gap-2">
              <DollarSign className="w-4 h-4 text-emerald-400" /> Measured Cost per 1M Tokens per Model
            </h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs font-mono">
                <thead>
                  <tr className="border-b border-zinc-800 text-zinc-400">
                    <th className="pb-2.5 font-medium">Model</th>
                    <th className="pb-2.5 font-medium">Provider</th>
                    <th className="pb-2.5 font-medium text-right">Requests</th>
                    <th className="pb-2.5 font-medium text-right">Tokens</th>
                    <th className="pb-2.5 font-medium text-right">Energy (J)</th>
                    <th className="pb-2.5 font-medium text-right">Cost ($)</th>
                    <th className="pb-2.5 font-medium text-right">Cost / 1M Tokens</th>
                    <th className="pb-2.5 font-medium text-right">Joules / Token</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-800/50">
                  {modelStats.map((ms) => (
                    <tr key={`${ms.provider}-${ms.model}`} className="hover:bg-zinc-800/20">
                      <td className="py-2.5 font-semibold text-zinc-100">{ms.model}</td>
                      <td className="py-2.5 text-zinc-400">{ms.provider}</td>
                      <td className="py-2.5 text-right text-zinc-300">{ms.request_count}</td>
                      <td className="py-2.5 text-right text-zinc-300">{ms.total_tokens.toLocaleString()}</td>
                      <td className="py-2.5 text-right text-amber-400 font-semibold">{ms.total_energy_j.toLocaleString()} J</td>
                      <td className="py-2.5 text-right text-emerald-400">${ms.total_cost.toFixed(6)}</td>
                      <td className="py-2.5 text-right text-indigo-300 font-bold">${ms.cost_per_1m_tokens.toFixed(4)}</td>
                      <td className="py-2.5 text-right text-zinc-400">{ms.joules_per_token.toFixed(3)} J/tok</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Ledger Table */}
        <div className="p-5 rounded-xl bg-zinc-900/50 border border-zinc-800/80">
          <div className="flex flex-wrap items-center justify-between gap-4 mb-4">
            <h2 className="text-sm font-semibold text-zinc-200 flex items-center gap-2">
              <Filter className="w-4 h-4 text-zinc-400" /> Historical Request Ledger
            </h2>

            <div className="flex items-center gap-2">
              <input
                type="text"
                placeholder="Filter by model..."
                value={modelFilter}
                onChange={(e) => setModelFilter(e.target.value)}
                className="px-2.5 py-1 text-xs rounded-lg bg-zinc-950 border border-zinc-800 text-zinc-200 focus:outline-none focus:border-zinc-600"
              />
              <input
                type="text"
                placeholder="Filter by provider..."
                value={providerFilter}
                onChange={(e) => setProviderFilter(e.target.value)}
                className="px-2.5 py-1 text-xs rounded-lg bg-zinc-950 border border-zinc-800 text-zinc-200 focus:outline-none focus:border-zinc-600"
              />
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs font-mono">
              <thead>
                <tr className="border-b border-zinc-800 text-zinc-400">
                  <th className="pb-2.5 font-medium">Request ID</th>
                  <th className="pb-2.5 font-medium">Model</th>
                  <th className="pb-2.5 font-medium">Provider</th>
                  <th className="pb-2.5 font-medium text-right">Tokens</th>
                  <th className="pb-2.5 font-medium text-right">Duration</th>
                  <th className="pb-2.5 font-medium text-right">Energy</th>
                  <th className="pb-2.5 font-medium text-right">Cost</th>
                  <th className="pb-2.5 font-medium text-center">Method</th>
                  <th className="pb-2.5 font-medium text-right">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-800/50">
                {ledgerItems.length === 0 ? (
                  <tr>
                    <td colSpan={9} className="py-8 text-center text-zinc-500">
                      No ledger entries recorded yet. Complete a chat inference to generate records.
                    </td>
                  </tr>
                ) : (
                  ledgerItems.map((item) => (
                    <tr key={item.id} className="hover:bg-zinc-800/20">
                      <td className="py-2.5 text-zinc-400">{item.request_id}</td>
                      <td className="py-2.5 font-semibold text-zinc-200">{item.model}</td>
                      <td className="py-2.5 text-zinc-400">{item.provider}</td>
                      <td className="py-2.5 text-right text-zinc-300">{item.total_tokens}</td>
                      <td className="py-2.5 text-right text-zinc-400">{(item.duration_ms / 1000).toFixed(2)}s</td>
                      <td className="py-2.5 text-right text-amber-400 font-semibold">{item.energy_j.toFixed(2)} J</td>
                      <td className="py-2.5 text-right text-emerald-400">${item.cost < 0.0001 ? item.cost.toFixed(6) : item.cost.toFixed(4)}</td>
                      <td className="py-2.5 text-center">
                        <span
                          className={`px-1.5 py-0.5 rounded text-[9px] font-bold ${
                            item.method === "measured"
                              ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/30"
                              : "bg-amber-500/10 text-amber-400 border border-amber-500/30"
                          }`}
                        >
                          {item.method.toUpperCase()}
                        </span>
                      </td>
                      <td className="py-2.5 text-right text-zinc-500">
                        {item.created_at ? new Date(item.created_at).toLocaleTimeString() : "-"}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
