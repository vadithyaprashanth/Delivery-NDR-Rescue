import { useCallback, useEffect, useRef, useState } from "react";
import { Bell, Calculator, Copy, RefreshCw, Send, Settings, Shield, Sparkles, Upload } from "lucide-react";
import { api } from "../api/client";
import AnomalyBanner from "../components/AnomalyBanner";
import BrandConfigModal from "../components/BrandConfigModal";
import BreakdownPanel from "../components/BreakdownPanel";
import ChatThread from "../components/ChatThread";
import MetricsBar from "../components/MetricsBar";
import RoiCalculatorModal from "../components/RoiCalculatorModal";
import ShipmentList from "../components/ShipmentList";
import TakeoverToggle from "../components/TakeoverToggle";
import TimelinePanel from "../components/TimelinePanel";

const CUSTOMER_QUICK_REPLIES = [
  "Tomorrow evening please",
  "Kal shaam ko deliver kar do",
  "Flat 9A near Metro Gate 2, 560038",
  "Switch to prepaid",
  "Yes confirm",
  "STOP",
];

const OPS_QUICK_REPLIES = [
  "Hi, this is Dellivery Support — I've escalated your shipment for priority re-attempt.",
  "Could you share a nearby landmark so our rider can locate you?",
  "We've noted your request and updated the courier hub.",
];

