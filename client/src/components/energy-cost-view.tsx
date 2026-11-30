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

interface EconomicsCurvePoint {
  utilization_pct: number;
  local_cost_per_1m: number;
  cloud_cost_per_1m: number;
}

interface EconomicsData {
  curve: EconomicsCurvePoint[];
  break_even_utilization_pct: number | null;
  fixed_hourly_cost_usd: number;
  active_cost_per_1m_usd: number;
  cloud_price_per_1m: number;
  cloud_reference_model: string;
  currency: string;
  current_utilization_pct: number;
  measured_cost_per_1m: number | null;
  measured_tokens_per_sec: number;
  total_tokens: number;
  method: string;
}

export function EnergyCostView({ onClose }: { onClose: () => void }) {
  const [ledgerItems, setLedgerItems] = useState<LedgerItem[]>([]);
  const [overhead, setOverhead] = useState<OverheadPool | null>(null);
  const [modelStats, setModelStats] = useState<ModelCostStat[]>([]);
  const [economics, setEconomics] = useState<EconomicsData | null>(null);
  const [cloudPriceInput, setCloudPriceInput] = useState<string>("5.00");
  const [summary, setSummary] = useState<Record<string, number> | null>(null);
  const [loading, setLoading] = useState(true);
  const [modelFilter, setModelFilter] = useState("");
  const [providerFilter, setProviderFilter] = useState("");

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (modelFilter) params.set("model", modelFilter);
      if (providerFilter) params.set("provider", providerFilter);

      const parsedCloud = parseFloat(cloudPriceInput);
      const econUrl =
        !Number.isNaN(parsedCloud) && parsedCloud > 0
          ? `/api/ledger/economics?cloud_price_per_1m=${parsedCloud}`
          : "/api/ledger/economics";

      const [ledgerRes, overheadRes, modelsRes, econRes] = await Promise.all([
        fetch(`/api/ledger?${params.toString()}`, { credentials: "include" }),
        fetch("/api/ledger/overhead", { credentials: "include" }),
        fetch("/api/ledger/models/cost-per-1m", { credentials: "include" }),
        fetch(econUrl, { credentials: "include" }),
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
      if (econRes.ok) {
        setEconomics(await econRes.json());
      }
    } catch (err) {
      console.error("Failed loading energy ledger:", err);
    } finally {
      setLoading(false);
    }
  }, [modelFilter, providerFilter, cloudPriceInput]);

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

        {/* Phase 2: Admin Economics — Cost per 1M Tokens vs. Utilization % */}
        {economics && economics.curve.length > 0 && (() => {
          const W = 680;
          const H = 220;
          const PAD_L = 54;
          const PAD_R = 20;
          const PAD_T = 20;
          const PAD_B = 34;
          const plotW = W - PAD_L - PAD_R;
          const plotH = H - PAD_T - PAD_B;
          const maxCost = Math.max(
            economics.cloud_price_per_1m * 1.4,
            ...economics.curve.map((p) => p.local_cost_per_1m)
          );
          const xForPct = (pct: number) => PAD_L + (Math.min(100, Math.max(0, pct)) / 100) * plotW;
          const yForCost = (cost: number) =>
            PAD_T + plotH - (Math.min(maxCost, Math.max(0, cost)) / maxCost) * plotH;

          const polyPoints = economics.curve
            .map((p) => `${xForPct(p.utilization_pct).toFixed(1)},${yForCost(p.local_cost_per_1m).toFixed(1)}`)
            .join(" ");
          const cloudY = yForCost(economics.cloud_price_per_1m);
          const uStar = economics.break_even_utilization_pct;
          const curPct = Math.max(5, economics.current_utilization_pct);
          const curPoint =
            economics.curve.reduce((prev, curr) =>
              Math.abs(curr.utilization_pct - curPct) < Math.abs(prev.utilization_pct - curPct) ? curr : prev
            ) || economics.curve[0];
          const youX = xForPct(economics.current_utilization_pct);
          const youY = yForCost(
            economics.measured_cost_per_1m !== null ? economics.measured_cost_per_1m : curPoint.local_cost_per_1m
          );

          return (
            <div className="p-5 rounded-xl bg-zinc-900/50 border border-zinc-800/80 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="text-sm font-semibold text-zinc-200 flex items-center gap-2">
                    <Cpu className="w-4 h-4 text-pink-400" />
                    Economics: Cost per 1M Tokens vs. Utilization %
                  </h2>
                  <p className="text-[11px] text-zinc-400 mt-0.5">
                    Local GPU (${economics.fixed_hourly_cost_usd.toFixed(4)}/hr fixed + active electricity) vs.{" "}
                    <span className="text-zinc-200">{economics.cloud_reference_model}</span>
                  </p>
                </div>

                <div className="flex items-center gap-2 text-xs">
                  <label className="text-zinc-400">Cloud $/1M:</label>
                  <input
                    type="number"
                    step="0.25"
                    min="0.1"
                    value={cloudPriceInput}
                    onChange={(e) => setCloudPriceInput(e.target.value)}
                    className="w-20 px-2 py-1 rounded-lg bg-zinc-950 border border-zinc-800 text-zinc-100 font-mono text-xs"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs font-mono">
                <div className="p-2.5 rounded-lg bg-zinc-950/80 border border-zinc-800">
                  <div className="text-zinc-500 text-[10px]">BREAK-EVEN u*</div>
                  <div className="text-emerald-400 font-bold mt-0.5">
                    {uStar !== null ? `${uStar}% util` : "Always cheaper"}
                  </div>
                </div>
                <div className="p-2.5 rounded-lg bg-zinc-950/80 border border-zinc-800">
                  <div className="text-zinc-500 text-[10px]">YOUR UTILIZATION</div>
                  <div className="text-pink-400 font-bold mt-0.5">{economics.current_utilization_pct}%</div>
                </div>
                <div className="p-2.5 rounded-lg bg-zinc-950/80 border border-zinc-800">
                  <div className="text-zinc-500 text-[10px]">MEASURED / 1M TOK</div>
                  <div className="text-indigo-300 font-bold mt-0.5">
                    {economics.measured_cost_per_1m !== null ? `$${economics.measured_cost_per_1m.toFixed(4)}` : "N/A"}
                  </div>
                </div>
                <div className="p-2.5 rounded-lg bg-zinc-950/80 border border-zinc-800">
                  <div className="text-zinc-500 text-[10px]">ACTIVE SPEED</div>
                  <div className="text-zinc-200 font-bold mt-0.5">{economics.measured_tokens_per_sec} tok/s</div>
                </div>
              </div>

              <div className="w-full overflow-x-auto">
                <svg viewBox={`0 0 ${W} ${H}`} className="w-full max-w-3xl h-auto font-mono">
                  {/* Axes */}
                  <line x1={PAD_L} y1={PAD_T} x2={PAD_L} y2={H - PAD_B} stroke="#3f3f46" strokeWidth="1" />
                  <line x1={PAD_L} y1={H - PAD_B} x2={W - PAD_R} y2={H - PAD_B} stroke="#3f3f46" strokeWidth="1" />

                  {/* Y labels */}
                  <text x={PAD_L - 6} y={PAD_T + 8} textAnchor="end" fill="#71717a" fontSize="10">
                    ${maxCost.toFixed(2)}
                  </text>
                  <text x={PAD_L - 6} y={H - PAD_B} textAnchor="end" fill="#71717a" fontSize="10">
                    $0.00
                  </text>

                  {/* Cloud reference dashed line */}
                  <line
                    x1={PAD_L}
                    y1={cloudY}
                    x2={W - PAD_R}
                    y2={cloudY}
                    stroke="#f59e0b"
                    strokeWidth="1.5"
                    strokeDasharray="6 4"
                  />
                  <text x={W - PAD_R - 4} y={cloudY - 6} textAnchor="end" fill="#fbbf24" fontSize="10">
                    Cloud (${economics.cloud_price_per_1m.toFixed(2)}/1M)
                  </text>

                  {/* Break-even u* vertical marker */}
                  {uStar !== null && (
                    <>
                      <line
                        x1={xForPct(uStar)}
                        y1={PAD_T}
                        x2={xForPct(uStar)}
                        y2={H - PAD_B}
                        stroke="#10b981"
                        strokeWidth="1.2"
                        strokeDasharray="4 3"
                      />
                      <text x={xForPct(uStar) + 4} y={H - PAD_B + 14} fill="#34d399" fontSize="10">
                        u* {uStar}%
                      </text>
                    </>
                  )}

                  {/* Local Cost Curve */}
                  <polyline fill="none" stroke="#818cf8" strokeWidth="2.5" points={polyPoints} />

                  {/* You Are Here Marker */}
                  <circle cx={youX} cy={youY} r="5" fill="#ec4899" stroke="#ffffff" strokeWidth="1.5" />
                  <text x={Math.min(W - 95, youX + 8)} y={Math.max(PAD_T + 12, youY - 6)} fill="#f472b6" fontSize="10">
                    ● you are here ({economics.current_utilization_pct}%)
                  </text>

                  {/* X axis labels */}
                  <text x={PAD_L} y={H - 8} fill="#71717a" fontSize="10">0%</text>
                  <text x={xForPct(50)} y={H - 8} textAnchor="middle" fill="#71717a" fontSize="10">50% utilization</text>
                  <text x={W - PAD_R} y={H - 8} textAnchor="end" fill="#71717a" fontSize="10">100%</text>
                </svg>
              </div>
            </div>
          );
        })()}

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
