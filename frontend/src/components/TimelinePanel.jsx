import {
  AlertTriangle,
  CheckCircle2,
  MessageSquare,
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

export default function TimelinePanel({ events }) {
  return (
    <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl flex flex-col h-full overflow-hidden shadow-sm">
      <div className="px-4 py-3 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
        <h3 className="text-sm font-semibold text-slate-800 dark:text-slate-100">
          Immutable Shipment Timeline
        </h3>
        <span className="text-xs text-slate-400">{events.length} events</span>
      </div>
      <div className="p-4 overflow-y-auto flex-1 space-y-3">
        {events.length === 0 && (
          <p className="text-xs text-slate-400 text-center py-6">
            Select a shipment to inspect its event history.
          </p>
        )}
        {events.map((ev) => {
          const Icon = EVENT_ICON[ev.event_type] || CheckCircle2;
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
                <p className="text-[10px] text-slate-400 mt-0.5">{ev.created_at}</p>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
