import { useState } from "react";
import { Play, Send, Sparkles } from "lucide-react";
import { api } from "../api/client";
import ChatThread from "../components/ChatThread";

export default function CustomerSimulator() {
  const [awb, setAwb] = useState("SIM-5001");
  const [reason, setReason] = useState("unreachable");
  const [language, setLanguage] = useState("en");
  const [codAmount, setCodAmount] = useState(1499);
  const [convId, setConvId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);

  const start = async () => {
    setBusy(true);
    try {
      const res = await api.createConversation({
        awb: awb.trim() || "SIM-5001",
        failure_reason: reason,
        language,
        cod_amount: Number(codAmount) || 0,
      });
      setConvId(res.conversation_id);
      setMessages(
        res.messages.map((m, i) => ({
          id: i,
          role: "assistant",
          text: m.text,
          language,
          created_at: new Date().toISOString(),
        }))
      );
    } finally {
      setBusy(false);
    }
  };

  const sendText = async (rawText) => {
    if (!convId || !rawText.trim()) return;
    const text = rawText.trim();
    setInput("");
    setMessages((prev) => [
      ...prev,
      { id: Date.now(), role: "customer", text, created_at: new Date().toISOString() },
    ]);
    setBusy(true);
    try {
      const res = await api.sendCustomerMessage(convId, text);
      if (res.messages?.length) {
        setMessages((prev) => [
          ...prev,
          ...res.messages.map((m, idx) => ({
            id: Date.now() + idx + 1,
            role: "assistant",
            text: m.text,
            created_at: new Date().toISOString(),
          })),
        ]);
      }
    } finally {
      setBusy(false);
    }
  };

  const send = async (e) => {
    e.preventDefault();
    await sendText(input);
  };

  const quickReplies = [
    "Kal shaam ko deliver kar do",
    "Flat 9A, Near Metro Gate 2, 560038",
    "Switch to prepaid",
    "நாளை காலை டெலிவரி செய்யுங்கள்",
    "Yes confirm",
    "STOP",
  ];

  return (
    <div className="max-w-3xl mx-auto space-y-4">
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-4 shadow-sm space-y-3">
        <h1 className="text-base font-bold text-slate-900 dark:text-white">
          WhatsApp Customer Chat Simulator
        </h1>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
          <input
            value={awb}
            onChange={(e) => setAwb(e.target.value)}
            placeholder="AWB"
            className="text-sm border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100 rounded-lg px-2.5 py-1.5"
          />
          <select
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            className="text-sm border border-slate-300 dark:border-slate-700 rounded-lg px-2 py-1.5 bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100"
          >
            <option value="unreachable">Unreachable</option>
            <option value="wrong_address">Wrong Address</option>
            <option value="not_ordered">Not Ordered</option>
            <option value="refused">Refused</option>
          </select>
          <select
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            className="text-sm border border-slate-300 dark:border-slate-700 rounded-lg px-2 py-1.5 bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100"
          >
            <option value="en">English</option>
            <option value="hi">Hindi (हिन्दी)</option>
            <option value="hinglish">Hinglish</option>
            <option value="ta">Tamil (தமிழ்)</option>
          </select>
          <button
            onClick={start}
            disabled={busy}
            className="inline-flex items-center justify-center gap-1.5 bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-semibold rounded-lg px-3 py-1.5"
          >
            <Play className="w-4 h-4" /> Start Chat
          </button>
        </div>
        <div className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
          <span>COD ₹:</span>
          <input
            type="number"
            value={codAmount}
            onChange={(e) => setCodAmount(e.target.value)}
            className="w-24 border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100 rounded px-2 py-1 text-xs"
          />
          {convId && (
            <span className="ml-auto font-mono text-[11px]">ID: {convId.slice(0, 8)}...</span>
          )}
        </div>
      </div>

      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl shadow-sm overflow-hidden flex flex-col h-[520px]">
        <div className="px-4 py-2.5 bg-wa-header dark:bg-wa-headerDark text-white text-sm font-semibold border-b border-transparent dark:border-slate-700">
          Dellivery NDR Rescue · WhatsApp Preview
        </div>
        <ChatThread messages={messages} isTyping={busy && Boolean(convId)} />
        <div className="px-3 py-2 bg-slate-100 dark:bg-slate-900 border-t border-slate-200 dark:border-slate-800 flex flex-wrap items-center gap-1.5">
          <Sparkles className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
          {quickReplies.map((q) => (
            <button
              key={q}
              type="button"
              disabled={!convId || busy}
              onClick={() => sendText(q)}
              className="text-[11px] px-2.5 py-1 rounded-full bg-white dark:bg-slate-800 border border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-200 hover:border-emerald-500 hover:text-emerald-600 dark:hover:text-emerald-400 transition disabled:opacity-40"
            >
              {q}
            </button>
          ))}
        </div>
        <form onSubmit={send} className="p-2.5 border-t border-slate-200 dark:border-slate-800 flex gap-2 bg-slate-50 dark:bg-slate-900">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={!convId}
            placeholder={convId ? "Type a customer message..." : "Click 'Start Chat' first"}
            className="flex-1 text-sm border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100 placeholder:text-slate-400 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-emerald-500"
          />
          <button
            type="submit"
            disabled={!convId || busy || !input.trim()}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-medium disabled:opacity-50"
          >
            <Send className="w-4 h-4" /> Send
          </button>
        </form>
      </div>
    </div>
  );
}
