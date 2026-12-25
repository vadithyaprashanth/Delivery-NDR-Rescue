import { useState } from "react";
import { Calculator, TrendingUp, X } from "lucide-react";

const AI_COST_PER_RESCUE_INR = 0.13; // Measured from eval/run_eval.py (Gemini 2.5 Flash)

export default function RoiCalculatorModal({ open, onClose }) {
  const [monthlyOrders, setMonthlyOrders] = useState(50000);
  const [ndrPct, setNdrPct] = useState(18);
  const [rescuePct, setRescuePct] = useState(55);
  const [rtoCost, setRtoCost] = useState(175);

  if (!open) return null;

  const monthlyNdrs = Math.round(monthlyOrders * (ndrPct / 100));
  const rescuedOrders = Math.round(monthlyNdrs * (rescuePct / 100));
  const grossSaved = rescuedOrders * rtoCost;
  const aiCost = rescuedOrders * AI_COST_PER_RESCUE_INR;
  const netSaved = grossSaved - aiCost;
  const annualNetLakhs = (netSaved * 12) / 100000;
  const roiMultiple = aiCost > 0 ? Math.round(grossSaved / aiCost) : 0;

  return (
    <div className="fixed inset-0 bg-black/60 z-50 flex items-center justify-center p-4">
      <div className="bg-white dark:bg-slate-900 rounded-2xl w-full max-w-xl shadow-2xl border border-slate-200 dark:border-slate-700 overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Calculator className="w-5 h-5 text-emerald-500" />
            <div>
              <h2 className="text-base font-bold text-slate-900 dark:text-white">
                ROI & Unit Economics Simulator
              </h2>
              <p className="text-[11px] text-slate-500 dark:text-slate-400">
                CFO view — RTO savings vs. Gemini 2.5 Flash inference cost
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-slate-700 dark:hover:text-white"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-5 space-y-5">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <label className="block text-xs">
              <span className="flex justify-between text-slate-600 dark:text-slate-300 font-medium mb-1">
                <span>Monthly COD Orders</span>
                <span className="font-bold text-slate-900 dark:text-white">
                  {monthlyOrders.toLocaleString()}
                </span>
              </span>
              <input
                type="range"
                min={5000}
                max={250000}
                step={5000}
                value={monthlyOrders}
                onChange={(e) => setMonthlyOrders(Number(e.target.value))}
                className="w-full accent-emerald-600"
              />
            </label>

            <label className="block text-xs">
              <span className="flex justify-between text-slate-600 dark:text-slate-300 font-medium mb-1">
                <span>First-Attempt NDR %</span>
                <span className="font-bold text-slate-900 dark:text-white">{ndrPct}%</span>
              </span>
              <input
                type="range"
                min={5}
                max={35}
                step={1}
                value={ndrPct}
                onChange={(e) => setNdrPct(Number(e.target.value))}
                className="w-full accent-emerald-600"
              />
            </label>

            <label className="block text-xs">
              <span className="flex justify-between text-slate-600 dark:text-slate-300 font-medium mb-1">
                <span>AI Rescue Rate %</span>
                <span className="font-bold text-slate-900 dark:text-white">{rescuePct}%</span>
              </span>
              <input
                type="range"
                min={15}
                max={80}
                step={1}
                value={rescuePct}
                onChange={(e) => setRescuePct(Number(e.target.value))}
                className="w-full accent-emerald-600"
              />
            </label>

            <label className="block text-xs">
              <span className="flex justify-between text-slate-600 dark:text-slate-300 font-medium mb-1">
                <span>Avg RTO Cost (₹)</span>
                <span className="font-bold text-slate-900 dark:text-white">₹{rtoCost}</span>
              </span>
              <input
                type="range"
                min={150}
                max={200}
                step={5}
                value={rtoCost}
                onChange={(e) => setRtoCost(Number(e.target.value))}
                className="w-full accent-emerald-600"
              />
            </label>
          </div>

          <div className="grid grid-cols-2 gap-3 pt-2">
            <div className="rounded-xl p-3.5 bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-800">
              <p className="text-[11px] font-medium text-emerald-700 dark:text-emerald-300 uppercase">
                Monthly Net Savings
              </p>
              <p className="text-xl font-bold text-emerald-900 dark:text-emerald-100 mt-0.5">
                ₹{Math.round(netSaved).toLocaleString()}
              </p>
              <p className="text-[11px] text-emerald-700/80 dark:text-emerald-300/80">
                {rescuedOrders.toLocaleString()} rescued of {monthlyNdrs.toLocaleString()} NDRs
              </p>
            </div>
            <div className="rounded-xl p-3.5 bg-sky-50 dark:bg-sky-950/60 border border-sky-200 dark:border-sky-800">
              <p className="text-[11px] font-medium text-sky-700 dark:text-sky-300 uppercase">
                Annualized Impact
              </p>
              <p className="text-xl font-bold text-sky-900 dark:text-sky-100 mt-0.5">
                ₹{annualNetLakhs.toFixed(1)} Lakhs
              </p>
              <p className="text-[11px] text-sky-700/80 dark:text-sky-300/80">
                AI spend: ₹{Math.round(aiCost).toLocaleString()}/mo
              </p>
            </div>
          </div>

          <div className="rounded-lg px-3.5 py-2.5 bg-slate-100 dark:bg-slate-800 flex items-center justify-between text-xs">
            <span className="inline-flex items-center gap-1.5 text-slate-600 dark:text-slate-300">
              <TrendingUp className="w-4 h-4 text-emerald-500" />
              Est. cost per rescue: <strong className="text-slate-900 dark:text-white">₹{AI_COST_PER_RESCUE_INR}</strong>
            </span>
            <span className="font-bold text-emerald-600 dark:text-emerald-400">
              {roiMultiple.toLocaleString()}x ROI
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
