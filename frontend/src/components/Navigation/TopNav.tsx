import React, { useState, useEffect } from "react";
import {
  Globe2,
  ShieldAlert,
  Bot,
  FileSpreadsheet,
  Building,
  HardHat,
  BellRing,
  Layers,
  Radio,
  FileDown
} from "lucide-react";

interface TopNavProps {
  activeTab: "analyst" | "contracts" | "properties" | "operations" | "watchzones" | "layers";
  setActiveTab: (tab: "analyst" | "contracts" | "properties" | "operations" | "watchzones" | "layers") => void;
  unreadAlertsCount: number;
  totalPipelineValue: string;
  activeJobsCount: number;
  onOpenReportModal: () => void;
}

export const TopNav: React.FC<TopNavProps> = ({
  activeTab,
  setActiveTab,
  unreadAlertsCount,
  totalPipelineValue,
  activeJobsCount,
  onOpenReportModal
}) => {
  const [timeStr, setTimeStr] = useState("");

  useEffect(() => {
    const updateTime = () => {
      const d = new Date();
      setTimeStr(
        d.toLocaleTimeString("en-US", {
          hour12: false,
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
          timeZoneName: "short"
        })
      );
    };
    updateTime();
    const timer = setInterval(updateTime, 1000);
    return () => clearInterval(timer);
  }, []);

  return (
    <header className="h-14 bg-slate-950/95 border-b border-slate-800 px-4 flex items-center justify-between z-20 select-none shadow-lg">
      {/* Brand & Telemetry */}
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded bg-cyan-950 border border-cyan-400/60 flex items-center justify-center text-cyan-400 shadow">
            <Globe2 className="w-5 h-5 animate-spin-slow" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-mono font-bold tracking-wider text-cyan-400 text-sm">
                JAYVIS ATLAS
              </span>
              <span className="bg-cyan-500/20 text-cyan-300 text-[10px] font-mono px-1.5 py-0.2 rounded border border-cyan-500/30">
                S. FLORIDA OPS
              </span>
            </div>
            <div className="text-[10px] font-mono text-slate-400">
              INTELLIGENCE & COMMAND PLATFORM
            </div>
          </div>
        </div>

        {/* Live Status Pill */}
        <div className="hidden lg:flex items-center gap-2 px-2.5 py-1 rounded bg-slate-900 border border-slate-800 text-[11px] font-mono text-slate-300">
          <Radio className="w-3.5 h-3.5 text-emerald-400 animate-pulse" />
          <span>SYS ONLINE</span>
          <span className="text-slate-600">|</span>
          <span className="text-cyan-400">{timeStr}</span>
        </div>

        {/* Severe Hazard Ticker */}
        <div className="hidden xl:flex items-center gap-2 px-3 py-1 rounded bg-rose-950/60 border border-rose-800/50 text-rose-300 text-[11px] font-mono animate-pulse">
          <ShieldAlert className="w-3.5 h-3.5 text-rose-400" />
          <span>NOAA: CYCLONE 09L CONE ACTIVE • KING TIDE FLOOD ADVISORY</span>
        </div>
      </div>

      {/* Center Navigation Tabs */}
      <nav className="flex items-center gap-1 bg-slate-900/80 p-1 rounded-lg border border-slate-800">
        <button
          onClick={() => setActiveTab("analyst")}
          className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
            activeTab === "analyst"
              ? "bg-cyan-600 text-white shadow font-semibold"
              : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/60"
          }`}
        >
          <Bot className="w-3.5 h-3.5" />
          <span>AI Analyst</span>
        </button>

        <button
          onClick={() => setActiveTab("contracts")}
          className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
            activeTab === "contracts"
              ? "bg-emerald-600 text-white shadow font-semibold"
              : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/60"
          }`}
        >
          <FileSpreadsheet className="w-3.5 h-3.5" />
          <span>Procurement</span>
          <span className="text-[10px] font-mono bg-slate-950/60 px-1 rounded text-emerald-300">
            {totalPipelineValue}
          </span>
        </button>

        <button
          onClick={() => setActiveTab("properties")}
          className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
            activeTab === "properties"
              ? "bg-indigo-600 text-white shadow font-semibold"
              : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/60"
          }`}
        >
          <Building className="w-3.5 h-3.5" />
          <span>Parcels & Permits</span>
        </button>

        <button
          onClick={() => setActiveTab("operations")}
          className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
            activeTab === "operations"
              ? "bg-amber-600 text-white shadow font-semibold"
              : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/60"
          }`}
        >
          <HardHat className="w-3.5 h-3.5" />
          <span>Operations ({activeJobsCount})</span>
        </button>

        <button
          onClick={() => setActiveTab("watchzones")}
          className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-all relative ${
            activeTab === "watchzones"
              ? "bg-rose-600 text-white shadow font-semibold"
              : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/60"
          }`}
        >
          <BellRing className="w-3.5 h-3.5" />
          <span>Watch Zones</span>
          {unreadAlertsCount > 0 && (
            <span className="w-4 h-4 rounded-full bg-rose-500 text-white text-[9px] font-bold flex items-center justify-center animate-bounce">
              {unreadAlertsCount}
            </span>
          )}
        </button>
      </nav>

      {/* Right Controls */}
      <div className="flex items-center gap-2">
        <button
          onClick={() => setActiveTab("layers")}
          className={`px-2.5 py-1.5 rounded border text-xs font-mono flex items-center gap-1.5 transition-all ${
            activeTab === "layers"
              ? "bg-slate-800 border-cyan-400 text-cyan-300"
              : "bg-slate-900 border-slate-800 text-slate-400 hover:text-slate-200"
          }`}
        >
          <Layers className="w-3.5 h-3.5" />
          <span>LAYERS</span>
        </button>

        <button
          onClick={onOpenReportModal}
          className="bg-cyan-600 hover:bg-cyan-500 text-white px-3 py-1.5 rounded font-mono text-xs font-semibold flex items-center gap-1.5 shadow-md transition-all"
        >
          <FileDown className="w-3.5 h-3.5" />
          <span>GENERATE BRIEF</span>
        </button>
      </div>
    </header>
  );
};
