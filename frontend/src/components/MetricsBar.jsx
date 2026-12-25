import { CheckCircle2, Clock, MessageSquare, TrendingUp } from "lucide-react";

export default function MetricsBar({ metrics }) {
  const cards = [
    {
      label: "Contacted",
      value: metrics?.contacted ?? 0,
      sub: `of ${metrics?.total_shipments ?? 0} NDRs`,
      icon: MessageSquare,
      accent: "text-blue-600 dark:text-blue-300 bg-blue-50 dark:bg-blue-950/70",
    },
    {
      label: "Resolved",
      value: metrics?.resolved ?? 0,
      sub: `${metrics?.rto_confirmed ?? 0} RTO · ${metrics?.opted_out ?? 0} opt-out`,
      icon: CheckCircle2,
      accent: "text-emerald-600 dark:text-emerald-300 bg-emerald-50 dark:bg-emerald-950/70",
    },
    {
      label: "Rescued %",
      value: `${metrics?.rescued_pct ?? 0}%`,
      sub: `Est. ₹${(metrics?.estimated_rto_saved_inr ?? 0).toLocaleString()} RTO saved`,
      icon: TrendingUp,
      accent: "text-teal-600 dark:text-teal-300 bg-teal-50 dark:bg-teal-950/70",
    },
    {
      label: "Avg Time to Resolve",
      value: `${metrics?.avg_ttr_minutes ?? 0}m`,
      sub: `${metrics?.human_takeover ?? 0} in human takeover`,
      icon: Clock,
      accent: "text-amber-600 dark:text-amber-300 bg-amber-50 dark:bg-amber-950/70",
    },
  ];

  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
      {cards.map((c) => {
        const Icon = c.icon;
        return (
          <div
            key={c.label}
            className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-4 flex items-center justify-between shadow-sm"
          >
            <div>
              <p className="text-xs font-medium text-slate-500 dark:text-slate-400 uppercase tracking-wide">
                {c.label}
              </p>
              <p className="text-2xl font-bold text-slate-900 dark:text-white mt-1">{c.value}</p>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">{c.sub}</p>
            </div>
            <div className={`p-2.5 rounded-lg ${c.accent}`}>
              <Icon className="w-5 h-5" />
            </div>
          </div>
        );
      })}
    </div>
  );
}
