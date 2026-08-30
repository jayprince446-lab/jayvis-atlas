import React, { useState } from "react";
import {
  Building,
  Search,
  FileCheck,
  FileText,
  Navigation
} from "lucide-react";
import type { PropertyRecord } from "../../types";

interface PropertyDrawerProps {
  properties: PropertyRecord[];
  selectedProperty: PropertyRecord | null;
  onSelectProperty: (p: PropertyRecord) => void;
  onFlyTo: (center: [number, number], zoom: number) => void;
  onGenerateReport: (type: string, id: string) => void;
}

export const PropertyDrawer: React.FC<PropertyDrawerProps> = ({
  properties,
  selectedProperty,
  onSelectProperty,
  onFlyTo,
  onGenerateReport
}) => {
  const [searchTerm, setSearchTerm] = useState("");

  const filteredProperties = properties.filter((p) => {
    return (
      p.address.toLowerCase().includes(searchTerm.toLowerCase()) ||
      p.parcel_id.toLowerCase().includes(searchTerm.toLowerCase()) ||
      p.owner_name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      p.city.toLowerCase().includes(searchTerm.toLowerCase())
    );
  });

  return (
    <div className="w-full h-full flex flex-col bg-slate-950/90 text-slate-100 border-r border-slate-800/80 overflow-hidden shadow-2xl backdrop-blur-xl">
      {/* Header */}
      <div className="p-4 border-b border-slate-800 bg-slate-900/60 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded bg-indigo-950 border border-indigo-500 flex items-center justify-center text-indigo-300">
            <Building className="w-4 h-4" />
          </div>
          <div>
            <h3 className="font-bold text-sm text-indigo-300 font-mono">
              PARCEL & PROPERTY INTELLIGENCE
            </h3>
            <p className="text-[11px] text-slate-400">
              Tax Appraiser, Municipal Permits & Flood Hazard Zones
            </p>
          </div>
        </div>

        <span className="text-xs font-mono font-bold bg-indigo-950/80 text-indigo-300 px-2 py-1 rounded border border-indigo-500/40">
          PAIS & BCPA SYNC
        </span>
      </div>

      {/* Search */}
      <div className="p-3 border-b border-slate-800/60 bg-slate-900/40">
        <div className="relative">
          <Search className="w-3.5 h-3.5 absolute left-2.5 top-2.5 text-slate-400" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search address, Folio/Parcel ID, or owner..."
            className="w-full bg-slate-900 border border-slate-700 rounded-lg pl-8 pr-3 py-1.5 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-400"
          />
        </div>
      </div>

      {/* Main List */}
      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {filteredProperties.map((p) => {
          const isSelected = selectedProperty?.id === p.id;
          return (
            <div
              key={p.id}
              onClick={() => onSelectProperty(p)}
              className={`p-3.5 rounded-lg border transition-all cursor-pointer ${
                isSelected
                  ? "bg-indigo-950/40 border-indigo-400 ring-1 ring-indigo-400/40 shadow-lg"
                  : "bg-slate-900/70 border-slate-800 hover:border-indigo-500/50 hover:bg-slate-900"
              }`}
            >
              <div className="flex items-start justify-between gap-2 mb-1.5">
                <span className="font-mono text-indigo-400 text-xs font-bold">
                  Folio: {p.parcel_id}
                </span>
                <span className="bg-slate-800 text-slate-300 font-mono text-[10px] px-1.5 py-0.5 rounded">
                  {p.county}
                </span>
              </div>

              <h4 className="font-bold text-slate-100 text-sm mb-1">{p.address}</h4>
              <div className="text-[11px] text-slate-300 mb-2">
                <span className="text-slate-400">Owner:</span> <strong>{p.owner_name}</strong>
              </div>

              {/* Property Details Grid */}
              <div className="grid grid-cols-2 gap-2 p-2 bg-slate-950/60 rounded border border-slate-800/80 text-[11px] mb-2 font-mono">
                <div>
                  <div className="text-slate-500 text-[10px]">Market Value</div>
                  <div className="text-emerald-400 font-bold">
                    ${(p.market_value / 1000000).toFixed(1)}M
                  </div>
                </div>
                <div>
                  <div className="text-slate-500 text-[10px]">Building Size</div>
                  <div className="text-slate-300">{p.building_sqft.toLocaleString()} sqft</div>
                </div>
                <div>
                  <div className="text-slate-500 text-[10px]">Zoning Code</div>
                  <div className="text-indigo-300">{p.zoning}</div>
                </div>
                <div>
                  <div className="text-slate-500 text-[10px]">FEMA Flood Zone</div>
                  <div className="text-cyan-400">{p.fema_flood_zone.slice(0, 10)}</div>
                </div>
              </div>

              {/* Permit & Violation Counts */}
              <div className="flex items-center justify-between text-[11px] text-slate-400 pt-2 border-t border-slate-800/80">
                <div className="flex items-center gap-1.5">
                  <FileCheck className="w-3.5 h-3.5 text-emerald-400" />
                  <span>{p.permits.length} Permits on File</span>
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onFlyTo(p.coordinates, 15);
                    }}
                    className="text-cyan-400 hover:text-cyan-300 flex items-center gap-1 text-[10px] font-mono"
                  >
                    <Navigation className="w-3 h-3" />
                    <span>Map</span>
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onGenerateReport("property", p.id);
                    }}
                    className="text-indigo-400 hover:text-indigo-300 flex items-center gap-1 text-[10px] font-mono"
                  >
                    <FileText className="w-3 h-3" />
                    <span>Dossier</span>
                  </button>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
