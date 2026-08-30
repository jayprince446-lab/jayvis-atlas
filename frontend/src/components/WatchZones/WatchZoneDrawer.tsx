import React, { useState } from "react";
import {
  BellRing,
  Plus,
  CheckCircle,
  Navigation,
  Radar
} from "lucide-react";
import type { WatchZone, AlertEvent } from "../../types";

interface WatchZoneDrawerProps {
  watchzones: WatchZone[];
  alerts: AlertEvent[];
  onCreateWatchZone: (wz: Partial<WatchZone>) => Promise<void>;
  onDismissAlert: (id: string) => Promise<void>;
  onFlyTo: (center: [number, number], zoom: number) => void;
}

export const WatchZoneDrawer: React.FC<WatchZoneDrawerProps> = ({
  watchzones,
  alerts,
  onCreateWatchZone,
  onDismissAlert,
  onFlyTo
}) => {
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newZoneName, setNewZoneName] = useState("");
  const [newZoneDesc, setNewZoneDesc] = useState("");
  const [selectedCity, setSelectedCity] = useState("Pembroke Pines");
  const [newRadius, setNewRadius] = useState(15);
  const [minValue, setMinValue] = useState(100000);

  const cityCoords: Record<string, [number, number]> = {
    "Pembroke Pines": [-80.3015, 26.0078],
    "Miami": [-80.1918, 25.7617],
    "Fort Lauderdale": [-80.1384, 26.1194],
    "West Palm Beach": [-80.0531, 26.7136],
    "Homestead": [-80.4776, 25.4687]
  };

  const handleCreateZone = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newZoneName.trim()) return;

    await onCreateWatchZone({
      id: `wz-custom-${Date.now()}`,
      name: newZoneName,
      description: newZoneDesc || `Auto-monitoring around ${selectedCity} (${newRadius} mi)`,
      geometry_type: "circle",
      center: cityCoords[selectedCity] || [-80.20, 26.00],
      radius_miles: newRadius,
      trigger_rules: {
        min_contract_value: minValue,
        track_solicitations: true,
        track_weather_hazards: true,
        track_road_closures: true,
        track_permits: true
      },
      created_at: new Date().toISOString(),
      active: true,
      total_alerts: 0
    });

    setShowCreateModal(false);
    setNewZoneName("");
    setNewZoneDesc("");
  };

  return (
    <div className="w-full h-full flex flex-col bg-slate-950/90 text-slate-100 border-r border-slate-800/80 overflow-hidden shadow-2xl backdrop-blur-xl">
      {/* Header */}
      <div className="p-4 border-b border-slate-800 bg-slate-900/60 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded bg-rose-950 border border-rose-500 flex items-center justify-center text-rose-300">
            <BellRing className="w-4 h-4" />
          </div>
          <div>
            <h3 className="font-bold text-sm text-rose-300 font-mono">
              WATCH ZONES & ALERT ENGINE
            </h3>
            <p className="text-[11px] text-slate-400">
              Autonomous spatial monitoring & event notifications
            </p>
          </div>
        </div>

        <button
          onClick={() => setShowCreateModal(true)}
          className="bg-rose-600 hover:bg-rose-500 text-white px-2.5 py-1 rounded text-xs font-mono font-bold flex items-center gap-1 shadow"
        >
          <Plus className="w-3.5 h-3.5" />
          <span>NEW ZONE</span>
        </button>
      </div>

      {/* Main Content */}
      <div className="flex-1 overflow-y-auto p-3 space-y-4">
        {/* Active Alert Feed */}
        <div>
          <div className="text-[11px] font-mono text-slate-400 uppercase tracking-wider font-bold mb-2 flex items-center justify-between">
            <span>Live Incident & Match Feed ({alerts.length})</span>
            <span className="text-rose-400 animate-pulse text-[10px]">● REALTIME</span>
          </div>

          <div className="space-y-2.5">
            {alerts.length === 0 ? (
              <div className="p-4 rounded-lg bg-slate-900/40 border border-slate-800 text-center text-slate-500 text-xs font-mono">
                No active unacknowledged alerts.
              </div>
            ) : (
              alerts.map((a) => (
                <div
                  key={a.id}
                  className={`p-3 rounded-lg border text-xs space-y-1.5 transition-all ${
                    a.severity === "High"
                      ? "bg-rose-950/40 border-rose-500/50 shadow-md"
                      : "bg-amber-950/30 border-amber-500/40"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="bg-rose-500/20 text-rose-300 font-mono text-[9px] px-1.5 py-0.5 rounded font-bold uppercase">
                      {a.category} • {a.severity}
                    </span>
                    <span className="text-slate-500 text-[10px] font-mono">
                      {a.timestamp.slice(11, 16)} UTC
                    </span>
                  </div>

                  <h5 className="font-bold text-slate-100 text-xs leading-snug">{a.title}</h5>
                  <p className="text-slate-300 text-[11px] leading-tight">{a.details}</p>
                  <div className="text-slate-400 text-[10px] font-mono">
                    Zone: <em>{a.watch_zone_name}</em>
                  </div>

                  <div className="flex items-center justify-between pt-1.5 border-t border-slate-800/80 font-mono text-[10px]">
                    <button
                      onClick={() => onFlyTo(a.coordinates, 14)}
                      className="text-cyan-400 hover:text-cyan-300 flex items-center gap-1"
                    >
                      <Navigation className="w-3 h-3" />
                      <span>Focus on Map</span>
                    </button>
                    <button
                      onClick={() => onDismissAlert(a.id)}
                      className="text-slate-400 hover:text-slate-200 flex items-center gap-1"
                    >
                      <CheckCircle className="w-3 h-3 text-emerald-400" />
                      <span>Acknowledge</span>
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Configured Watch Zones */}
        <div className="pt-2 border-t border-slate-800">
          <div className="text-[11px] font-mono text-slate-400 uppercase tracking-wider font-bold mb-2">
            Active Geofenced Territories ({watchzones.length})
          </div>

          <div className="space-y-2">
            {watchzones.map((wz) => (
              <div
                key={wz.id}
                className="p-3 rounded-lg bg-slate-900/70 border border-slate-800 hover:border-cyan-500/50 space-y-1.5"
              >
                <div className="flex items-center justify-between">
                  <span className="font-bold text-cyan-300 text-xs">{wz.name}</span>
                  <span className="text-[10px] font-mono bg-cyan-950 text-cyan-300 px-1.5 py-0.5 rounded border border-cyan-500/30">
                    {wz.radius_miles} mi radius
                  </span>
                </div>
                <p className="text-slate-400 text-[11px]">{wz.description}</p>
                <div className="flex items-center justify-between text-[10px] font-mono text-slate-500 pt-1">
                  <span>Triggers: Min ${((wz.trigger_rules.min_contract_value || 0) / 1000).toFixed(0)}k</span>
                  {wz.center && (
                    <button
                      onClick={() => onFlyTo(wz.center!, 11)}
                      className="text-cyan-400 hover:text-cyan-300"
                    >
                      View Territory
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Create Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="w-full max-w-md bg-slate-900 border border-cyan-500/40 rounded-xl p-5 shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="font-bold text-sm text-cyan-300 font-mono flex items-center gap-2">
                <Radar className="w-4 h-4 text-cyan-400" />
                CREATE GEOFENCED WATCH ZONE
              </h3>
              <button
                onClick={() => setShowCreateModal(false)}
                className="text-slate-400 hover:text-white text-xs"
              >
                ✕
              </button>
            </div>

            <form onSubmit={handleCreateZone} className="space-y-3 text-xs">
              <div>
                <label className="block text-slate-300 mb-1 font-medium">Zone Name</label>
                <input
                  type="text"
                  value={newZoneName}
                  onChange={(e) => setNewZoneName(e.target.value)}
                  placeholder="e.g. West Palm Beach Expansion Territory"
                  className="w-full bg-slate-950 border border-slate-700 rounded p-2 text-slate-100 focus:outline-none focus:border-cyan-400"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 mb-1 font-medium">Center Territory</label>
                  <select
                    value={selectedCity}
                    onChange={(e) => setSelectedCity(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-700 rounded p-2 text-slate-100 focus:outline-none focus:border-cyan-400"
                  >
                    {Object.keys(cityCoords).map((city) => (
                      <option key={city} value={city}>
                        {city}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 mb-1 font-medium">Radius (Miles)</label>
                  <input
                    type="number"
                    value={newRadius}
                    onChange={(e) => setNewRadius(Number(e.target.value))}
                    min={5}
                    max={100}
                    className="w-full bg-slate-950 border border-slate-700 rounded p-2 text-slate-100 focus:outline-none focus:border-cyan-400"
                  />
                </div>
              </div>

              <div>
                <label className="block text-slate-300 mb-1 font-medium">
                  Minimum Bid Value Threshold ($)
                </label>
                <input
                  type="number"
                  value={minValue}
                  onChange={(e) => setMinValue(Number(e.target.value))}
                  step={25000}
                  className="w-full bg-slate-950 border border-slate-700 rounded p-2 text-slate-100 focus:outline-none focus:border-cyan-400"
                />
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-slate-800">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="px-3 py-1.5 rounded bg-slate-800 text-slate-300 hover:bg-slate-700 font-mono"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-1.5 rounded bg-cyan-600 hover:bg-cyan-500 text-white font-mono font-bold shadow"
                >
                  Deploy Watch Zone
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
