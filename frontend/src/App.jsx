import { useEffect, useState } from "react";
import { LayoutDashboard, LogOut, MessageCircle, Moon, Sun, Truck } from "lucide-react";
import LoginGate from "./components/LoginGate";
import CustomerSimulator from "./pages/CustomerSimulator";
import OpsConsole from "./pages/OpsConsole";

export default function App() {
  const [tab, setTab] = useState("ops");
  const [dark, setDark] = useState(() => {
    const saved = localStorage.getItem("dellivery-theme");
    return saved ? saved === "dark" : true;
  });
  const [session, setSession] = useState(() => {
    const token = localStorage.getItem("dellivery-ops-token");
    const email = localStorage.getItem("dellivery-ops-email");
    return token ? { token, email: email || "ops@dellivery.in" } : null;
  });

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.setItem("dellivery-theme", dark ? "dark" : "light");
  }, [dark]);

  const handleLogout = () => {
    localStorage.removeItem("dellivery-ops-token");
    localStorage.removeItem("dellivery-ops-email");
    setSession(null);
  };

  if (!session) {
    return <LoginGate onAuthenticated={(res) => setSession(res)} />;
  }

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 transition-colors">
      <header className="bg-white dark:bg-slate-900 border-b border-slate-200 dark:border-slate-800 px-5 py-3 flex items-center justify-between shadow-sm">
        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-lg bg-emerald-600 text-white shadow-sm">
            <Truck className="w-5 h-5" />
          </div>
          <div>
            <span className="font-bold text-slate-900 dark:text-white tracking-tight">
              Dellivery NDR Rescue
            </span>
            <span className="ml-2 text-[11px] font-medium px-2 py-0.5 rounded-full bg-emerald-50 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800">
              India AI Open R2
            </span>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <nav className="flex items-center gap-1 bg-slate-100 dark:bg-slate-800 p-1 rounded-lg">
            <button
              onClick={() => setTab("ops")}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold transition ${
                tab === "ops"
                  ? "bg-white dark:bg-slate-700 text-slate-900 dark:text-white shadow-sm"
                  : "text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white"
              }`}
            >
              <LayoutDashboard className="w-3.5 h-3.5" /> Ops Console
            </button>
            <button
              onClick={() => setTab("sim")}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold transition ${
                tab === "sim"
                  ? "bg-white dark:bg-slate-700 text-slate-900 dark:text-white shadow-sm"
                  : "text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white"
              }`}
            >
              <MessageCircle className="w-3.5 h-3.5" /> Chat Simulator
            </button>
          </nav>
          <button
            onClick={() => setDark((d) => !d)}
            aria-label="Toggle dark mode"
            className="p-2 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-600 dark:text-amber-300 hover:bg-slate-100 dark:hover:bg-slate-700 transition"
            title={dark ? "Switch to light theme" : "Switch to dark theme"}
          >
            {dark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>
          <button
            onClick={handleLogout}
            aria-label="Sign out"
            className="inline-flex items-center gap-1 px-2.5 py-2 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs font-medium text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-700 transition"
            title={`Signed in as ${session.email}`}
          >
            <LogOut className="w-3.5 h-3.5" /> Logout
          </button>
        </div>
      </header>

      <main className="flex-1 max-w-[1440px] w-full mx-auto p-4">
        {tab === "ops" ? <OpsConsole /> : <CustomerSimulator />}
      </main>
    </div>
  );
}
