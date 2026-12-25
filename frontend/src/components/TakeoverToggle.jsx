import { Bot, UserCheck } from "lucide-react";

export default function TakeoverToggle({ enabled, disabled, onToggle }) {
  return (
    <button
      disabled={disabled}
      onClick={() => onToggle(!enabled)}
      className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition border ${
        enabled
          ? "bg-purple-600 text-white border-purple-500 hover:bg-purple-700"
          : "bg-white/15 text-white border-white/25 hover:bg-white/25"
      } disabled:opacity-50`}
      title="Pause AI agent and reply directly as a human ops agent"
    >
      {enabled ? (
        <>
          <UserCheck className="w-3.5 h-3.5" /> Human Takeover ON
        </>
      ) : (
        <>
          <Bot className="w-3.5 h-3.5" /> AI Active (Take over)
        </>
      )}
    </button>
  );
}
