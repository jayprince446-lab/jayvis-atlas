import React, { useEffect, useRef, useState } from "react";
import * as maplibregl from "maplibre-gl";
import type { Map, Marker } from "maplibre-gl";
import type {
  ContractOpportunity,
  PropertyRecord,
  WeatherHazard,
  TrafficIncident,
  JobSite,
  FieldCrew,
  WatchZone
} from "../../types";
import { Compass } from "lucide-react";

interface TacticalMapProps {
  contracts: ContractOpportunity[];
  properties: PropertyRecord[];
  weather: WeatherHazard[];
  traffic: TrafficIncident[];
  jobs: JobSite[];
  crews: FieldCrew[];
  watchzones: WatchZone[];
  activeLayers: {
    weather: boolean;
    contracts: boolean;
    properties: boolean;
    traffic: boolean;
    jobs: boolean;
    watchzones: boolean;
  };
  spatialFocus?: { center: [number, number]; zoom: number } | null;
  highlightIds?: {
    contracts?: string[];
    jobs?: string[];
    properties?: string[];
    weather?: string[];
    traffic?: string[];
  };
  onSelectContract: (c: ContractOpportunity) => void;
  onSelectProperty: (p: PropertyRecord) => void;
  onSelectJob: (j: JobSite) => void;
  onGenerateReport: (type: string, id: string) => void;
}

