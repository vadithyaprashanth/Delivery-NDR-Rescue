import { useEffect, useState } from "react";
import { X } from "lucide-react";
import { api } from "../api/client";

export default function BrandConfigModal({ open, onClose }) {
  const [brands, setBrands] = useState([]);
  const [saving, setSaving] = useState(null);

  useEffect(() => {
    if (open) {
      api.listBrands().then((d) => setBrands(d.items || [])).catch(console.error);
    }
  }, [open]);

  if (!open) return null;

  const updateTone = async (b, tone) => {
    setSaving(b.brand_id);
    try {
      const updated = await api.updateBrand(b.brand_id, {
        brand_name: b.brand_name,
        tone,
        allowed_actions: b.allowed_actions,
        supported_languages: b.supported_languages,
      });
      setBrands((prev) => prev.map((x) => (x.brand_id === b.brand_id ? updated : x)));
    } finally {
      setSaving(null);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/60 z-50 flex items-center justify-center p-4">
      <div className="bg-white dark:bg-slate-900 rounded-xl w-full max-w-2xl shadow-xl border border-slate-200 dark:border-slate-700 overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
          <h2 className="text-base font-semibold text-slate-900 dark:text-white">
            Per-Brand Configs (G2)
          </h2>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-slate-700 dark:hover:text-white"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
        <div className="p-5 space-y-3 max-h-[70vh] overflow-y-auto">
          {brands.map((b) => (
            <div
              key={b.brand_id}
              className="border border-slate-200 dark:border-slate-700 bg-slate-50/50 dark:bg-slate-800/50 rounded-lg p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
            >
              <div>
                <p className="font-semibold text-sm text-slate-900 dark:text-white">{b.brand_name}</p>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                  Actions: {b.allowed_actions.join(", ")}
                </p>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Languages: {b.supported_languages.join(", ")}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <label className="text-xs text-slate-500 dark:text-slate-400">Tone:</label>
                <select
                  disabled={saving === b.brand_id}
                  value={b.tone}
                  onChange={(e) => updateTone(b, e.target.value)}
                  className="text-xs border border-slate-300 dark:border-slate-600 rounded-lg px-2 py-1.5 bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100"
                >
                  <option value="friendly_concise">Friendly Concise</option>
                  <option value="empathetic">Empathetic</option>
                  <option value="formal">Formal</option>
                </select>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