export default function OpsConsole() {
  const [metrics, setMetrics] = useState(null);
  const [shipments, setShipments] = useState([]);
  const [anomalies, setAnomalies] = useState([]);
  const [filters, setFilters] = useState({
    status: "all",
    reason: "all",
    language: "all",
    search: "",
    sort: "risk",
  });
  const [selected, setSelected] = useState(null);
  const [detail, setDetail] = useState(null);
  const [timeline, setTimeline] = useState([]);
  const [replyText, setReplyText] = useState("");
  const [busy, setBusy] = useState(false);
  const [replayBusy, setReplayBusy] = useState(false);
  const [isTyping, setIsTyping] = useState(false);
  const [maskView, setMaskView] = useState(false);
  const [brandModalOpen, setBrandModalOpen] = useState(false);
  const [roiModalOpen, setRoiModalOpen] = useState(false);
  const [notice, setNotice] = useState("");
  const fileInputRef = useRef(null);

  const refreshList = useCallback(async () => {
    const [m, s, a] = await Promise.all([
      api.getMetrics(),
      api.listShipments(filters),
      api.getAnomalies(),
    ]);
    setMetrics(m);
    setShipments(s.items || []);
    setAnomalies(a.alerts || []);
  }, [filters]);

  const loadShipmentDetail = useCallback(async (shipment) => {
    setSelected(shipment);
    if (shipment.conversation_id) {
      const d = await api.getConversation(shipment.conversation_id);
      setDetail(d);
      setTimeline(d.timeline || []);
    } else {
      setDetail(null);
      const t = await api.getTimeline(shipment.awb);
      setTimeline(t.events || []);
    }
  }, []);

  useEffect(() => {
    refreshList().catch(console.error);
  }, [refreshList]);

  const flashNotice = (msg) => {
    setNotice(msg);
    setTimeout(() => setNotice(""), 3000);
  };

  const handleStartChat = async () => {
    if (!selected) return;
    setBusy(true);
    try {
      const res = await api.startShipmentChat(
        selected.awb,
        selected.detected_language || "en"
      );
      const d = await api.getConversation(res.conversation_id);
      setDetail(d);
      setTimeline(d.timeline || []);
      await refreshList();
    } finally {
      setBusy(false);
    }
  };

  const handleToggleTakeover = async (enabled) => {
    if (!detail?.conversation?.id) return;
    setBusy(true);
    try {
      await api.toggleTakeover(detail.conversation.id, enabled);
      const d = await api.getConversation(detail.conversation.id);
      setDetail(d);
      setTimeline(d.timeline || []);
      await refreshList();
      flashNotice(enabled ? "Human Takeover ON — AI paused." : "AI agent resumed.");
    } finally {
      setBusy(false);
    }
  };

  const sendMessageText = async (rawText) => {
    if (!detail?.conversation?.id || !rawText.trim()) return;
    const text = rawText.trim();
    setReplyText("");
    setBusy(true);
    const isOpsMode = Boolean(detail.conversation.human_takeover);
    if (!isOpsMode) setIsTyping(true);
    try {
      if (isOpsMode) {
        await api.sendOpsReply(detail.conversation.id, text);
      } else {
        await api.sendCustomerMessage(detail.conversation.id, text);
      }
      const d = await api.getConversation(detail.conversation.id);
      setDetail(d);
      setTimeline(d.timeline || []);
      await refreshList();
    } finally {
      setIsTyping(false);
      setBusy(false);
    }
  };

  const handleSend = async (e) => {
    e.preventDefault();
    await sendMessageText(replyText);
  };

  const handleReminder = async () => {
    if (!detail?.conversation?.id) return;
    const res = await api.triggerReminder(detail.conversation.id);
    flashNotice(res.sent ? "Reminder sent (1/1 cap used)." : res.reason);
    const d = await api.getConversation(detail.conversation.id);
    setDetail(d);
    setTimeline(d.timeline || []);
  };

  const copyAwb = () => {
    if (!selected) return;
    navigator.clipboard?.writeText(selected.awb);
    flashNotice(`Copied ${selected.awb}`);
  };

  const handleCsvImport = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const res = await api.importCsv(file);
      flashNotice(`Imported ${res.imported} NDR shipment(s) from ${res.filename}.`);
      await refreshList();
    } catch (err) {
      flashNotice(err.message || "CSV import failed.");
    } finally {
      e.target.value = "";
    }
  };

  const handleReplayWriteback = async () => {
    if (!selected) return;
    setReplayBusy(true);
    try {
      const res = await api.replayWriteback(selected.awb);
      flashNotice(`Idempotency replay → ${res.status} (key: ${String(res.idempotency_key).slice(0, 12)}…)`);
      const t = await api.getTimeline(selected.awb);
      setTimeline(t.events || []);
    } finally {
      setReplayBusy(false);
    }
  };

  const quickChips = detail?.conversation?.human_takeover
    ? OPS_QUICK_REPLIES
    : CUSTOMER_QUICK_REPLIES;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-lg font-bold text-slate-900 dark:text-white">Ops Console</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Live NDR queue, WhatsApp thread viewer, immutable timeline & human takeover.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,text/csv"
            className="hidden"
            onChange={handleCsvImport}
          />
          <button
            onClick={() => fileInputRef.current?.click()}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg"
            title="Bulk upload NDR CSV (columns: awb, failure_reason, cod_amount, pincode, phone, address)"
          >
            <Upload className="w-3.5 h-3.5" /> Import CSV
          </button>
          <button
            onClick={() => setRoiModalOpen(true)}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-sky-600 hover:bg-sky-700 text-white rounded-lg"
            title="Interactive CFO Unit Economics & ROI Simulator"
          >
            <Calculator className="w-3.5 h-3.5" /> ROI Calc
          </button>
          <button
            onClick={() => setBrandModalOpen(true)}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-200 rounded-lg hover:bg-slate-50 dark:hover:bg-slate-800"
          >
            <Settings className="w-3.5 h-3.5" /> Brand Configs
          </button>
          <button
            onClick={() => refreshList()}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-200 rounded-lg hover:bg-slate-50 dark:hover:bg-slate-800"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Refresh
          </button>
        </div>
      </div>

      <MetricsBar metrics={metrics} />
      <AnomalyBanner
        alerts={anomalies}
        onSelectAwb={(awb) => {
          const match = shipments.find((s) => s.awb === awb);
          if (match) loadShipmentDetail(match);
        }}
      />
      <BreakdownPanel metrics={metrics} />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 h-[calc(100vh-270px)] min-h-[520px]">
        {/* Left: NDR Shipment Queue */}
        <div className="lg:col-span-3 h-full overflow-hidden">
          <ShipmentList
            shipments={shipments}
            selectedAwb={selected?.awb}
            filters={filters}
            onFilterChange={setFilters}
            onSelect={loadShipmentDetail}
          />
        </div>

        {/* Center: WhatsApp-style Conversation Thread */}
        <div className="lg:col-span-6 h-full bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl flex flex-col overflow-hidden shadow-sm">
          <div className="px-4 py-2.5 bg-wa-header dark:bg-wa-headerDark text-white flex flex-wrap items-center justify-between gap-2 border-b border-transparent dark:border-slate-700">
            <div>
              <div className="flex items-center gap-1.5">
                <p className="text-sm font-semibold">
                  {selected ? `AWB ${selected.awb}` : "Select an NDR shipment"}
                </p>
                {selected && (
                  <button
                    onClick={copyAwb}
                    className="opacity-75 hover:opacity-100"
                    title="Copy AWB"
                  >
                    <Copy className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>
              {selected && (
                <p className="text-[11px] text-emerald-100 dark:text-slate-300">
                  {selected.failure_reason.replace("_", " ")} · COD ₹{selected.cod_amount} ·{" "}
                  {(detail?.conversation?.state || selected.status).replace("_", " ")}
                </p>
              )}
            </div>
            <div className="flex items-center gap-2">
              {detail?.conversation && (
                <>
                  <button
                    onClick={() => setMaskView((v) => !v)}
                    className={`inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium transition border ${
                      maskView
                        ? "bg-amber-500 text-slate-950 border-amber-400"
                        : "bg-white/15 text-white border-transparent hover:bg-white/25"
                    }`}
                    title="Toggle between Display View and PII-Masked View sent to Gemini"
                  >
                    <Shield className="w-3.5 h-3.5" /> {maskView ? "LLM-Safe ON" : "PII View"}
                  </button>
                  <button
                    onClick={handleReminder}
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium bg-white/15 hover:bg-white/25"
                    title="Send the single allowed reminder"
                  >
                    <Bell className="w-3.5 h-3.5" /> Reminder
                  </button>
                  <TakeoverToggle
                    enabled={detail.conversation.human_takeover}
                    disabled={busy}
                    onToggle={handleToggleTakeover}
                  />
                </>
              )}
              {selected && !detail?.conversation && (
                <button
                  onClick={handleStartChat}
                  disabled={busy}
                  className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-emerald-500 hover:bg-emerald-600 text-white"
                >
                  Start AI Outreach
                </button>
              )}
            </div>
          </div>

          {notice && (
            <div className="px-3 py-1.5 text-xs bg-amber-50 dark:bg-amber-950/70 border-b border-amber-200 dark:border-amber-800 text-amber-800 dark:text-amber-200">
              {notice}
            </div>
          )}

          <ChatThread messages={detail?.messages || []} isTyping={isTyping} maskView={maskView} />

          {detail?.conversation && (
            <div className="border-t border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900">
              <div className="px-2.5 pt-2 flex items-center gap-1.5 overflow-x-auto pb-1">
                <Sparkles className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
                {quickChips.map((chip) => (
                  <button
                    key={chip}
                    type="button"
                    disabled={busy}
                    onClick={() => sendMessageText(chip)}
                    className="shrink-0 text-[11px] px-2.5 py-1 rounded-full bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-200 hover:border-emerald-500 hover:text-emerald-600 dark:hover:text-emerald-400 transition disabled:opacity-40"
                  >
                    {chip.length > 34 ? `${chip.slice(0, 34)}…` : chip}
                  </button>
                ))}
              </div>
              <form onSubmit={handleSend} className="p-2.5 flex items-center gap-2">
                <input
                  type="text"
                  value={replyText}
                  onChange={(e) => setReplyText(e.target.value)}
                  placeholder={
                    detail.conversation.human_takeover
                      ? "Reply directly as Ops Agent..."
                      : "Simulate customer reply (en/hi/hinglish/ta/STOP)..."
                  }
                  className="flex-1 text-sm px-3 py-2 border border-slate-300 dark:border-slate-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-emerald-500 bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100 placeholder:text-slate-400"
                />
                <button
                  type="submit"
                  disabled={busy || !replyText.trim()}
                  className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-sm font-medium text-white disabled:opacity-50 ${
                    detail.conversation.human_takeover
                      ? "bg-purple-600 hover:bg-purple-700"
                      : "bg-emerald-600 hover:bg-emerald-700"
                  }`}
                >
                  <Send className="w-4 h-4" />
                  {detail.conversation.human_takeover ? "Send Ops" : "Send"}
                </button>
              </form>
            </div>
          )}
        </div>

        {/* Right: Immutable Event Timeline */}
        <div className="lg:col-span-3 h-full overflow-hidden">
          <TimelinePanel
            awb={selected?.awb}
            events={timeline}
            onReplayWriteback={selected ? handleReplayWriteback : null}
            replayBusy={replayBusy}
          />
        </div>
      </div>

      <BrandConfigModal open={brandModalOpen} onClose={() => setBrandModalOpen(false)} />
      <RoiCalculatorModal open={roiModalOpen} onClose={() => setRoiModalOpen(false)} />
    </div>
  );
}
