"use client";

import { useEffect, useImperativeHandle, useRef, useState, forwardRef } from "react";
import * as maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";

export type AtlasMetric = "cases" | "rate_per_100k" | "deaths";

export interface DistrictMetricItem {
  district_code: string;
  name: string;
  province_name: string;
  population: number;
  cases: number | null;
  deaths: number | null;
  rate_per_100k: number | null;
  rank: number | null;
  has_data: boolean;
  missing_months: number;
  cmc_included: boolean;
}

export interface GeoJsonFeatureCollection {
  type: "FeatureCollection";
  features: Array<{
    type: "Feature";
    id: string;
    properties: Record<string, unknown>;
    geometry: {
      type: "MultiPolygon";
      coordinates: number[][][][];
    };
  }>;
}

export interface AtlasMapHandle {
  exportPng: (title: string, subtitle: string) => void;
}

interface AtlasMapProps {
  boundaries: GeoJsonFeatureCollection | null;
  districts: DistrictMetricItem[];
  metric: AtlasMetric;
  selectedCode: string | null;
  noDataLabel: string;
  rankLabel: string;
  onSelectDistrict: (code: string) => void;
}

function getMetricValue(item: DistrictMetricItem, metric: AtlasMetric): number | null {
  if (!item.has_data) return null;
  if (metric === "rate_per_100k") return item.rate_per_100k;
  if (metric === "deaths") return item.deaths;
  return item.cases;
}

function colorForValue(value: number | null, maxValue: number): string {
  if (value === null) return "#cbd5e1"; // Neutral slate for NULL ("No data")
  if (maxValue <= 0) return "#d1fae5";
  const ratio = value / maxValue;
  if (ratio >= 0.75) return "#b91c1c";
  if (ratio >= 0.5) return "#ea580c";
  if (ratio >= 0.25) return "#f59e0b";
  if (ratio >= 0.1) return "#34d399";
  return "#a7f3d0";
}

