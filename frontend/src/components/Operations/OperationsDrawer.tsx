import React, { useState } from "react";
import {
  HardHat,
  Truck,
  AlertTriangle,
  Phone,
  Navigation
} from "lucide-react";
import type { JobSite, FieldCrew } from "../../types";

interface OperationsDrawerProps {
  jobs: JobSite[];
  crews: FieldCrew[];
  selectedJob: JobSite | null;
  onSelectJob: (j: JobSite) => void;
  onFlyTo: (center: [number, number], zoom: number) => void;
}

export const OperationsDrawer: React.FC<OperationsDrawerProps> = ({
  jobs,
  crews,
  selectedJob,
  onSelectJob,
  onFlyTo
}) => {
  const [activeTab, setActiveTab] = useState<"jobs" | "crews">("jobs");

  return (
    <div className="w-full h-full flex flex-col bg-slate-950/90 text-slate-100 border-r border-slate-800/80 overflow-hidden shadow-2xl backdrop-blur-xl">
      {/* Header */}
      <div className="p-4 border-b border-slate-800 bg-slate-900/60 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded bg-amber-950 border border-amber-500 flex items-center justify-center text-amber-300">
            <HardHat className="w-4 h-4" />
          </div>
          <div>
            <h3 className="font-bold text-sm text-amber-300 font-mono">
              CONTRACTOR FIELD OPERATIONS
            </h3>
            <p className="text-[11px] text-slate-400">
              Active Project Sites, Crew Dispatch & Storm Risk
            </p>
          </div>
        </div>

        <div className="flex items-center gap-1 bg-slate-900 p-1 rounded border border-slate-800">
          <button
            onClick={() => setActiveTab("jobs")}
            className={`px-2 py-0.5 rounded text-xs font-mono font-bold transition-all ${
              activeTab === "jobs"
                ? "bg-amber-600 text-white"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            JOBS ({jobs.length})
          </button>
          <button
            onClick={() => setActiveTab("crews")}
            className={`px-2 py-0.5 rounded text-xs font-mono font-bold transition-all ${
              activeTab === "crews"
                ? "bg-cyan-600 text-white"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            CREWS ({crews.length})
          </button>
        </div>
      </div>

      {/* Main Content Area */}
      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {activeTab === "jobs" && (
          <div className="space-y-3">
            {jobs.map((j) => {
              const isSelected = selectedJob?.id === j.id;
              const isHighRisk =
                j.weather_risk_level === "High" || j.weather_risk_level === "Critical";
              return (
                <div
                  key={j.id}
                  onClick={() => onSelectJob(j)}
                  className={`p-3.5 rounded-lg border transition-all cursor-pointer ${
                    isSelected
                      ? "bg-amber-950/40 border-amber-400 ring-1 ring-amber-400/40 shadow-lg"
                      : "bg-slate-900/70 border-slate-800 hover:border-amber-500/50 hover:bg-slate-900"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2 mb-1.5">
                    <span className="bg-amber-500/20 text-amber-300 font-mono text-[10px] px-1.5 py-0.5 rounded font-bold">
                      {j.trade}
                    </span>
                    <span
                      className={`font-mono text-[10px] px-1.5 py-0.5 rounded font-bold ${
                        isHighRisk
                          ? "bg-rose-950 text-rose-300 border border-rose-500/50 animate-pulse"
                          : "bg-emerald-950 text-emerald-300 border border-emerald-500/40"
                      }`}
                    >
                      Risk: {j.weather_risk_level}
                    </span>
                  </div>

                  <h4 className="font-bold text-slate-100 text-sm mb-1">{j.project_name}</h4>
                  <div className="text-[11px] text-slate-300 mb-2">
                    <span className="text-slate-400">Client:</span> {j.client_name} • {j.city}
                  </div>

                  {/* Weather Alert Notice */}
                  {j.weather_impact_summary && (
                    <div className="p-2 rounded bg-rose-950/60 border border-rose-800/60 text-rose-200 text-xs mb-2.5 flex items-start gap-1.5">
                      <AlertTriangle className="w-3.5 h-3.5 text-rose-400 shrink-0 mt-0.5" />
                      <div className="text-[11px] leading-snug">{j.weather_impact_summary}</div>
                    </div>
                  )}

                  {/* Crew & Equipment Info */}
                  <div className="p-2 bg-slate-950/60 rounded border border-slate-800/80 text-[11px] space-y-1 font-mono mb-2">
                    <div className="flex items-center justify-between text-slate-300">
                      <span className="text-slate-400">Assigned Crew:</span>
                      <span className="text-amber-300 font-bold">{j.assigned_crew_name}</span>
                    </div>
                    <div className="flex items-start justify-between text-slate-400">
                      <span>Heavy Equipment:</span>
                      <span className="text-slate-200 text-right">
                        {j.equipment_on_site.join(", ")}
                      </span>
                    </div>
                  </div>

                  {/* Footer */}
                  <div className="flex items-center justify-between text-[10px] text-slate-400 pt-2 border-t border-slate-800/80 font-mono">
                    <span>Status: <strong className="text-slate-200">{j.status}</strong></span>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        onFlyTo(j.coordinates, 15);
                      }}
                      className="text-cyan-400 hover:text-cyan-300 flex items-center gap-1"
                    >
                      <Navigation className="w-3 h-3" />
                      <span>Fly to Site</span>
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}

        {activeTab === "crews" && (
          <div className="space-y-3">
            {crews.map((cr) => (
              <div
                key={cr.id}
                className="p-3.5 rounded-lg bg-slate-900/70 border border-slate-800 hover:border-cyan-500/50 space-y-2"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-1.5">
                    <Truck className="w-4 h-4 text-cyan-400" />
                    <span className="font-bold text-slate-100 text-xs font-mono">{cr.crew_name}</span>
                  </div>
                  <span className="bg-cyan-500/20 text-cyan-300 font-mono text-[10px] px-1.5 py-0.5 rounded font-bold">
                    {cr.status}
                  </span>
                </div>

                <div className="text-xs text-slate-300 space-y-1">
                  <div><strong>Lead:</strong> {cr.lead_name} ({cr.headcount} Field Techs)</div>
                  <div className="flex items-center gap-1.5 text-slate-400 font-mono text-[11px]">
                    <Phone className="w-3 h-3 text-emerald-400" />
                    <span>{cr.phone}</span>
                  </div>
                  <div className="text-slate-400 text-[11px]">
                    <strong>Vehicle:</strong> {cr.vehicle_info}
                  </div>
                </div>

                <button
                  onClick={() => onFlyTo(cr.current_location, 15)}
                  className="w-full bg-slate-800 hover:bg-slate-700 text-cyan-300 border border-cyan-500/30 text-xs font-mono py-1 rounded flex items-center justify-center gap-1.5"
                >
                  <Navigation className="w-3 h-3" />
                  <span>Track Vehicle Location</span>
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
