import { useState, useEffect } from "react";
import { TopNav } from "./components/Navigation/TopNav";
import { TacticalMap } from "./components/Map/TacticalMap";
import { AnalystDrawer } from "./components/AIAnalyst/AnalystDrawer";
import { ContractDrawer } from "./components/Contracts/ContractDrawer";
import { PropertyDrawer } from "./components/Property/PropertyDrawer";
import { OperationsDrawer } from "./components/Operations/OperationsDrawer";
import { WatchZoneDrawer } from "./components/WatchZones/WatchZoneDrawer";
import { LayerController } from "./components/Layers/LayerController";
import { ReportModal } from "./components/Reports/ReportModal";
import type {
  ContractOpportunity,
  PropertyRecord,
  WeatherHazard,
  TrafficIncident,
  JobSite,
  FieldCrew,
  WatchZone,
  AlertEvent,
  AnalystQueryResult
} from "./types";
import { ChevronLeft, ChevronRight } from "lucide-react";

export function App() {
  // Navigation & Drawer State
  const [activeTab, setActiveTab] = useState<
    "analyst" | "contracts" | "properties" | "operations" | "watchzones" | "layers"
  >("analyst");
  const [drawerOpen, setDrawerOpen] = useState(true);

  // Data Stores
  const [contracts, setContracts] = useState<ContractOpportunity[]>([]);
  const [properties, setProperties] = useState<PropertyRecord[]>([]);
  const [weather, setWeather] = useState<WeatherHazard[]>([]);
  const [traffic, setTraffic] = useState<TrafficIncident[]>([]);
  const [jobs, setJobs] = useState<JobSite[]>([]);
  const [crews, setCrews] = useState<FieldCrew[]>([]);
  const [watchzones, setWatchzones] = useState<WatchZone[]>([]);
  const [alerts, setAlerts] = useState<AlertEvent[]>([]);

  // Selection & Focus
  const [selectedContract, setSelectedContract] = useState<ContractOpportunity | null>(null);
  const [selectedProperty, setSelectedProperty] = useState<PropertyRecord | null>(null);
  const [selectedJob, setSelectedJob] = useState<JobSite | null>(null);
  const [spatialFocus, setSpatialFocus] = useState<{ center: [number, number]; zoom: number } | null>(
    null
  );
  const [highlightIds, setHighlightIds] = useState<{
    contracts?: string[];
    jobs?: string[];
    properties?: string[];
    weather?: string[];
    traffic?: string[];
  }>({});

  // AI Analyst State
  const [analystLoading, setAnalystLoading] = useState(false);
  const [lastAnalystResult, setLastAnalystResult] = useState<AnalystQueryResult | null>(null);

  // Report Modal State
  const [reportModalOpen, setReportModalOpen] = useState(false);
  const [reportType, setReportType] = useState("contract");
  const [reportTargetId, setReportTargetId] = useState("cnt-001");

  // Layer Visibility
  const [activeLayers, setActiveLayers] = useState({
    weather: true,
    contracts: true,
    properties: true,
    traffic: true,
    jobs: true,
    watchzones: true
  });

  // Fetch Initial Data from Backend
  useEffect(() => {
    fetchInitialData();
  }, []);

  const fetchInitialData = async () => {
    try {
      const [cntRes, propRes, wxRes, trfRes, jobsRes, crewsRes, wzRes, altRes] = await Promise.all([
        fetch("/api/contracts").then((r) => r.json()),
        fetch("/api/properties").then((r) => r.json()),
        fetch("/api/weather").then((r) => r.json()),
        fetch("/api/traffic").then((r) => r.json()),
        fetch("/api/operations/jobs").then((r) => r.json()),
        fetch("/api/operations/crews").then((r) => r.json()),
        fetch("/api/watchzones").then((r) => r.json()),
        fetch("/api/alerts").then((r) => r.json())
      ]);

      setContracts(cntRes);
      setProperties(propRes);
      setWeather(wxRes);
      setTraffic(trfRes);
      setJobs(jobsRes);
      setCrews(crewsRes);
      setWatchzones(wzRes);
      setAlerts(altRes);
    } catch (err) {
      console.error("Failed to load initial Atlas datasets", err);
    }
  };

  // Run AI Analyst Query
  const handleExecuteAnalystQuery = async (query: string) => {
    setAnalystLoading(true);
    try {
      const res = await fetch("/api/analyst/query", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query })
      });
      if (res.ok) {
        const result: AnalystQueryResult = await res.json();
        setLastAnalystResult(result);
        if (result.spatial_focus) {
          setSpatialFocus(result.spatial_focus);
        }
        if (result.highlight_ids) {
          setHighlightIds(result.highlight_ids);
        }
      }
    } catch (err) {
      console.error("AI analyst error", err);
    } finally {
      setAnalystLoading(false);
    }
  };

  // Create Watch Zone
  const handleCreateWatchZone = async (newWz: Partial<WatchZone>) => {
    try {
      const res = await fetch("/api/watchzones", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(newWz)
      });
      if (res.ok) {
        const saved = await res.json();
        setWatchzones((prev) => [...prev, saved]);
        // Refetch alerts
        const altRes = await fetch("/api/alerts").then((r) => r.json());
        setAlerts(altRes);
      }
    } catch (err) {
      console.error("Error creating watch zone", err);
    }
  };

  // Dismiss Alert
  const handleDismissAlert = async (id: string) => {
    try {
      await fetch(`/api/alerts/${id}/dismiss`, { method: "POST" });
      setAlerts((prev) => prev.filter((a) => a.id !== id));
    } catch (err) {
      console.error("Error dismissing alert", err);
    }
  };

  // FlyTo Helper
  const handleFlyTo = (center: [number, number], zoom: number) => {
    setSpatialFocus({ center, zoom });
  };

  // Open Report Modal
  const handleOpenReport = (type: string, id: string) => {
    setReportType(type);
    setReportTargetId(id);
    setReportModalOpen(true);
  };

  // Layer Toggle
  const handleToggleLayer = (layer: keyof typeof activeLayers) => {
    setActiveLayers((prev) => ({ ...prev, [layer]: !prev[layer] }));
  };

  // Calculate Total Pipeline
  const totalPipelineVal = contracts.reduce((acc, c) => acc + (c.estimated_value || 0), 0);
  const formattedPipeline = `$${(totalPipelineVal / 1000000).toFixed(1)}M`;

  return (
    <div className="w-screen h-screen flex flex-col bg-slate-950 text-slate-100 overflow-hidden font-sans select-none">
      {/* Top Telemetry & HUD Bar */}
      <TopNav
        activeTab={activeTab}
        setActiveTab={(tab) => {
          setActiveTab(tab);
          setDrawerOpen(true);
        }}
        unreadAlertsCount={alerts.length}
        totalPipelineValue={formattedPipeline}
        activeJobsCount={jobs.length}
        onOpenReportModal={() => handleOpenReport("contract", "cnt-001")}
      />

      {/* Main Command Center Body */}
      <div className="flex-1 relative flex overflow-hidden">
        {/* Left Intelligence Drawer */}
        <div
          className={`relative z-20 h-full transition-all duration-300 ease-in-out ${
            drawerOpen ? "w-96 md:w-[420px]" : "w-0"
          }`}
        >
          {drawerOpen && (
            <div className="w-full h-full">
              {activeTab === "analyst" && (
                <AnalystDrawer
                  onExecuteQuery={handleExecuteAnalystQuery}
                  loading={analystLoading}
                  lastResult={lastAnalystResult}
                  onFlyTo={handleFlyTo}
                  onGenerateReport={handleOpenReport}
                />
              )}

              {activeTab === "contracts" && (
                <ContractDrawer
                  contracts={contracts}
                  selectedContract={selectedContract}
                  onSelectContract={(c) => {
                    setSelectedContract(c);
                    handleFlyTo(c.coordinates, 15);
                  }}
                  onFlyTo={handleFlyTo}
                  onGenerateReport={handleOpenReport}
                />
              )}

              {activeTab === "properties" && (
                <PropertyDrawer
                  properties={properties}
                  selectedProperty={selectedProperty}
                  onSelectProperty={(p) => {
                    setSelectedProperty(p);
                    handleFlyTo(p.coordinates, 16);
                  }}
                  onFlyTo={handleFlyTo}
                  onGenerateReport={handleOpenReport}
                />
              )}

              {activeTab === "operations" && (
                <OperationsDrawer
                  jobs={jobs}
                  crews={crews}
                  selectedJob={selectedJob}
                  onSelectJob={(j) => {
                    setSelectedJob(j);
                    handleFlyTo(j.coordinates, 15);
                  }}
                  onFlyTo={handleFlyTo}
                />
              )}

              {activeTab === "watchzones" && (
                <WatchZoneDrawer
                  watchzones={watchzones}
                  alerts={alerts}
                  onCreateWatchZone={handleCreateWatchZone}
                  onDismissAlert={handleDismissAlert}
                  onFlyTo={handleFlyTo}
                />
              )}

              {activeTab === "layers" && (
                <LayerController
                  activeLayers={activeLayers}
                  onToggleLayer={handleToggleLayer}
                  counts={{
                    weather: weather.length,
                    contracts: contracts.length,
                    properties: properties.length,
                    traffic: traffic.length,
                    jobs: jobs.length,
                    watchzones: watchzones.length
                  }}
                />
              )}
            </div>
          )}

          {/* Drawer Collapse Button */}
          <button
            onClick={() => setDrawerOpen(!drawerOpen)}
            className="absolute -right-7 top-1/2 -translate-y-1/2 w-7 h-14 bg-slate-900 border border-l-0 border-slate-700 rounded-r-md flex items-center justify-center text-slate-400 hover:text-cyan-400 hover:bg-slate-800 shadow-xl transition-all z-30"
          >
            {drawerOpen ? <ChevronLeft className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
          </button>
        </div>

        {/* 3D / 2.5D Interactive Map Canvas */}
        <div className="flex-1 h-full relative">
          <TacticalMap
            contracts={contracts}
            properties={properties}
            weather={weather}
            traffic={traffic}
            jobs={jobs}
            crews={crews}
            watchzones={watchzones}
            activeLayers={activeLayers}
            spatialFocus={spatialFocus}
            highlightIds={highlightIds}
            onSelectContract={(c) => {
              setSelectedContract(c);
              setActiveTab("contracts");
              setDrawerOpen(true);
            }}
            onSelectProperty={(p) => {
              setSelectedProperty(p);
              setActiveTab("properties");
              setDrawerOpen(true);
            }}
            onSelectJob={(j) => {
              setSelectedJob(j);
              setActiveTab("operations");
              setDrawerOpen(true);
            }}
            onGenerateReport={handleOpenReport}
          />
        </div>
      </div>

      {/* Site Dossier & Brief Modal */}
      <ReportModal
        isOpen={reportModalOpen}
        onClose={() => setReportModalOpen(false)}
        reportType={reportType}
        targetId={reportTargetId}
      />
    </div>
  );
}

export default App;
