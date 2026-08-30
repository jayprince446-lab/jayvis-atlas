import React, { useState } from "react";
import {
  Bot,
  Send,
  Sparkles,
  ShieldCheck,
  ExternalLink,
  Navigation
} from "lucide-react";
import type { AnalystQueryResult } from "../../types";

interface AnalystDrawerProps {
  onExecuteQuery: (query: string) => Promise<void>;
  loading: boolean;
  lastResult: AnalystQueryResult | null;
  onFlyTo: (center: [number, number], zoom: number) => void;
  onGenerateReport: (type: string, id: string) => void;
}

const PRESET_QUERIES = [
  "What government repair opportunities are within 40 miles of Pembroke Pines?",
  "Which active jobs may be affected by tomorrow's storms?",
  "Inspect parcel records and permits for 1200 Brickell Ave",
  "Show current road closures and traffic cameras on I-95"
];

export const AnalystDrawer: React.FC<AnalystDrawerProps> = ({
  onExecuteQuery,
  loading,
  lastResult,
  onFlyTo,
  onGenerateReport
}) => {
  const [inputQuery, setInputQuery] = useState("");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputQuery.trim() || loading) return;
    onExecuteQuery(inputQuery);
  };

  const handlePresetClick = (q: string) => {
    setInputQuery(q);
    onExecuteQuery(q);
  };

  return (
    <div className="w-full h-full flex flex-col bg-slate-950/90 text-slate-100 border-r border-slate-800/80 overflow-hidden shadow-2xl backdrop-blur-xl">
      {/* Header */}
      <div className="p-4 border-b border-slate-800 bg-slate-900/60 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded bg-cyan-950 border border-cyan-400 flex items-center justify-center text-cyan-300">
            <Bot className="w-4 h-4" />
          </div>
          <div>
            <h3 className="font-bold text-sm text-cyan-300 font-mono">
              AI OPERATIONS ANALYST
            </h3>
            <p className="text-[11px] text-slate-400">
              Autonomous spatial reasoning & citation-backed intelligence
            </p>
          </div>
        </div>

        <div className="flex items-center gap-1.5 px-2 py-0.5 rounded bg-emerald-950/80 border border-emerald-500/40 text-[10px] font-mono text-emerald-300">
          <ShieldCheck className="w-3 h-3 text-emerald-400" />
          <span>VERIFIED TOOLS</span>
        </div>
      </div>

      {/* Query Bar */}
      <div className="p-3 border-b border-slate-800/60 bg-slate-900/30">
        <form onSubmit={handleSubmit} className="relative">
          <input
            type="text"
            value={inputQuery}
            onChange={(e) => setInputQuery(e.target.value)}
            placeholder="Ask Jayvis (e.g. 'Bids within 40 mi of Pembroke Pines')..."
            className="w-full bg-slate-900 border border-cyan-500/30 rounded-lg pl-3 pr-10 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-cyan-400 focus:ring-1 focus:ring-cyan-400"
          />
          <button
            type="submit"
            disabled={loading || !inputQuery.trim()}
            className="absolute right-1.5 top-1.5 bottom-1.5 px-2.5 bg-cyan-600 hover:bg-cyan-500 disabled:bg-slate-800 text-white rounded text-xs flex items-center justify-center transition-all"
          >
            {loading ? (
              <span className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin" />
            ) : (
              <Send className="w-3.5 h-3.5" />
            )}
          </button>
        </form>

        {/* Suggested Queries Pills */}
        <div className="mt-2.5">
          <div className="text-[10px] font-mono text-slate-400 uppercase tracking-wider mb-1 flex items-center gap-1">
            <Sparkles className="w-3 h-3 text-cyan-400" />
            <span>Suggested Operations Prompts</span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {PRESET_QUERIES.map((q, idx) => (
              <button
                key={idx}
                onClick={() => handlePresetClick(q)}
                className="text-[11px] bg-slate-900/90 hover:bg-slate-800 border border-slate-800 hover:border-cyan-500/40 text-slate-300 hover:text-cyan-300 px-2 py-1 rounded text-left transition-all"
              >
                {q}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Response Area */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {loading && (
          <div className="p-4 rounded-lg bg-slate-900/60 border border-cyan-500/30 space-y-2 animate-pulse">
            <div className="flex items-center gap-2 text-cyan-400 text-xs font-mono">
              <span className="w-2 h-2 rounded-full bg-cyan-400 animate-ping" />
              <span>EXECUTING SPATIAL REASONING ENGINE...</span>
            </div>
            <div className="h-3 bg-slate-800 rounded w-3/4" />
            <div className="h-3 bg-slate-800 rounded w-1/2" />
          </div>
        )}

        {lastResult && !loading && (
          <div className="space-y-4">
            {/* Tool Execution Badge */}
            <div className="flex items-center justify-between p-2 rounded bg-slate-900 border border-slate-800 text-[11px] font-mono">
              <div className="flex items-center gap-2">
                <span className="text-slate-400">Tool Invoked:</span>
                <span className="text-cyan-400 font-bold bg-cyan-950/80 px-1.5 py-0.5 rounded border border-cyan-500/30">
                  {lastResult.tool_invoked}
                </span>
              </div>
              {lastResult.spatial_focus && (
                <button
                  onClick={() =>
                    onFlyTo(
                      lastResult.spatial_focus!.center,
                      lastResult.spatial_focus!.zoom
                    )
                  }
                  className="flex items-center gap-1 text-cyan-400 hover:text-cyan-300 font-bold"
                >
                  <Navigation className="w-3 h-3" />
                  <span>Fly To Focus</span>
                </button>
              )}
            </div>

            {/* Markdown Body */}
            <div className="prose prose-invert prose-sm max-w-none text-xs text-slate-200 leading-relaxed bg-slate-900/70 p-3.5 rounded-lg border border-slate-800 space-y-2 whitespace-pre-wrap font-sans">
              {lastResult.response_markdown}
            </div>

            {/* Suggested Action Buttons */}
            {lastResult.suggested_actions && lastResult.suggested_actions.length > 0 && (
              <div className="p-3 rounded-lg bg-cyan-950/30 border border-cyan-500/30 space-y-2">
                <div className="text-[11px] font-mono text-cyan-300 font-bold uppercase tracking-wider">
                  Recommended Workflow Actions
                </div>
                <div className="flex flex-col gap-1.5">
                  {lastResult.suggested_actions.map((act, idx) => (
                    <button
                      key={idx}
                      onClick={() => {
                        if (act.toLowerCase().includes("brief") || act.toLowerCase().includes("pdf")) {
                          onGenerateReport("contract", "cnt-001");
                        } else {
                          handlePresetClick(act);
                        }
                      }}
                      className="text-left bg-cyan-900/40 hover:bg-cyan-800/60 border border-cyan-500/40 text-cyan-200 hover:text-white px-2.5 py-1.5 rounded text-xs flex items-center justify-between transition-all"
                    >
                      <span>⚡ {act}</span>
                      <ExternalLink className="w-3 h-3 text-cyan-400" />
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* Evidence & Source Attribution Cards */}
            {lastResult.citations && lastResult.citations.length > 0 && (
              <div className="space-y-2 pt-2 border-t border-slate-800">
                <div className="text-[10px] font-mono uppercase tracking-wider text-slate-400 font-bold flex items-center gap-1.5">
                  <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
                  <span>Evidence & Source Attribution ({lastResult.citations.length})</span>
                </div>
                <div className="space-y-1.5">
                  {lastResult.citations.map((c, idx) => (
                    <div
                      key={idx}
                      className="p-2 rounded bg-slate-900/80 border border-slate-800 text-[11px] flex flex-col gap-1"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-slate-200">{c.source_name}</span>
                        <span
                          className={`font-mono text-[9px] px-1 py-0.2 rounded font-bold ${
                            c.data_mode === "LIVE"
                              ? "bg-emerald-950 text-emerald-400 border border-emerald-500/40"
                              : "bg-blue-950 text-blue-400 border border-blue-500/40"
                          }`}
                        >
                          {c.data_mode}
                        </span>
                      </div>
                      <div className="flex items-center justify-between text-slate-400 text-[10px]">
                        <span>Agency: {c.source_agency}</span>
                        <span>Confidence: {(c.confidence_score * 100).toFixed(0)}%</span>
                      </div>
                      <div className="text-slate-500 text-[9px] font-mono">
                        Retrieved: {c.retrieval_timestamp.slice(0, 19)} UTC
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {!lastResult && !loading && (
          <div className="h-64 flex flex-col items-center justify-center text-center text-slate-500 p-4">
            <Bot className="w-12 h-12 text-slate-700 mb-2" />
            <div className="font-mono text-xs text-slate-400 mb-1">AI ANALYST READY</div>
            <div className="text-xs max-w-xs text-slate-500">
              Select a prompt above or ask any natural-language question about South Florida tenders, parcels, weather hazards, or contractor crews.
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
