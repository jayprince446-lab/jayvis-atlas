import React, { useState } from "react";
import {
  FileSpreadsheet,
  Search,
  Navigation,
  FileText
} from "lucide-react";
import type { ContractOpportunity } from "../../types";

interface ContractDrawerProps {
  contracts: ContractOpportunity[];
  selectedContract: ContractOpportunity | null;
  onSelectContract: (c: ContractOpportunity) => void;
  onFlyTo: (center: [number, number], zoom: number) => void;
  onGenerateReport: (type: string, id: string) => void;
}

export const ContractDrawer: React.FC<ContractDrawerProps> = ({
  contracts,
  selectedContract,
  onSelectContract,
  onFlyTo,
  onGenerateReport
}) => {
  const [searchTerm, setSearchTerm] = useState("");
  const [selectedTrade, setSelectedTrade] = useState("All");
  const [minBudget, setMinBudget] = useState<number>(0);

  const trades = ["All", "Roofing", "HVAC / Mechanical", "Civil & Roadwork", "Electrical", "Water & Wastewater"];

  const filteredContracts = contracts.filter((c) => {
    const matchesSearch =
      c.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
      c.solicitation_number.toLowerCase().includes(searchTerm.toLowerCase()) ||
      c.city.toLowerCase().includes(searchTerm.toLowerCase()) ||
      c.agency.toLowerCase().includes(searchTerm.toLowerCase());

    const matchesTrade = selectedTrade === "All" || c.category === selectedTrade;
    const matchesBudget = c.estimated_value >= minBudget;

    return matchesSearch && matchesTrade && matchesBudget;
  });

  return (
    <div className="w-full h-full flex flex-col bg-slate-950/90 text-slate-100 border-r border-slate-800/80 overflow-hidden shadow-2xl backdrop-blur-xl">
      {/* Header */}
      <div className="p-4 border-b border-slate-800 bg-slate-900/60 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded bg-emerald-950 border border-emerald-500 flex items-center justify-center text-emerald-300">
            <FileSpreadsheet className="w-4 h-4" />
          </div>
          <div>
            <h3 className="font-bold text-sm text-emerald-300 font-mono">
              PUBLIC PROCUREMENT INTELLIGENCE
            </h3>
            <p className="text-[11px] text-slate-400">
              Federal, State & Municipal Opportunities across South FL
            </p>
          </div>
        </div>

        <span className="text-xs font-mono font-bold bg-emerald-950/80 text-emerald-300 px-2 py-1 rounded border border-emerald-500/40">
          {filteredContracts.length} ACTIVE BIDS
        </span>
      </div>

      {/* Filter Toolbar */}
      <div className="p-3 border-b border-slate-800/60 bg-slate-900/40 space-y-2.5">
        {/* Search */}
        <div className="relative">
          <Search className="w-3.5 h-3.5 absolute left-2.5 top-2.5 text-slate-400" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search solicitations by title, agency, or city..."
            className="w-full bg-slate-900 border border-slate-700 rounded-lg pl-8 pr-3 py-1.5 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-emerald-400"
          />
        </div>

        {/* Trade Badges */}
        <div className="flex items-center gap-1.5 overflow-x-auto pb-1">
          {trades.map((tr) => (
            <button
              key={tr}
              onClick={() => setSelectedTrade(tr)}
              className={`text-[11px] px-2.5 py-1 rounded-md whitespace-nowrap transition-all ${
                selectedTrade === tr
                  ? "bg-emerald-600 text-white font-semibold shadow"
                  : "bg-slate-900 text-slate-400 hover:text-slate-200 border border-slate-800"
              }`}
            >
              {tr}
            </button>
          ))}
        </div>

        {/* Value Filter */}
        <div className="flex items-center justify-between text-xs text-slate-400 pt-1">
          <span>Min Value: ${minBudget ? (minBudget / 1000).toFixed(0) + "k" : "All"}</span>
          <div className="flex gap-1.5">
            {[0, 250000, 500000, 1000000].map((val) => (
              <button
                key={val}
                onClick={() => setMinBudget(val)}
                className={`text-[10px] font-mono px-1.5 py-0.5 rounded ${
                  minBudget === val
                    ? "bg-emerald-950 text-emerald-300 border border-emerald-500"
                    : "bg-slate-900 text-slate-400 hover:text-slate-200"
                }`}
              >
                {val === 0 ? "All" : `$${val / 1000}k+`}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Main List */}
      <div className="flex-1 overflow-y-auto p-3 space-y-2.5">
        {filteredContracts.map((c) => {
          const isSelected = selectedContract?.id === c.id;
          return (
            <div
              key={c.id}
              onClick={() => onSelectContract(c)}
              className={`p-3 rounded-lg border transition-all cursor-pointer ${
                isSelected
                  ? "bg-emerald-950/40 border-emerald-400 ring-1 ring-emerald-400/40 shadow-lg"
                  : "bg-slate-900/70 border-slate-800 hover:border-emerald-500/50 hover:bg-slate-900"
              }`}
            >
              <div className="flex items-start justify-between gap-2 mb-1.5">
                <div className="flex items-center gap-1.5 flex-wrap">
                  <span className="bg-emerald-500/20 text-emerald-300 font-mono text-[10px] px-1.5 py-0.5 rounded font-bold">
                    {c.category}
                  </span>
                  {c.set_aside && c.set_aside !== "None" && (
                    <span className="bg-amber-500/20 text-amber-300 text-[10px] font-mono px-1.5 py-0.5 rounded">
                      {c.set_aside}
                    </span>
                  )}
                </div>
                <div className="text-emerald-400 font-mono font-bold text-sm">
                  {c.estimated_value_formatted}
                </div>
              </div>

              <h4 className="font-bold text-slate-100 text-xs mb-1 line-clamp-2 leading-snug">
                {c.title}
              </h4>

              <div className="text-[11px] text-slate-400 flex items-center gap-2 mb-2">
                <span>{c.agency}</span>
                <span>•</span>
                <span>{c.city}</span>
              </div>

              <div className="text-[10px] text-slate-500 flex items-center justify-between pt-2 border-t border-slate-800/80 font-mono">
                <span>Deadline: {c.deadline.slice(0, 10)}</span>
                <div className="flex gap-2">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onFlyTo(c.coordinates, 14);
                    }}
                    className="text-cyan-400 hover:text-cyan-300 flex items-center gap-1"
                  >
                    <Navigation className="w-3 h-3" />
                    <span>Map</span>
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onGenerateReport("contract", c.id);
                    }}
                    className="text-emerald-400 hover:text-emerald-300 flex items-center gap-1"
                  >
                    <FileText className="w-3 h-3" />
                    <span>Brief</span>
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