export const TacticalMap: React.FC<TacticalMapProps> = ({
  contracts,
  properties,
  weather,
  traffic,
  jobs,
  crews,
  watchzones,
  activeLayers,
  spatialFocus,
  highlightIds,
  onSelectContract,
  onSelectProperty,
  onSelectJob
}) => {
  const mapContainer = useRef<HTMLDivElement>(null);
  const map = useRef<Map | null>(null);
  const markersRef = useRef<Marker[]>([]);
  const [mapLoaded, setMapLoaded] = useState(false);
  const [pitch3D, setPitch3D] = useState(true);

  // Initialize Map
  useEffect(() => {
    if (!mapContainer.current || map.current) return;

    const newMap = new maplibregl.Map({
      container: mapContainer.current,
      style: {
        version: 8,
        sources: {
          "carto-dark": {
            type: "raster",
            tiles: [
              "https://a.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}@2x.png",
              "https://b.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}@2x.png",
              "https://c.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}@2x.png"
            ],
            tileSize: 256,
            attribution: '&copy; <a href="https://carto.com/">CARTO</a> &copy; OpenStreetMap'
          }
        },
        layers: [
          {
            id: "carto-dark-layer",
            type: "raster",
            source: "carto-dark",
            minzoom: 0,
            maxzoom: 20
          }
        ]
      },
      center: [-80.20, 25.95],
      zoom: 10,
      pitch: 45,
      bearing: -10
    });

    newMap.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), "top-right");

    newMap.on("load", () => {
      setMapLoaded(true);
    });

    map.current = newMap;

    return () => {
      newMap.remove();
      map.current = null;
    };
  }, []);

  // Handle Spatial Focus Changes (from AI Analyst or selections)
  useEffect(() => {
    if (!map.current || !spatialFocus) return;
    map.current.flyTo({
      center: spatialFocus.center,
      zoom: spatialFocus.zoom,
      pitch: 50,
      speed: 1.4,
      curve: 1.2
    });
  }, [spatialFocus]);

  // Toggle 2D / 3D Pitch
  const toggle3D = () => {
    if (!map.current) return;
    if (pitch3D) {
      map.current.easeTo({ pitch: 0, bearing: 0 });
      setPitch3D(false);
    } else {
      map.current.easeTo({ pitch: 50, bearing: -15 });
      setPitch3D(true);
    }
  };

  // Render Vector Polygons (Storm Cones, Flood Zones, Watch Zones)
  useEffect(() => {
    if (!map.current || !mapLoaded) return;
    const m = map.current;

    // 1. STORM CONE & HAZARD POLYGONS
    if (m.getSource("weather-hazards-src")) {
      m.removeLayer("weather-hazards-fill");
      m.removeLayer("weather-hazards-line");
      m.removeSource("weather-hazards-src");
    }

    if (activeLayers.weather && weather.length > 0) {
      const features = weather
        .filter((w) => w.polygon_coordinates && w.polygon_coordinates.length > 0)
        .map((w) => ({
          type: "Feature",
          properties: {
            id: w.id,
            name: w.name,
            severity: w.severity,
            color: w.type === "hurricane_cone" ? "#f43f5e" : "#0284c7"
          },
          geometry: {
            type: "Polygon",
            coordinates: [w.polygon_coordinates]
          }
        }));

      m.addSource("weather-hazards-src", {
        type: "geojson",
        data: {
          type: "FeatureCollection",
          features: features as any
        }
      });

      m.addLayer({
        id: "weather-hazards-fill",
        type: "fill",
        source: "weather-hazards-src",
        paint: {
          "fill-color": ["get", "color"],
          "fill-opacity": 0.22
        }
      });

      m.addLayer({
        id: "weather-hazards-line",
        type: "line",
        source: "weather-hazards-src",
        paint: {
          "line-color": ["get", "color"],
          "line-width": 2,
          "line-dasharray": [2, 2]
        }
      });
    }

    // 2. WATCH ZONES BUFFER CIRCLES
    if (m.getSource("watchzones-src")) {
      m.removeLayer("watchzones-fill");
      m.removeLayer("watchzones-line");
      m.removeSource("watchzones-src");
    }

    if (activeLayers.watchzones && watchzones.length > 0) {
      const createCircleGeoJSON = (center: [number, number], radiusMiles: number) => {
        const points = 64;
        const coords: [number, number][] = [];
        const km = radiusMiles * 1.60934;
        const distanceX = km / (111.32 * Math.cos((center[1] * Math.PI) / 180));
        const distanceY = km / 110.574;

        for (let i = 0; i < points; i++) {
          const theta = (i / points) * (2 * Math.PI);
          const x = distanceX * Math.cos(theta);
          const y = distanceY * Math.sin(theta);
          coords.push([center[0] + x, center[1] + y]);
        }
        coords.push(coords[0]);
        return coords;
      };

      const wzFeatures = watchzones
        .filter((wz) => wz.center)
        .map((wz) => ({
          type: "Feature",
          properties: { id: wz.id, name: wz.name },
          geometry: {
            type: "Polygon",
            coordinates: [createCircleGeoJSON(wz.center!, wz.radius_miles || 10)]
          }
        }));

      m.addSource("watchzones-src", {
        type: "geojson",
        data: {
          type: "FeatureCollection",
          features: wzFeatures as any
        }
      });

      m.addLayer({
        id: "watchzones-fill",
        type: "fill",
        source: "watchzones-src",
        paint: {
          "fill-color": "#06b6d4",
          "fill-opacity": 0.08
        }
      });

      m.addLayer({
        id: "watchzones-line",
        type: "line",
        source: "watchzones-src",
        paint: {
          "line-color": "#06b6d4",
          "line-width": 1.5,
          "line-dasharray": [4, 3]
        }
      });
    }
  }, [mapLoaded, activeLayers, weather, watchzones]);

  // Render Interactive HTML Markers
  useEffect(() => {
    if (!map.current || !mapLoaded) return;

    // Clear previous markers
    markersRef.current.forEach((m) => m.remove());
    markersRef.current = [];

    // Helper to add marker
    const addMarker = (
      coord: [number, number],
      el: HTMLElement,
      popupHtml?: string
    ) => {
      const marker = new maplibregl.Marker({ element: el })
        .setLngLat(coord)
        .addTo(map.current!);

      if (popupHtml) {
        const popup = new maplibregl.Popup({ offset: 25, closeButton: false }).setHTML(
          popupHtml
        );
        marker.setPopup(popup);
      }
      markersRef.current.push(marker);
    };

    // A. CONTRACT OPPORTUNITIES
    if (activeLayers.contracts) {
      contracts.forEach((c) => {
        const isHighlighted = highlightIds?.contracts?.includes(c.id);
        const el = document.createElement("div");
        el.className = "cursor-pointer group relative flex items-center justify-center";
        el.innerHTML = `
          <div class="w-8 h-8 rounded-full bg-emerald-950/90 border-2 ${
            isHighlighted
              ? "border-emerald-400 ring-4 ring-emerald-400/40 scale-125"
              : "border-emerald-500"
          } flex items-center justify-center shadow-lg transition-transform hover:scale-115">
            <span class="text-xs font-bold text-emerald-300">$</span>
          </div>
          <div class="absolute -bottom-5 bg-slate-950/90 border border-emerald-500/40 text-[10px] px-1.5 py-0.5 rounded text-emerald-300 font-mono whitespace-nowrap shadow">
            ${c.estimated_value_formatted}
          </div>
        `;

        el.addEventListener("click", () => {
          onSelectContract(c);
        });

        addMarker(
          c.coordinates,
          el,
          `
          <div class="p-2.5 max-w-xs text-slate-100 bg-slate-900 border border-emerald-500/50 rounded-lg shadow-xl text-xs font-sans">
            <div class="flex items-center justify-between gap-2 mb-1">
              <span class="bg-emerald-500/20 text-emerald-300 font-mono text-[10px] px-1.5 py-0.5 rounded uppercase font-bold">${
                c.category
              }</span>
              <span class="text-slate-400 text-[10px]">${c.jurisdiction}</span>
            </div>
            <h4 class="font-bold text-slate-100 text-sm mb-1">${c.title}</h4>
            <div class="text-emerald-400 font-mono font-bold text-sm mb-1.5">${
              c.estimated_value_formatted
            }</div>
            <p class="text-slate-300 text-[11px] line-clamp-2 mb-2">${c.description}</p>
          </div>
        `
        );
      });
    }

    // B. CONTRACTOR JOBSITES & CREWS
    if (activeLayers.jobs) {
      jobs.forEach((j) => {
        const isHighlighted = highlightIds?.jobs?.includes(j.id);
        const isHighRisk = j.weather_risk_level === "High" || j.weather_risk_level === "Critical";
        const el = document.createElement("div");
        el.className = "cursor-pointer group relative flex items-center justify-center";
        el.innerHTML = `
          <div class="w-8 h-8 rounded-full ${
            isHighRisk ? "bg-rose-950/90 border-rose-500" : "bg-amber-950/90 border-amber-500"
          } border-2 ${
            isHighlighted ? "ring-4 ring-amber-400/40 scale-125" : ""
          } flex items-center justify-center shadow-lg transition-transform hover:scale-115">
            <span class="text-xs font-bold ${isHighRisk ? "text-rose-300" : "text-amber-300"}">🏗️</span>
          </div>
          <div class="absolute -bottom-5 bg-slate-950/90 border ${
            isHighRisk ? "border-rose-500/40 text-rose-300" : "border-amber-500/40 text-amber-300"
          } text-[10px] px-1.5 py-0.5 rounded font-mono whitespace-nowrap shadow">
            ${j.status}
          </div>
        `;

        el.addEventListener("click", () => {
          onSelectJob(j);
        });

        addMarker(
          j.coordinates,
          el,
          `
          <div class="p-2.5 max-w-xs text-slate-100 bg-slate-900 border ${
            isHighRisk ? "border-rose-500/60" : "border-amber-500/50"
          } rounded-lg shadow-xl text-xs font-sans">
            <div class="flex items-center justify-between gap-2 mb-1">
              <span class="bg-amber-500/20 text-amber-300 font-mono text-[10px] px-1.5 py-0.5 rounded font-bold">${
                j.trade
              }</span>
              <span class="${
                isHighRisk ? "text-rose-400 font-bold" : "text-amber-300"
              } text-[10px]">Risk: ${j.weather_risk_level}</span>
            </div>
            <h4 class="font-bold text-slate-100 text-sm mb-1">${j.project_name}</h4>
            <div class="text-slate-300 text-[11px] mb-1"><strong>Crew:</strong> ${
              j.assigned_crew_name
            }</div>
            ${
              j.weather_impact_summary
                ? `<div class="p-1.5 bg-rose-950/50 border border-rose-800/40 rounded text-rose-200 text-[10px] mb-2">${j.weather_impact_summary}</div>`
                : ""
            }
          </div>
        `
        );
      });

      // Crew Truck Markers
      crews.forEach((cr) => {
        const el = document.createElement("div");
        el.className = "cursor-pointer flex items-center justify-center";
        el.innerHTML = `
          <div class="w-6 h-6 rounded-md bg-cyan-950 border border-cyan-400 flex items-center justify-center shadow">
            <span class="text-[10px]">🚛</span>
          </div>
        `;
        addMarker(
          cr.current_location,
          el,
          `
          <div class="p-2 text-slate-100 bg-slate-900 border border-cyan-500/50 rounded shadow text-xs">
            <div class="font-bold text-cyan-300">${cr.crew_name}</div>
            <div class="text-slate-400 text-[10px]">${cr.vehicle_info} • Lead: ${cr.lead_name}</div>
            <div class="text-emerald-400 text-[10px] font-mono mt-1">Status: ${cr.status}</div>
          </div>
        `
        );
      });
    }

    // C. PROPERTY & PARCELS
    if (activeLayers.properties) {
      properties.forEach((p) => {
        const isHighlighted = highlightIds?.properties?.includes(p.id);
        const el = document.createElement("div");
        el.className = "cursor-pointer group relative flex items-center justify-center";
        el.innerHTML = `
          <div class="w-7 h-7 rounded-lg bg-indigo-950/90 border-2 ${
            isHighlighted ? "border-indigo-400 ring-4 ring-indigo-400/40 scale-125" : "border-indigo-500"
          } flex items-center justify-center shadow-lg transition-transform hover:scale-115">
            <span class="text-xs text-indigo-300">🏢</span>
          </div>
        `;

        el.addEventListener("click", () => {
          onSelectProperty(p);
        });

        addMarker(
          p.coordinates,
          el,
          `
          <div class="p-2.5 max-w-xs text-slate-100 bg-slate-900 border border-indigo-500/50 rounded-lg shadow-xl text-xs font-sans">
            <div class="text-indigo-400 font-mono text-[10px] font-bold">Folio: ${p.parcel_id}</div>
            <h4 class="font-bold text-slate-100 text-sm mb-1">${p.address}</h4>
            <div class="text-slate-300 text-[11px] mb-1"><strong>Owner:</strong> ${p.owner_name}</div>
            <div class="flex items-center gap-2 text-[10px] text-slate-400 mb-2">
              <span>Zoning: ${p.zoning}</span>
              <span>•</span>
              <span class="text-cyan-300 font-mono">Flood: ${p.fema_flood_zone}</span>
            </div>
          </div>
        `
        );
      });
    }

    // D. TRAFFIC INCIDENTS & CAMERAS
    if (activeLayers.traffic) {
      traffic.forEach((tr) => {
        const isClosure = tr.type === "road_closure";
        const el = document.createElement("div");
        el.className = "cursor-pointer group relative flex items-center justify-center";
        el.innerHTML = `
          <div class="w-7 h-7 rounded-full ${
            isClosure ? "bg-rose-950 border-rose-500 animate-pulse" : "bg-amber-950 border-amber-500"
          } border-2 flex items-center justify-center shadow-lg">
            <span class="text-xs">${isClosure ? "⛔" : "⚠️"}</span>
          </div>
        `;

        addMarker(
          tr.coordinates,
          el,
          `
          <div class="p-2.5 max-w-xs text-slate-100 bg-slate-900 border border-rose-500/50 rounded-lg shadow-xl text-xs">
            <div class="flex items-center justify-between text-rose-400 font-bold text-[10px] mb-1">
              <span>${tr.highway}</span>
              <span class="bg-rose-500/20 px-1 py-0.5 rounded font-mono">${tr.severity}</span>
            </div>
            <div class="font-medium text-slate-200 text-xs mb-1">${tr.location_description}</div>
            <div class="text-slate-400 text-[10px] mb-2">${tr.lanes_blocked}</div>
            ${
              tr.camera_nearby
                ? `
              <div class="rounded border border-slate-700 overflow-hidden mb-1">
                <img src="${tr.camera_nearby.snapshot_url}" alt="CCTV" class="w-full h-24 object-cover" />
                <div class="p-1 bg-slate-950 text-[9px] text-slate-400 flex items-center justify-between">
                  <span>${tr.camera_nearby.name}</span>
                  <span class="text-emerald-400 font-mono font-bold">LIVE FEED</span>
                </div>
              </div>
            `
                : ""
            }
          </div>
        `
        );
      });
    }
  }, [
    mapLoaded,
    activeLayers,
    contracts,
    properties,
    jobs,
    crews,
    traffic,
    highlightIds,
    onSelectContract,
    onSelectProperty,
    onSelectJob
  ]);

  return (
    <div className="relative w-full h-full overflow-hidden bg-slate-950">
      {/* MapLibre Canvas Container */}
      <div ref={mapContainer} className="w-full h-full" />

      {/* Floating Tactical Overlay Controls */}
      <div className="absolute top-4 left-4 z-10 flex items-center gap-2">
        <button
          onClick={toggle3D}
          className="hud-panel px-3 py-1.5 rounded text-xs font-mono font-semibold text-cyan-400 hover:text-cyan-300 hover:border-cyan-400 flex items-center gap-1.5 transition-all shadow"
        >
          <Compass className="w-3.5 h-3.5" />
          {pitch3D ? "3D TACTICAL (45°)" : "2D PLAN VIEW"}
        </button>

        <div className="hud-panel px-3 py-1.5 rounded text-xs font-mono text-slate-300 flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-emerald-400 animate-ping" />
          <span>S. FLORIDA OPS CENTER</span>
        </div>
      </div>

      {/* Map Legend Overlay */}
      <div className="absolute bottom-6 left-4 z-10 hud-panel p-2.5 rounded-lg text-xs space-y-1.5 border border-slate-800 shadow-2xl backdrop-blur-md">
        <div className="text-[10px] font-mono uppercase tracking-wider text-slate-400 font-bold mb-1">
          Tactical Symbols
        </div>
        <div className="flex items-center gap-2 text-slate-300">
          <span className="w-3 h-3 rounded-full bg-emerald-500 flex items-center justify-center text-[8px] font-bold text-slate-950">
            $
          </span>
          <span>Government Solicitations</span>
        </div>
        <div className="flex items-center gap-2 text-slate-300">
          <span className="w-3 h-3 rounded-full bg-amber-500 flex items-center justify-center text-[8px]">
            🏗️
          </span>
          <span>Contractor Job Sites</span>
        </div>
        <div className="flex items-center gap-2 text-slate-300">
          <span className="w-3 h-3 rounded bg-indigo-500 flex items-center justify-center text-[8px]">
            🏢
          </span>
          <span>Parcel & Permit Records</span>
        </div>
        <div className="flex items-center gap-2 text-slate-300">
          <span className="w-3 h-3 rounded-full bg-rose-500 flex items-center justify-center text-[8px]">
            ⛔
          </span>
          <span>FL511 Closures & CCTV</span>
        </div>
        <div className="flex items-center gap-2 text-slate-300">
          <span className="w-3 h-1.5 rounded bg-rose-500/50 border border-rose-400" />
          <span>NOAA Hurricane Cone / Flood</span>
        </div>
      </div>
    </div>
  );
};
