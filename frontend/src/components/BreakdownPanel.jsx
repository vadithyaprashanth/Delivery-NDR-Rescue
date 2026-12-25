function MiniBarChart({ title, data, colorClass }) {
  const entries = Object.entries(data || {}).sort((a, b) => b[1] - a[1]);
  const max = Math.max(1, ...entries.map(([, v]) => v));

  return (
    <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-3.5 shadow-sm">
      <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400 mb-2.5">
        {title}
      </h3>
      {entries.length === 0 ? (
        <p className="text-xs text-slate-400">No data yet.</p>
      ) : (
        <div className="space-y-2">
          {entries.map(([key, count]) => (
            <div key={key} className="space-y-0.5">
              <div className="flex justify-between text-xs">
                <span className="text-slate-700 dark:text-slate-300 capitalize">
                  {key.replaceAll("_", " ")}
                </span>
                <span className="font-semibold text-slate-900 dark:text-white">{count}</span>
              </div>
              <div className="h-1.5 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                <div
                  className={`h-full rounded-full ${colorClass} transition-all duration-300`}
                  style={{ width: `${(count / max) * 100}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function BreakdownPanel({ metrics }) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
      <MiniBarChart
        title="NDR Volume by Failure Reason"
        data={metrics?.by_reason}
        colorClass="bg-emerald-500"
      />
      <MiniBarChart
        title="Conversations by Detected Language"
        data={metrics?.by_language}
        colorClass="bg-sky-500"
      />
    </div>
  );
}
