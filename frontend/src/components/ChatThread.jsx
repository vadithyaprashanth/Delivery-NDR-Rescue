import { useEffect, useRef } from "react";
import { Bot, Shield, User, UserCheck } from "lucide-react";

function formatTime(ts) {
  if (!ts) return "";
  const d = new Date(ts.includes("T") ? ts : `${ts.replace(" ", "T")}Z`);
  if (Number.isNaN(d.getTime())) return "";
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function renderMaskedHighlight(text) {
  const parts = String(text || "").split(/(<[A-Z_]+_\d+>)/g);
  return parts.map((part, i) =>
    /^<[A-Z_]+_\d+>$/.test(part) ? (
      <span
        key={i}
        className="inline-block mx-0.5 px-1.5 py-0.2 rounded bg-amber-500/20 text-amber-700 dark:text-amber-300 border border-amber-500/40 font-mono text-[11px]"
      >
        {part}
      </span>
    ) : (
      part
    )
  );
}

export default function ChatThread({ messages, isTyping = false, maskView = false }) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length, isTyping]);

  return (
    <div className="flex-1 overflow-y-auto bg-wa-bg dark:bg-wa-bgDark p-4 space-y-2.5">
      {maskView && messages.length > 0 && (
        <div className="sticky top-0 z-10 flex items-center gap-1.5 text-[11px] px-2.5 py-1.5 rounded-lg bg-amber-500/15 border border-amber-500/30 text-amber-800 dark:text-amber-200 backdrop-blur-sm">
          <Shield className="w-3.5 h-3.5 shrink-0" />
          Showing <strong>LLM-Safe Masked View</strong> — exact text sent to Gemini & logs (raw PII is vaulted).
        </div>
      )}

      {messages.length === 0 && !isTyping && (
        <div className="h-full flex items-center justify-center text-sm text-slate-500 dark:text-slate-400">
          Start a conversation to view the WhatsApp-style thread.
        </div>
      )}
      {messages.map((m, idx) => {
        const isCustomer = m.role === "customer";
        const isOps = m.role === "ops_agent";
        const content = maskView && m.text_masked ? m.text_masked : m.text;
        return (
          <div
            key={m.id ?? idx}
            className={`flex ${isCustomer ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`max-w-[82%] rounded-xl px-3 py-2 shadow-sm text-sm ${
                isCustomer
                  ? "bg-wa-out dark:bg-wa-outDark text-slate-900 dark:text-emerald-50 rounded-tr-none"
                  : isOps
                  ? "bg-purple-50 dark:bg-purple-950/70 border border-purple-200 dark:border-purple-800 text-slate-900 dark:text-purple-50 rounded-tl-none"
                  : "bg-wa-in dark:bg-wa-inDark text-slate-900 dark:text-slate-100 rounded-tl-none"
              }`}
            >
              <div className="flex items-center justify-between gap-3 text-[10px] font-semibold text-slate-500 dark:text-slate-400 mb-0.5">
                <span className="inline-flex items-center gap-1">
                  {isCustomer ? (
                    <>
                      <User className="w-3 h-3" /> Customer
                    </>
                  ) : isOps ? (
                    <>
                      <UserCheck className="w-3 h-3 text-purple-600 dark:text-purple-300" /> Ops Agent
                    </>
                  ) : (
                    <>
                      <Bot className="w-3 h-3 text-emerald-600 dark:text-emerald-400" /> AI Agent
                      {m.is_reminder && (
                        <span className="ml-1 px-1.5 bg-amber-100 dark:bg-amber-900/60 text-amber-800 dark:text-amber-200 rounded">
                          Reminder
                        </span>
                      )}
                    </>
                  )}
                </span>
                {m.language && (
                  <span className="uppercase opacity-70">{m.language}</span>
                )}
              </div>
              <p className="whitespace-pre-wrap leading-relaxed">
                {maskView ? renderMaskedHighlight(content) : content}
              </p>
              <div className="text-right text-[10px] text-slate-400 dark:text-slate-400/80 mt-0.5">
                {formatTime(m.created_at)}
              </div>
            </div>
          </div>
        );
      })}

      {isTyping && (
        <div className="flex justify-start">
          <div className="bg-wa-in dark:bg-wa-inDark text-slate-500 dark:text-slate-300 rounded-xl rounded-tl-none px-3.5 py-2.5 shadow-sm text-xs inline-flex items-center gap-1.5">
            <Bot className="w-3.5 h-3.5 text-emerald-500" />
            <span>Thinking</span>
            <span className="inline-flex gap-0.5 ml-0.5">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-bounce" />
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-bounce [animation-delay:150ms]" />
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-bounce [animation-delay:300ms]" />
            </span>
          </div>
        </div>
      )}
      <div ref={bottomRef} />
    </div>
  );
}
