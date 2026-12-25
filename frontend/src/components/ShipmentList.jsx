import { Flame, Search } from "lucide-react";

const STATUS_BADGES = {
  pending: "bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300",
  contacted: "bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300",
  awaiting_confirmation: "bg-amber-100 dark:bg-amber-950 text-amber-800 dark:text-amber-300",
  rescued: "bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300",
  rto_confirmed: "bg-rose-100 dark:bg-rose-950 text-rose-700 dark:text-rose-300",
  opted_out: "bg-zinc-200 dark:bg-zinc-800 text-zinc-700 dark:text-zinc-300",
  human_takeover: "bg-purple-100 dark:bg-purple-950 text-purple-700 dark:text-purple-300",
};

const RISK_STYLES = {
  high: "bg-rose-500/15 text-rose-600 dark:text-rose-300 border-rose-500/30",
  medium: "bg-amber-500/15 text-amber-700 dark:text-amber-300 border-amber-500/30",
  low: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/30",
};

export default function ShipmentList({
  shipments,
  selectedAwb,
  filters,
  onFilterChange,
  onSelect,
}) {
  return (
    <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl flex flex-col h-full overflow-hidden shadow-sm">
      <div className="p-3 border-b border-slate-200 dark:border-slate-800 space-y-2">
        <div className="relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-2.5 top-2.5" />
          <input
            type="text"
            placeholder="Search AWB, order, pincode..."
            value={filters.search}
            onChange={(e) => onFilterChange({ ...filters, search: e.target.value })}
            className="w-full pl-8 pr-3 py-1.5 text-sm border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100 placeholder:text-slate-400 rounded-lg focus:outline-none focus:ring-2 focus:ring-emerald-500"
          />
        </div>
        <div className="grid grid-cols-3 gap-1.5">
          <select
            value={filters.status}
            onChange={(e) => onFilterChange({ ...filters, status: e.target.value })}
            className="text-xs border border-slate-200 dark:border-slate-700 rounded-lg px-2 py-1.5 bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200"
          >
            <option value="all">All status</option>
            <option value="pending">Pending</option>
            <option value="contacted">Contacted</option>
            <option value="awaiting_confirmation">Confirming</option>
            <option value="rescued">Rescued</option>
            <option value="rto_confirmed">RTO</option>
            <option value="opted_out">Opted out</option>
            <option value="human_takeover">Takeover</option>
          </select>
          <select
            value={filters.reason}
            onChange={(e) => onFilterChange({ ...filters, reason: e.target.value })}
            className="text-xs border border-slate-200 dark:border-slate-700 rounded-lg px-2 py-1.5 bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200"
          >
            <option value="all">All reasons</option>
            <option value="unreachable">Unreachable</option>
            <option value="wrong_address">Wrong addr</option>
            <option value="not_ordered">Not ordered</option>
            <option value="refused">Refused</option>
          </select>
          <select
            value={filters.language}
            onChange={(e) => onFilterChange({ ...filters, language: e.target.value })}
            className="text-xs border border-slate-200 dark:border-slate-700 rounded-lg px-2 py-1.5 bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200"
          >
            <option value="all">All langs</option>
            <option value="en">English</option>
            <option value="hi">Hindi</option>
            <option value="hinglish">Hinglish</option>
            <option value="ta">Tamil</option>
          </select>
        </div>
        <div className="flex items-center justify-between text-[11px] text-slate-500 dark:text-slate-400">
          <span>Sort priority:</span>
          <select
            value={filters.sort || "risk"}
            onChange={(e) => onFilterChange({ ...filters, sort: e.target.value })}
            className="text-[11px] border border-slate-200 dark:border-slate-700 rounded px-1.5 py-0.5 bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200"
          >
            <option value="risk">RTO Risk Score</option>
            <option value="cod">Highest COD ₹</option>
            <option value="recent">Most Recent</option>
          </select>
        </div>
      </div>

      <div className="divide-y divide-slate-100 dark:divide-slate-800 overflow-y-auto flex-1">
        {shipments.length === 0 && (
          <p className="p-6 text-sm text-center text-slate-400">
            No NDR shipments match the current filters.
          </p>
        )}
        {shipments.map((s) => {
          const active = s.awb === selectedAwb;
          const risk = s.rto_risk;
          return (
            <button
              key={s.awb}
              onClick={() => onSelect(s)}
              className={`w-full text-left p-3 transition hover:bg-slate-50 dark:hover:bg-slate-800/70 ${
                active
                  ? "bg-emerald-50/70 dark:bg-emerald-950/50 border-l-4 border-emerald-500"
                  : ""
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-sm text-slate-900 dark:text-white">{s.awb}</span>
                <span
                  className={`text-[10px] font-semibold px-2 py-0.5 rounded-full ${
                    STATUS_BADGES[s.status] || "bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300"
                  }`}
                >
                  {s.status.replace("_", " ")}
                </span>
              </div>
              <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400 mt-1">
                <span>{s.failure_reason.replace("_", " ")} · ₹{s.cod_amount}</span>
                <span className="uppercase font-medium">{s.detected_language}</span>
              </div>
              <div className="flex items-center justify-between gap-1 mt-1.5">
                <span className="text-[11px] text-slate-400 truncate">
                  {s.brand_name || s.brand_id} {s.pincode ? `· ${s.pincode}` : ""}
                </span>
                {risk && (
                  <span
                    title={risk.reasons?.join(" • ")}
                    className={`shrink-0 inline-flex items-center gap-0.5 text-[10px] font-semibold px-1.5 py-0.5 rounded border ${
                      RISK_STYLES[risk.level] || RISK_STYLES.low
                    }`}
                  >
                    <Flame className="w-2.5 h-2.5" /> {risk.score}
                  </span>
                )}
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}