export const AtlasMap = forwardRef<AtlasMapHandle, AtlasMapProps>(function AtlasMap(
  { boundaries, districts, metric, selectedCode, noDataLabel, rankLabel, onSelectDistrict },
  ref,
) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const [mapReady, setMapReady] = useState(false);
  const [hovered, setHovered] = useState<{
    name: string;
    valueText: string;
    rankText: string;
    x: number;
    y: number;
  } | null>(null);

  const districtsRef = useRef(districts);
  districtsRef.current = districts;
  const metricRef = useRef(metric);
  metricRef.current = metric;
  const onSelectRef = useRef(onSelectDistrict);
  onSelectRef.current = onSelectDistrict;

  useImperativeHandle(ref, () => ({
    exportPng(title: string, subtitle: string) {
      const map = mapRef.current;
      if (!map) return;
      map.triggerRepaint();
      const sourceCanvas = map.getCanvas();
      const out = document.createElement("canvas");
      const headerHeight = 64;
      const footerHeight = 36;
      out.width = sourceCanvas.width;
      out.height = sourceCanvas.height + headerHeight + footerHeight;
      const ctx = out.getContext("2d");
      if (!ctx) return;

      ctx.fillStyle = "#ffffff";
      ctx.fillRect(0, 0, out.width, out.height);
      ctx.fillStyle = "#0f172a";
      ctx.font = "bold 20px sans-serif";
      ctx.fillText(title, 20, 30);
      ctx.fillStyle = "#475569";
      ctx.font = "14px sans-serif";
      ctx.fillText(subtitle, 20, 52);

      ctx.drawImage(sourceCanvas, 0, headerHeight);

      ctx.fillStyle = "#64748b";
      ctx.font = "12px sans-serif";
      ctx.fillText(
        "Dengue Watch Sri Lanka — Historical District Atlas (Grey = No data)",
        20,
        out.height - 14,
      );

      const url = out.toDataURL("image/png");
      const a = document.createElement("a");
      a.href = url;
      a.download = "dengue-watch-sri-lanka-atlas.png";
      a.click();
    },
  }));

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = new maplibregl.Map({
      container: containerRef.current,
      style: {
        version: 8,
        sources: {},
        layers: [
          {
            id: "ocean-bg",
            type: "background",
            paint: { "background-color": "#e2eef8" },
          },
        ],
      },
      center: [80.72, 7.87],
      zoom: 6.45,
      minZoom: 5.5,
      maxZoom: 10,
      attributionControl: false,
      canvasContextAttributes: { preserveDrawingBuffer: true },
    });

    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");

    map.on("load", () => {
      map.addSource("lk-districts", {
        type: "geojson",
        data: { type: "FeatureCollection", features: [] },
      });

      map.addLayer({
        id: "lk-districts-fill",
        type: "fill",
        source: "lk-districts",
        paint: {
          "fill-color": ["coalesce", ["get", "fillColor"], "#cbd5e1"],
          "fill-opacity": 0.9,
        },
      });

      map.addLayer({
        id: "lk-districts-outline",
        type: "line",
        source: "lk-districts",
        paint: {
          "line-color": [
            "case",
            ["==", ["get", "isSelected"], true],
            "#0f172a",
            "#ffffff",
          ],
          "line-width": [
            "case",
            ["==", ["get", "isSelected"], true],
            3,
            1.2,
          ],
        },
      });

      map.on("mousemove", "lk-districts-fill", (e: maplibregl.MapLayerMouseEvent) => {
        map.getCanvas().style.cursor = "pointer";
        const feature = e.features?.[0];
        if (!feature?.properties) return;
        const code = String(feature.properties.code ?? "");
        const match = districtsRef.current.find((d) => d.district_code === code);
        if (!match) return;
        const val = getMetricValue(match, metricRef.current);
        setHovered({
          name: match.name,
          valueText: val === null ? noDataLabel : val.toLocaleString(),
          rankText: match.rank ? `${rankLabel} #${match.rank}` : noDataLabel,
          x: e.point.x,
          y: e.point.y,
        });
      });

      map.on("mouseleave", "lk-districts-fill", () => {
        map.getCanvas().style.cursor = "";
        setHovered(null);
      });

      map.on("click", "lk-districts-fill", (e: maplibregl.MapLayerMouseEvent) => {
        const feature = e.features?.[0];
        const code = feature?.properties?.code;
        if (typeof code === "string") {
          onSelectRef.current(code);
        }
      });

      setMapReady(true);
    });

    mapRef.current = map;
    return () => {
      map.remove();
      mapRef.current = null;
      setMapReady(false);
    };
  }, [noDataLabel, rankLabel]);

  useEffect(() => {
    if (!mapReady || !mapRef.current || !boundaries) return;
    const source = mapRef.current.getSource("lk-districts") as maplibregl.GeoJSONSource | undefined;
    if (!source) return;

    const byCode = new Map(districts.map((d) => [d.district_code, d]));
    const values = districts
      .map((d) => getMetricValue(d, metric))
      .filter((v): v is number => v !== null);
    const maxVal = values.length > 0 ? Math.max(...values) : 1;

    const enriched = {
      type: "FeatureCollection" as const,
      features: boundaries.features.map((f) => {
        const code = String(f.properties.code ?? f.id);
        const item = byCode.get(code);
        const val = item ? getMetricValue(item, metric) : null;
        return {
          ...f,
          properties: {
            ...f.properties,
            code,
            fillColor: colorForValue(val, maxVal),
            isSelected: code === selectedCode,
          },
        };
      }),
    };
    source.setData(enriched as GeoJSON.FeatureCollection);
  }, [mapReady, boundaries, districts, metric, selectedCode]);

  return (
    <div className="relative h-[460px] w-full overflow-hidden rounded-xl border border-slate-200 bg-[#e2eef8]">
      <div ref={containerRef} className="h-full w-full" />

      {hovered && (
        <div
          className="pointer-events-none absolute z-20 rounded-lg border border-slate-200 bg-white/95 px-3 py-2 text-xs shadow-md"
          style={{
            left: Math.min(hovered.x + 12, 260),
            top: Math.max(hovered.y - 54, 10),
          }}
        >
          <div className="font-bold text-slate-900">{hovered.name}</div>
          <div className="mt-0.5 text-slate-700">
            {hovered.valueText} · <span className="text-slate-500">{hovered.rankText}</span>
          </div>
        </div>
      )}

      <div className="absolute bottom-3 left-3 z-10 flex flex-wrap items-center gap-2 rounded-lg border border-slate-200 bg-white/95 px-3 py-2 text-[11px] font-medium text-slate-700 shadow-sm">
        <span className="inline-flex items-center gap-1">
          <span className="h-3 w-3 rounded-sm bg-[#a7f3d0]" /> Low
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="h-3 w-3 rounded-sm bg-[#f59e0b]" /> Moderate
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="h-3 w-3 rounded-sm bg-[#ea580c]" /> High
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="h-3 w-3 rounded-sm bg-[#b91c1c]" /> Peak
        </span>
        <span className="inline-flex items-center gap-1 border-l border-slate-200 pl-2">
          <span className="h-3 w-3 rounded-sm bg-[#cbd5e1]" /> {noDataLabel}
        </span>
      </div>
    </div>
  );
});
