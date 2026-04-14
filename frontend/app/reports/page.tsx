"use client";
import { useEffect, useState } from "react";
import { FileText, Download, Loader2, ExternalLink } from "lucide-react";
import { api, TransactionListItem, severityBadge, formatAmount, formatDate, riskColor } from "@/lib/api";
import { useRouter } from "next/navigation";
import { clsx } from "clsx";

export default function ReportsPage() {
  const router = useRouter();
  const [transactions, setTransactions] = useState<TransactionListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState<string>("");
  const [toast, setToast] = useState("");

  useEffect(() => {
    api.getTransactions({ flagged: true, limit: 30 })
      .then((d) => setTransactions(d.items || []))
      .finally(() => setLoading(false));
  }, []);

  const showToast = (msg: string) => {
    setToast(msg); setTimeout(() => setToast(""), 3000);
  };

  const exportPDF = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setExporting(id);
    try {
      const blob = await api.exportPDF(id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `EFIS-${id.slice(0, 8)}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
      showToast("PDF exported successfully");
    } catch {
      showToast("Export failed — try again");
    } finally {
      setExporting("");
    }
  };

  return (
    <div className="p-6 space-y-6">
      {toast && (
        <div className="fixed top-4 right-4 bg-slate-800 border border-slate-700 text-slate-200 text-sm px-4 py-3 rounded-xl shadow-xl z-50">
          {toast}
        </div>
      )}

      <div>
        <h1 className="text-xl font-semibold text-white">Compliance Reports</h1>
        <p className="text-sm text-slate-500 mt-0.5">Export audit-ready PDF reports for flagged transactions</p>
      </div>

      <div className="card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-800 flex items-center gap-2">
          <FileText size={16} className="text-indigo-400" />
          <p className="text-sm font-medium text-slate-200">Flagged Transactions</p>
          <span className="ml-auto text-xs text-slate-500">{transactions.length} records</span>
        </div>

        <div className="divide-y divide-slate-800">
          {loading ? (
            Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="px-5 py-4 flex items-center gap-4">
                <div className="h-4 w-48 bg-slate-800 rounded animate-pulse" />
                <div className="h-4 w-24 bg-slate-800 rounded animate-pulse ml-auto" />
              </div>
            ))
          ) : transactions.length === 0 ? (
            <div className="px-5 py-10 text-center text-slate-500 text-sm">No flagged transactions</div>
          ) : (
            transactions.map((tx) => (
              <div
                key={tx.transaction_id}
                onClick={() => router.push(`/transaction/${tx.transaction_id}`)}
                className="px-5 py-4 flex items-center gap-4 hover:bg-slate-800/40 cursor-pointer transition-colors group"
              >
                <div className="w-8 h-8 rounded-lg bg-indigo-600/10 border border-indigo-500/20 flex items-center justify-center flex-shrink-0">
                  <FileText size={14} className="text-indigo-400" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <p className="text-sm font-mono text-indigo-400 truncate">
                      EFIS-{tx.transaction_id.slice(0, 8).toUpperCase()}
                    </p>
                    {tx.risk_severity && <span className={severityBadge(tx.risk_severity)}>{tx.risk_severity}</span>}
                  </div>
                  <p className="text-xs text-slate-500 mt-0.5">
                    {formatAmount(tx.amount, tx.currency)} · {tx.merchant_category.replace(/_/g, " ")} · {formatDate(tx.created_at)}
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span className={clsx("text-sm font-bold font-mono", riskColor(tx.risk_score ?? 0))}>
                    {((tx.risk_score ?? 0) * 100).toFixed(0)}%
                  </span>
                  <button
                    onClick={(e) => exportPDF(tx.transaction_id, e)}
                    disabled={!!exporting}
                    className="btn-secondary flex items-center gap-1.5 py-1.5 text-xs"
                  >
                    {exporting === tx.transaction_id
                      ? <Loader2 size={12} className="animate-spin" />
                      : <Download size={12} />}
                    Export PDF
                  </button>
                  <ExternalLink size={14} className="text-slate-600 group-hover:text-slate-400 transition-colors" />
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
