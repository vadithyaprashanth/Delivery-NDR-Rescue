import { useState } from "react";
import { AlertTriangle, ChevronDown, ChevronUp, ShieldAlert } from "lucide-react";

export default function AnomalyBanner({ alerts = [], onSelectAwb }) {
  const [expanded, setExpanded] = useState(false);
  if (!alerts.length) return null;

  const highCount = alerts.filter((a) => a.severity === "high").length;

  return (
    <div className="bg-amber-50 dark:bg-amber-950/40 border border-amber-300 dark:border-amber-800/80 rounded-xl overflow-hidden">
      <button
        type="button"
        onClick={() => setExpanded((e) => !e)}
        className="w-full px-4 py-2.5 flex items-center justify-between gap-2 text-left hover:bg-amber-100/60 dark:hover:bg-amber-900/30 transition"
      >
        <div className="flex items-center gap-2 text-xs font-semibold text-amber-900 dark:text-amber-200">
          <ShieldAlert className="w-4 h-4 text-amber-600 dark:text-amber-400 shrink-0" />
          <span>
            Fraud & Courier-Misreport Radar: {alerts.length} alert{alerts.length === 1 ? "" : "s"}
            {highCount > 0 ? ` (${highCount} high severity)` : ""}
          </span>
        </div>
        {expanded ? (
          <ChevronUp className="w-4 h-4 text-amber-700 dark:text-amber-300" />
        ) : (
          <ChevronDown className="w-4 h-4 text-amber-700 dark:text-amber-300" />
        )}
      </button>

      {expanded && (
        <div className="px-4 pb-3 pt-1 grid grid-cols-1 md:grid-cols-2 gap-2 border-t border-amber-200 dark:border-amber-800/60">
          {alerts.map((a, idx) => (
            <div
              key={`${a.code}-${a.awb ?? idx}`}
              className={`rounded-lg p-2.5 text-xs border flex items-start justify-between gap-2 ${
                a.severity === "high"
                  ? "bg-rose-50 dark:bg-rose-950/50 border-rose-200 dark:border-rose-800"
                  : "bg-white dark:bg-slate-900 border-amber-200 dark:border-amber-800/60"
              }`}
            >
              <div className="space-y-0.5 min-w-0">
                <p className="font-semibold text-slate-900 dark:text-slate-100 flex items-center gap-1">
                  <AlertTriangle
                    className={`w-3.5 h-3.5 shrink-0 ${
                      a.severity === "high" ? "text-rose-500" : "text-amber-500"
                    }`}
                  />
                  {a.title}
                </p>
                <p className="text-[11px] text-slate-600 dark:text-slate-400">{a.detail}</p>
              </div>
              {a.awb && onSelectAwb && (
                <button
                  type="button"
                  onClick={() => onSelectAwb(a.awb)}
                  className="shrink-0 text-[10px] font-semibold px-2 py-1 rounded bg-slate-900 dark:bg-slate-700 text-white hover:bg-slate-700"
                >
                  Inspect
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
