import {
  AlertTriangle,
  CheckCircle2,
  Download,
  MessageSquare,
  RotateCw,
  Shield,
  Truck,
  UserCheck,
} from "lucide-react";

const EVENT_ICON = {
  ndr_received: Truck,
  message_sent: MessageSquare,
  customer_reply: MessageSquare,
  pii_masked: Shield,
  guardrail_blocked: AlertTriangle,
  opt_out: Shield,
  tms_writeback_succeeded: CheckCircle2,
  tms_writeback_failed: AlertTriangle,
  human_takeover_enabled: UserCheck,
  human_takeover_disabled: UserCheck,
};

export default function TimelinePanel({ awb, events, onReplayWriteback, replayBusy = false }) {
  const handleExport = () => {
    if (!awb || events.length === 0) return;
    const blob = new Blob([JSON.stringify({ awb, exported_at: new Date().toISOString(), events }, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `audit-${awb}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl flex flex-col h-full overflow-hidden shadow-sm">
      <div className="px-3.5 py-3 border-b border-slate-200 dark:border-slate-800 space-y-2">
        <div className="flex items-center justify-between gap-2">
          <h3 className="text-sm font-semibold text-slate-800 dark:text-slate-100 truncate">
            Immutable Timeline
          </h3>
          <span className="text-[11px] text-slate-400 shrink-0">{events.length} events</span>
        </div>
        {awb && (
          <div className="flex items-center gap-1.5">
            {onReplayWriteback && (
              <button
                type="button"
                disabled={replayBusy}
                onClick={onReplayWriteback}
                className="flex-1 inline-flex items-center justify-center gap-1 px-2 py-1 rounded-md text-[11px] font-medium bg-emerald-50 dark:bg-emerald-950/70 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 hover:bg-emerald-100 dark:hover:bg-emerald-900/70 disabled:opacity-50"
                title="Replay TMS write-back to prove SHA-256 idempotency deduplication"
              >
                <RotateCw className={`w-3 h-3 ${replayBusy ? "animate-spin" : ""}`} />
                Test Idempotency
              </button>
            )}
            <button
              type="button"
              disabled={events.length === 0}
              onClick={handleExport}
              className="inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-medium bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border border-slate-200 dark:border-slate-700 hover:bg-slate-200 dark:hover:bg-slate-700 disabled:opacity-50"
              title="Export AWB audit log as JSON"
            >
              <Download className="w-3 h-3" /> JSON
            </button>
          </div>
        )}
      </div>

      <div className="p-3.5 overflow-y-auto flex-1 space-y-3">
        {events.length === 0 && (
          <p className="text-xs text-slate-400 text-center py-6">
            Select a shipment to inspect its event history.
          </p>
        )}
        {events.map((ev) => {
          const Icon = EVENT_ICON[ev.event_type] || CheckCircle2;
          const idemKey = ev.metadata?.idempotency_key;
          const status = ev.metadata?.status;
          const attempts = ev.metadata?.attempts;
          return (
            <div key={ev.id} className="flex gap-2.5 text-xs">
              <div className="mt-0.5 p-1.5 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 h-fit">
                <Icon className="w-3.5 h-3.5" />
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-slate-800 dark:text-slate-100">
                    {ev.event_type.replaceAll("_", " ")}
                  </span>
                  <span className="text-[10px] text-slate-400 whitespace-nowrap">
                    {ev.actor}
                  </span>
                </div>
                <p className="text-slate-600 dark:text-slate-300 mt-0.5 break-words">{ev.summary}</p>
                {idemKey && (
                  <div className="mt-1 flex flex-wrap items-center gap-1">
                    <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700">
                      key: {String(idemKey).slice(0, 12)}…
                    </span>
                    {status && (
                      <span
                        className={`text-[10px] font-semibold px-1.5 py-0.5 rounded ${
                          status === "deduplicated"
                            ? "bg-sky-100 dark:bg-sky-950 text-sky-700 dark:text-sky-300"
                            : "bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300"
                        }`}
                      >
                        {status}
                      </span>
                    )}
                    {attempts != null && (
                      <span className="text-[10px] text-slate-400">
                        {attempts} attempt{attempts === 1 ? "" : "s"}
                      </span>
                    )}
                  </div>
                )}
                <p className="text-[10px] text-slate-400 mt-0.5">{ev.created_at}</p>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
