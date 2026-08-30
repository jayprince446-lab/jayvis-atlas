import React from "react";
import {
  Layers,
  CloudRain,
  FileSpreadsheet,
  Building,
  AlertTriangle,
  HardHat,
  BellRing,
  Check
} from "lucide-react";

interface LayerControllerProps {
  activeLayers: {
    weather: boolean;
    contracts: boolean;
    properties: boolean;
    traffic: boolean;
    jobs: boolean;
    watchzones: boolean;
  };
  onToggleLayer: (layer: keyof LayerControllerProps["activeLayers"]) => void;
  counts: {
    weather: number;
    contracts: number;
    properties: number;
    traffic: number;
    jobs: number;
    watchzones: number;
  };
}

export const LayerController: React.FC<LayerControllerProps> = ({
  activeLayers,
  onToggleLayer,
  counts
}) => {
  const layerDefs = [
    {
      key: "weather" as const,
      label: "NOAA Storm Cones & Radar",
      desc: "Tropical Cyclone 09L track, wind radii & NWS coastal flood warnings",
      icon: CloudRain,
      color: "text-rose-400 border-rose-500/40 bg-rose-950/40",
      count: counts.weather
    },
    {
      key: "contracts" as const,
      label: "Government Procurement Bids",
      desc: "SAM.gov, Florida VBS, Miami-Dade, Broward & Palm Beach tenders",
      icon: FileSpreadsheet,
      color: "text-emerald-400 border-emerald-500/40 bg-emerald-950/40",
      count: counts.contracts
    },
    {
      key: "properties" as const,
      label: "Parcels & Municipal Permits",
      desc: "Property appraiser data, zoning, FEMA flood zones & permit history",
      icon: Building,
      color: "text-indigo-400 border-indigo-500/40 bg-indigo-950/40",
      count: counts.properties
    },
    {
      key: "traffic" as const,
      label: "FL511 Road Closures & CCTV",
      desc: "Live highway closures, flood surge choke points & FDOT traffic cameras",
      icon: AlertTriangle,
      color: "text-amber-400 border-amber-500/40 bg-amber-950/40",
      count: counts.traffic
    },
    {
      key: "jobs" as const,
      label: "Contractor Jobs & Field Crews",
      desc: "Active jobsites, field trucks, crane equipment & weather exposure risk",
      icon: HardHat,
      color: "text-cyan-400 border-cyan-500/40 bg-cyan-950/40",
      count: counts.jobs
    },
    {
      key: "watchzones" as const,
      label: "Geofenced Watch Zones",
      desc: "Active monitoring territory buffers and trigger boundaries",
      icon: BellRing,
      color: "text-purple-400 border-purple-500/40 bg-purple-950/40",
      count: counts.watchzones
    }
  ];

  return (
    <div className="w-full h-full flex flex-col bg-slate-950/90 text-slate-100 border-r border-slate-800/80 overflow-hidden shadow-2xl backdrop-blur-xl">
      {/* Header */}
      <div className="p-4 border-b border-slate-800 bg-slate-900/60 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded bg-slate-800 border border-slate-700 flex items-center justify-center text-cyan-400">
            <Layers className="w-4 h-4" />
          </div>
          <div>
            <h3 className="font-bold text-sm text-cyan-300 font-mono">
              GEOSPATIAL LAYER STACK
            </h3>
            <p className="text-[11px] text-slate-400">
              Toggle tactical overlays and telemetry streams
            </p>
          </div>
        </div>
      </div>

      {/* Layer Toggles */}
      <div className="flex-1 overflow-y-auto p-3 space-y-2.5">
        {layerDefs.map((layer) => {
          const isActive = activeLayers[layer.key];
          const Icon = layer.icon;
          return (
            <div
              key={layer.key}
              onClick={() => onToggleLayer(layer.key)}
              className={`p-3 rounded-lg border transition-all cursor-pointer select-none ${
                isActive
                  ? `${layer.color} border-l-4 shadow-md`
                  : "bg-slate-900/40 border-slate-800/80 text-slate-400 opacity-60 hover:opacity-80"
              }`}
            >
              <div className="flex items-center justify-between mb-1">
                <div className="flex items-center gap-2">
                  <Icon className="w-4 h-4" />
                  <span className="font-bold text-xs text-slate-100">{layer.label}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-900 border border-slate-800 text-slate-300">
                    {layer.count} items
                  </span>
                  <div
                    className={`w-4 h-4 rounded flex items-center justify-center ${
                      isActive ? "bg-cyan-500 text-slate-950" : "bg-slate-800 text-transparent"
                    }`}
                  >
                    <Check className="w-3 h-3 stroke-[3]" />
                  </div>
                </div>
              </div>
              <p className="text-[11px] text-slate-400 leading-snug pl-6">{layer.desc}</p>
            </div>
          );
        })}
      </div>
    </div>
  );
};
