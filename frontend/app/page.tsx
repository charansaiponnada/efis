"use client";
import { useEffect, useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import {
  ShieldAlert, TrendingUp, Clock, AlertTriangle,
  RefreshCw, Filter, ArrowUpDown, Search
} from "lucide-react";
import {
  api, TransactionListItem, DashboardStats,
  severityBadge, statusBadge, riskColor, formatAmount, formatDate,
} from "@/lib/api";
import { clsx } from "clsx";
import {
  AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer
} from "recharts";

const FILTERS = [
  { label: "All", value: "" },
  { label: "High Risk", value: "flagged=true&risk_min=0.75" },
  { label: "Medium Risk", value: "risk_min=0.5&risk_max=0.74" },
  { label: "Pending", value: "status=pending" },
  { label: "False Positives", value: "status=false_positive" },
];

export default function Dashboard() {
  const router = useRouter();
  const [transactions, setTransactions] = useState<TransactionListItem[]>([]);
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState("");
  const [search, setSearch] = useState("");
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async (showRefresh = false) => {
    if (showRefresh) setRefreshing(true);
    try {
      const params: Record<string, any> = { limit: 50 };
      if (filter) {
        filter.split("&").forEach((p) => {
          const [k, v] = p.split("=");
          params[k] = v;
        });
      }
      const [txData, statsData] = await Promise.all([
        api.getTransactions(params),
        api.getStats(),
      ]);
      setTransactions(txData.items || []);
      setStats(statsData);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [filter]);

  useEffect(() => { load(); }, [load]);

  const filtered = search
    ? transactions.filter(
        (t) =>
          t.transaction_id.includes(search) ||
          t.user_id.includes(search) ||
          t.merchant_category.toLowerCase().includes(search.toLowerCase())
      )
    : transactions;

  // Mock sparkline data
  const sparkData = Array.from({ length: 12 }, (_, i) => ({
    h: `${i * 2}:00`,
    v: Math.floor(Math.random() * 40 + 10),
  }));

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold text-white">Fraud Intelligence Dashboard</h1>
          <p className="text-sm text-slate-500 mt-0.5">Real-time transaction monitoring & AI-powered investigation</p>
        </div>
        <button
          onClick={() => load(true)}
          className={clsx("btn-secondary flex items-center gap-2", refreshing && "opacity-70")}
        >
          <RefreshCw size={14} className={refreshing ? "animate-spin" : ""} />
          Refresh
        </button>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          icon={<ShieldAlert size={18} className="text-red-400" />}
          label="Flagged Today"
          value={stats?.total_flagged_today ?? "—"}
          sub="transactions"
          color="red"
        />
        <StatCard
          icon={<TrendingUp size={18} className="text-orange-400" />}
          label="Avg Risk Score"
          value={stats ? (stats.avg_risk_score * 100).toFixed(0) + "%" : "—"}
          sub="flagged transactions"
          color="orange"
        />
        <StatCard
          icon={<AlertTriangle size={18} className="text-amber-400" />}
          label="False Positive Rate"
          value={stats ? stats.false_positive_rate + "%" : "—"}
          sub="of reviewed"
          color="amber"
        />
        <StatCard
          icon={<Clock size={18} className="text-indigo-400" />}
          label="Pending Review"
          value={stats?.pending_review ?? "—"}
          sub="awaiting action"
          color="indigo"
        />
      </div>

      {/* Sparkline */}
      <div className="card p-4">
        <p className="text-xs font-medium text-slate-400 mb-3 uppercase tracking-wider">Flagged Transactions — Last 24h</p>
        <ResponsiveContainer width="100%" height={80}>
          <AreaChart data={sparkData}>
            <defs>
              <linearGradient id="grad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#6366f1" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
              </linearGradient>
            </defs>
            <XAxis dataKey="h" tick={{ fontSize: 10, fill: "#64748b" }} axisLine={false} tickLine={false} />
            <YAxis hide />
            <Tooltip
              contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 8, fontSize: 12 }}
              labelStyle={{ color: "#94a3b8" }}
              itemStyle={{ color: "#818cf8" }}
            />
            <Area type="monotone" dataKey="v" stroke="#6366f1" strokeWidth={2} fill="url(#grad)" />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      {/* Filters + Search */}
      <div className="flex flex-col sm:flex-row gap-3 items-start sm:items-center justify-between">
        <div className="flex gap-2 flex-wrap">
          {FILTERS.map((f) => (
            <button
              key={f.value}
              onClick={() => setFilter(f.value)}
              className={clsx(
                "text-xs px-3 py-1.5 rounded-lg border transition-colors",
                filter === f.value
                  ? "bg-indigo-600/20 border-indigo-500/40 text-indigo-400"
                  : "border-slate-800 text-slate-400 hover:text-slate-200 hover:border-slate-700"
              )}
            >
              {f.label}
            </button>
          ))}
        </div>
        <div className="relative">
          <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search ID, user, merchant..."
            className="bg-slate-900 border border-slate-800 text-sm text-slate-200 placeholder-slate-600 rounded-lg pl-9 pr-4 py-2 w-64 focus:outline-none focus:border-indigo-500"
          />
        </div>
      </div>

      {/* Transaction Table */}
      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-800">
                {["Transaction ID", "User", "Amount", "Merchant", "Location", "Risk Score", "Severity", "Status", "Time"].map((h) => (
                  <th key={h} className="text-left text-xs font-medium text-slate-500 uppercase tracking-wider px-4 py-3 whitespace-nowrap">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {loading ? (
                Array.from({ length: 8 }).map((_, i) => (
                  <tr key={i} className="border-b border-slate-800/50">
                    {Array.from({ length: 9 }).map((_, j) => (
                      <td key={j} className="px-4 py-3">
                        <div className="h-4 bg-slate-800 rounded animate-pulse w-20" />
                      </td>
                    ))}
                  </tr>
                ))
              ) : filtered.length === 0 ? (
                <tr>
                  <td colSpan={9} className="px-4 py-12 text-center text-slate-500">
                    No transactions found
                  </td>
                </tr>
              ) : (
                filtered.map((tx) => (
                  <tr
                    key={tx.transaction_id}
                    onClick={() => router.push(`/transaction/${tx.transaction_id}`)}
                    className="border-b border-slate-800/50 hover:bg-slate-800/40 cursor-pointer transition-colors group"
                  >
                    <td className="px-4 py-3">
                      <span className="font-mono text-xs text-indigo-400 group-hover:text-indigo-300">
                        {tx.transaction_id.slice(0, 12)}…
                      </span>
                    </td>
                    <td className="px-4 py-3 text-slate-400 font-mono text-xs">{tx.user_id.slice(0, 8)}</td>
                    <td className="px-4 py-3 text-white font-medium">{formatAmount(tx.amount, tx.currency)}</td>
                    <td className="px-4 py-3 text-slate-300 capitalize">{tx.merchant_category.replace(/_/g, " ")}</td>
                    <td className="px-4 py-3 text-slate-400">{tx.location}</td>
                    <td className="px-4 py-3">
                      {tx.risk_score != null ? (
                        <span className={clsx("font-mono font-semibold", riskColor(tx.risk_score))}>
                          {(tx.risk_score * 100).toFixed(0)}%
                        </span>
                      ) : <span className="text-slate-600">—</span>}
                    </td>
                    <td className="px-4 py-3">
                      {tx.risk_severity ? (
                        <span className={severityBadge(tx.risk_severity)}>{tx.risk_severity}</span>
                      ) : <span className="text-slate-600">—</span>}
                    </td>
                    <td className="px-4 py-3">
                      <span className={statusBadge(tx.status)}>{tx.status.replace(/_/g, " ")}</span>
                    </td>
                    <td className="px-4 py-3 text-slate-500 text-xs whitespace-nowrap">{formatDate(tx.created_at)}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

function StatCard({ icon, label, value, sub, color }: {
  icon: React.ReactNode;
  label: string;
  value: string | number;
  sub: string;
  color: string;
}) {
  const bg: Record<string, string> = {
    red: "bg-red-500/5 border-red-500/10",
    orange: "bg-orange-500/5 border-orange-500/10",
    amber: "bg-amber-500/5 border-amber-500/10",
    indigo: "bg-indigo-500/5 border-indigo-500/10",
  };
  return (
    <div className={clsx("card p-4 border", bg[color])}>
      <div className="flex items-center justify-between mb-3">
        <span className="text-xs font-medium text-slate-500 uppercase tracking-wider">{label}</span>
        {icon}
      </div>
      <p className="text-2xl font-bold text-white">{value}</p>
      <p className="text-xs text-slate-500 mt-1">{sub}</p>
    </div>
  );
}
