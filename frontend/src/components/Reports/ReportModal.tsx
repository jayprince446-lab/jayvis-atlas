import React, { useState, useEffect } from "react";
import {
  FileText,
  Copy,
  Printer,
  Check,
  X
} from "lucide-react";

interface ReportModalProps {
  isOpen: boolean;
  onClose: () => void;
  reportType: string;
  targetId: string;
}

export const ReportModal: React.FC<ReportModalProps> = ({
  isOpen,
  onClose,
  reportType,
  targetId
}) => {
  const [loading, setLoading] = useState(false);
  const [reportData, setReportData] = useState<{
    title: string;
    generated_at: string;
    content_markdown: string;
  } | null>(null);
  const [copied, setCopied] = useState(false);
  const [activeReportId, setActiveReportId] = useState(targetId || "cnt-001");
  const [activeType, setActiveType] = useState(reportType || "contract");

  const sampleReports = [
    { type: "contract", id: "cnt-001", label: "Pembroke Pines City Center HVAC & Roof RFP" },
    { type: "contract", id: "cnt-005", label: "Homestead ARB Hangar Roof (USACE / USAF)" },
    { type: "property", id: "prop-001", label: "1200 Brickell Ave (PAIS Property Dossier)" },
    { type: "property", id: "prop-003", label: "401 E Las Olas Blvd (BCPA Property Dossier)" }
  ];

  useEffect(() => {
    if (!isOpen) return;
    fetchReport(activeType, activeReportId);
  }, [isOpen, activeType, activeReportId]);

  const fetchReport = async (type: string, id: string) => {
    setLoading(true);
    try {
      const endpoint =
        type === "contract" ? `/api/reports/contract/${id}` : `/api/reports/property/${id}`;
      const res = await fetch(endpoint);
      if (res.ok) {
        const data = await res.json();
        setReportData(data);
      }
    } catch (err) {
      console.error("Failed to load report", err);
    } finally {
      setLoading(false);
    }
  };

  const handleCopy = () => {
    if (!reportData) return;
    navigator.clipboard.writeText(reportData.content_markdown);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handlePrint = () => {
    window.print();
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black/85 backdrop-blur-md z-50 flex items-center justify-center p-4">
      <div className="w-full max-w-4xl bg-slate-900 border border-cyan-500/40 rounded-xl shadow-2xl overflow-hidden flex flex-col max-h-[90vh]">
        {/* Header */}
        <div className="p-4 border-b border-slate-800 bg-slate-950 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded bg-cyan-950 border border-cyan-400 flex items-center justify-center text-cyan-300">
              <FileText className="w-4 h-4" />
            </div>
            <div>
              <h3 className="font-bold text-sm text-cyan-300 font-mono">
                JAYVIS INTELLIGENCE BRIEF GENERATOR
              </h3>
              <p className="text-[11px] text-slate-400">
                Exportable contractor site dossiers, risk assessments & bid research packets
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={handleCopy}
              className="bg-slate-800 hover:bg-slate-700 text-cyan-300 px-3 py-1.5 rounded text-xs font-mono flex items-center gap-1.5 border border-slate-700 transition-all"
            >
              {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
              <span>{copied ? "COPIED" : "COPY MARKDOWN"}</span>
            </button>

            <button
              onClick={handlePrint}
              className="bg-cyan-600 hover:bg-cyan-500 text-white px-3 py-1.5 rounded text-xs font-mono font-bold flex items-center gap-1.5 shadow transition-all"
            >
              <Printer className="w-3.5 h-3.5" />
              <span>PRINT / PDF</span>
            </button>

            <button
              onClick={onClose}
              className="text-slate-400 hover:text-white p-1 rounded hover:bg-slate-800 transition-all"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Report Selector Pills */}
        <div className="px-4 py-2 bg-slate-950/60 border-b border-slate-800 flex items-center gap-2 overflow-x-auto">
          <span className="text-[10px] font-mono text-slate-400 uppercase font-bold shrink-0">
            Quick Briefs:
          </span>
          {sampleReports.map((sr) => (
            <button
              key={sr.id}
              onClick={() => {
                setActiveType(sr.type);
                setActiveReportId(sr.id);
              }}
              className={`text-xs px-2.5 py-1 rounded whitespace-nowrap font-sans transition-all ${
                activeReportId === sr.id
                  ? "bg-cyan-900/80 border border-cyan-400 text-cyan-200 font-medium shadow"
                  : "bg-slate-900 text-slate-400 hover:text-slate-200 border border-slate-800"
              }`}
            >
              {sr.label}
            </button>
          ))}
        </div>

        {/* Report Content Body */}
        <div className="flex-1 overflow-y-auto p-6 bg-slate-950 text-slate-100">
          {loading ? (
            <div className="h-64 flex flex-col items-center justify-center text-cyan-400 font-mono text-xs animate-pulse">
              <span className="w-8 h-8 border-2 border-cyan-400 border-t-transparent rounded-full animate-spin mb-3" />
              <span>SYNTHESIZING GEOSPATIAL DOSSIER...</span>
            </div>
          ) : reportData ? (
            <div className="max-w-3xl mx-auto bg-slate-900/90 p-6 rounded-xl border border-slate-800 text-xs leading-relaxed space-y-4 shadow-xl">
              <div className="whitespace-pre-wrap font-sans text-slate-200 leading-relaxed prose prose-invert prose-sm max-w-none">
                {reportData.content_markdown}
              </div>
            </div>
          ) : (
            <div className="text-center text-slate-500 py-12">No report data available.</div>
          )}
        </div>
      </div>
    </div>
  );
};
