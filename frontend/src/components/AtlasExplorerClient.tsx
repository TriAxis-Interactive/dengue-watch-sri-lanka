"use client";

import { useEffect, useRef, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Link, type AppLocale } from "@/i18n/routing";
import {
  AtlasMap,
  type AtlasMapHandle,
  type AtlasMetric,
  type DistrictMetricItem,
  type GeoJsonFeatureCollection,
} from "./AtlasMap";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

const COMPARE_COLORS = ["#0b7f65", "#dc2626", "#2563eb"] as const;

interface YearSummary {
  year: number;
  national_cases: number;
  national_deaths: number;
  districts_with_data: number;
  is_partial_year: boolean;
  milestone: { year: number; label: string; kind: string } | null;
}

interface CompareDistrictSeries {
  district_code: string;
  name: string;
  population: number;
  latest_cases: number | null;
  latest_rate_per_100k: number | null;
  trend: Array<{ year: number; cases: number | null; rate_per_100k: number | null }>;
  seasonality: Array<{ month: number; month_label: string; avg_cases: number | null }>;
}

export function AtlasExplorerClient() {
  const t = useTranslations("atlas");
  const locale = useLocale() as AppLocale;
  const mapRef = useRef<AtlasMapHandle | null>(null);

  const [years, setYears] = useState<YearSummary[]>([]);
  const [year, setYear] = useState<number>(2026);
  const [playing, setPlaying] = useState(false);
  const [metric, setMetric] = useState<AtlasMetric>("rate_per_100k");
  const [boundaries, setBoundaries] = useState<GeoJsonFeatureCollection | null>(null);
  const [districts, setDistricts] = useState<DistrictMetricItem[]>([]);
  const [nationalCases, setNationalCases] = useState<number>(0);
  const [nationalDeaths, setNationalDeaths] = useState<number>(0);
  const [sourceNote, setSourceNote] = useState<string>("");
  const [selectedCode, setSelectedCode] = useState<string>("LK-11");
  const [compareCodes, setCompareCodes] = useState<string[]>(["LK-11", "LK-12"]);
  const [compareData, setCompareData] = useState<CompareDistrictSeries[] | null>(null);
  const [apiOffline, setApiOffline] = useState(false);

  // Load boundaries & years overview once per locale
  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const [yearsRes, boundsRes] = await Promise.all([
          fetch(`${API_BASE_URL}/api/v1/atlas/years?lang=${locale}`),
          fetch(`${API_BASE_URL}/api/v1/geography/boundaries?level=district&lang=${locale}`),
        ]);
        if (!active) return;
        if (!yearsRes.ok || !boundsRes.ok) {
          setApiOffline(true);
          return;
        }
        const yearsJson = await yearsRes.json();
        const boundsJson = await boundsRes.json();
        setYears(yearsJson.years ?? []);
        setSourceNote(yearsJson.source_note ?? "");
        setBoundaries(boundsJson);
        setApiOffline(false);
      } catch {
        if (active) setApiOffline(true);
      }
    })();
    return () => {
      active = false;
    };
  }, [locale]);

  // Load cases whenever year, metric, or locale changes
  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const res = await fetch(
          `${API_BASE_URL}/api/v1/atlas/cases?year=${year}&metric=${metric}&lang=${locale}`,
        );
        if (!active || !res.ok) return;
        const data = await res.json();
        setDistricts(data.districts ?? []);
        setNationalCases(data.national_cases ?? 0);
        setNationalDeaths(data.national_deaths ?? 0);
        setSourceNote(data.source_note ?? "");
        setApiOffline(false);
      } catch {
        if (active) setApiOffline(true);
      }
    })();
    return () => {
      active = false;
    };
  }, [year, metric, locale]);

  // Play/Pause year slider animation
  useEffect(() => {
    if (!playing) return;
    const timer = window.setInterval(() => {
      setYear((prev) => (prev >= 2026 ? 2010 : prev + 1));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [playing]);

  async function runCompare(codesToRun: string[]) {
    if (codesToRun.length < 2 || codesToRun.length > 3) return;
    try {
      const res = await fetch(
        `${API_BASE_URL}/api/v1/atlas/compare?codes=${codesToRun.join(",")}&from_year=2010&lang=${locale}`,
      );
      if (!res.ok) return;
      const json = await res.json();
      setCompareData(json.districts ?? null);
    } catch {
      // ignore offline
    }
  }

  function toggleCompareCode(code: string) {
    setCompareCodes((prev) => {
      if (prev.includes(code)) {
        return prev.filter((c) => c !== code);
      }
      if (prev.length >= 3) {
        return [...prev.slice(1), code];
      }
      return [...prev, code];
    });
  }

  const selectedDistrict =
    districts.find((d) => d.district_code === selectedCode) ?? districts[0] ?? null;

  const currentYearSummary = years.find((y) => y.year === year);

  // Merge trend series for compare LineChart
  const compareChartRows =
    compareData && compareData[0]
      ? compareData[0].trend.map((pt, idx) => {
          const row: Record<string, number | string | null> = { year: pt.year };
          for (const series of compareData) {
            row[series.district_code] = series.trend[idx]?.rate_per_100k ?? null;
          }
          return row;
        })
      : [];

  return (
    <div className="space-y-6">
      <header className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-3xl">
            <h1 className="text-2xl font-bold text-slate-900 sm:text-3xl">{t("title")}</h1>
            <p className="mt-2 text-sm text-slate-600">{t("subtitle")}</p>
          </div>
          <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-1 text-xs font-semibold">
            <span className="rounded-md bg-brand-600 px-3 py-1.5 text-white">
              {t("modeHistorical")}
            </span>
            <span
              title="Deferred to Phase 10"
              className="cursor-not-allowed px-3 py-1.5 text-slate-400"
            >
              {t("modeForecast")}
            </span>
          </div>
        </div>

        {apiOffline && (
          <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
            {t("offlineFallback")}
          </div>
        )}

        {/* Controls Bar: Metric Switcher + Year Slider + Play/Pause + Exports */}
        <div className="mt-6 grid gap-4 border-t border-slate-100 pt-5 lg:grid-cols-12 lg:items-center">
          <div className="flex flex-wrap gap-2 lg:col-span-4">
            {(
              [
                ["rate_per_100k", t("metricRate")],
                ["cases", t("metricCases")],
                ["deaths", t("metricDeaths")],
              ] as const
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setMetric(key)}
                className={`min-h-[38px] rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  metric === key
                    ? "bg-brand-600 text-white shadow-sm"
                    : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          <div className="flex items-center gap-3 lg:col-span-5">
            <button
              type="button"
              onClick={() => setPlaying((p) => !p)}
              className="min-h-[38px] min-w-[76px] rounded-lg border border-brand-600 bg-brand-50 px-3 py-1.5 text-xs font-semibold text-brand-700 hover:bg-brand-100"
            >
              {playing ? t("pause") : t("play")}
            </button>
            <div className="flex-1">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-700">
                <span>
                  {t("yearLabel")}: <span className="text-brand-700">{year}</span>
                </span>
                {currentYearSummary?.milestone && (
                  <span className="rounded bg-amber-100 px-2 py-0.5 text-[11px] text-amber-900">
                    {currentYearSummary.milestone.label}
                  </span>
                )}
              </div>
              <input
                type="range"
                aria-label="Year slider"
                min={2010}
                max={2026}
                step={1}
                value={year}
                onChange={(e) => {
                  setPlaying(false);
                  setYear(Number(e.target.value));
                }}
                className="mt-1 w-full accent-brand-600"
              />
            </div>
          </div>

          <div className="flex flex-wrap justify-end gap-2 lg:col-span-3">
            <a
              href={`${API_BASE_URL}/api/v1/atlas/export.csv?year=${year}&lang=${locale}`}
              download
              className="inline-flex min-h-[38px] items-center rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              {t("downloadCsv")}
            </a>
            <button
              type="button"
              onClick={() =>
                mapRef.current?.exportPng(
                  `Dengue Watch Sri Lanka — ${year}`,
                  `Metric: ${metric} | National Cases: ${nationalCases.toLocaleString()}`,
                )
              }
              className="inline-flex min-h-[38px] items-center rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              {t("downloadPng")}
            </button>
          </div>
        </div>
      </header>

      {/* Main Split: Interactive MapLibre Choropleth + Selected District Panel */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="space-y-3 lg:col-span-7">
          <AtlasMap
            ref={mapRef}
            boundaries={boundaries}
            districts={districts}
            metric={metric}
            selectedCode={selectedCode}
            noDataLabel={t("noData")}
            rankLabel={t("rank")}
            onSelectDistrict={(code) => setSelectedCode(code)}
          />
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-white px-4 py-3 text-xs text-slate-600">
            <div>
              <span className="font-semibold text-slate-900">{t("nationalCases")}:</span>{" "}
              {nationalCases.toLocaleString()} ·{" "}
              <span className="font-semibold text-slate-900">{t("nationalDeaths")}:</span>{" "}
              {nationalDeaths.toLocaleString()}
            </div>
            <div className="text-[11px] text-slate-500">{sourceNote}</div>
          </div>
        </div>

        <aside className="space-y-4 lg:col-span-5">
          {selectedDistrict && (
            <div className="rounded-2xl border border-brand-100 bg-white p-5 shadow-sm">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-brand-700">
                    {selectedDistrict.province_name} · {selectedDistrict.district_code}
                  </p>
                  <h2 className="mt-1 text-xl font-bold text-slate-900">
                    {selectedDistrict.name}
                  </h2>
                </div>
                {selectedDistrict.rank && (
                  <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-bold text-slate-800">
                    {t("rank")} #{selectedDistrict.rank}
                  </span>
                )}
              </div>

              <dl className="mt-4 grid grid-cols-3 gap-3 text-center">
                <div className="rounded-xl bg-slate-50 p-3">
                  <dt className="text-[11px] text-slate-500">{t("metricCases")}</dt>
                  <dd className="mt-1 text-base font-bold text-slate-900">
                    {selectedDistrict.cases !== null
                      ? selectedDistrict.cases.toLocaleString()
                      : t("noData")}
                  </dd>
                </div>
                <div className="rounded-xl bg-slate-50 p-3">
                  <dt className="text-[11px] text-slate-500">{t("ratePer100k")}</dt>
                  <dd className="mt-1 text-base font-bold text-brand-700">
                    {selectedDistrict.rate_per_100k !== null
                      ? selectedDistrict.rate_per_100k.toFixed(1)
                      : t("noData")}
                  </dd>
                </div>
                <div className="rounded-xl bg-slate-50 p-3">
                  <dt className="text-[11px] text-slate-500">{t("metricDeaths")}</dt>
                  <dd className="mt-1 text-base font-bold text-slate-900">
                    {selectedDistrict.deaths !== null ? selectedDistrict.deaths : t("noData")}
                  </dd>
                </div>
              </dl>

              <Link
                href={`/atlas/${selectedDistrict.district_code}`}
                className="mt-4 inline-flex min-h-[42px] w-full items-center justify-center rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700"
              >
                {t("openDetail")}
              </Link>
            </div>
          )}

          {/* Ranked District List with Compare Checkboxes */}
          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="max-h-[260px] overflow-y-auto">
              <table className="w-full text-left text-xs">
                <thead className="sticky top-0 bg-white text-[11px] uppercase text-slate-500">
                  <tr className="border-b border-slate-200">
                    <th className="py-2 pr-2">#</th>
                    <th className="py-2 pr-2">District</th>
                    <th className="py-2 pr-2 text-right">{t("metricCases")}</th>
                    <th className="py-2 pr-2 text-right">/100k</th>
                    <th className="py-2 text-center">Cmp</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {districts.map((d) => {
                    const isSelected = d.district_code === selectedCode;
                    const inCompare = compareCodes.includes(d.district_code);
                    return (
                      <tr
                        key={d.district_code}
                        onClick={() => setSelectedCode(d.district_code)}
                        className={`cursor-pointer ${
                          isSelected ? "bg-brand-50/80 font-semibold" : "hover:bg-slate-50"
                        }`}
                      >
                        <td className="py-2 pr-2 text-slate-500">{d.rank ?? "—"}</td>
                        <td className="py-2 pr-2 text-slate-900">{d.name}</td>
                        <td className="py-2 pr-2 text-right text-slate-800">
                          {d.cases !== null ? d.cases.toLocaleString() : t("noData")}
                        </td>
                        <td className="py-2 pr-2 text-right text-slate-700">
                          {d.rate_per_100k !== null ? d.rate_per_100k.toFixed(1) : "—"}
                        </td>
                        <td
                          className="py-2 text-center"
                          onClick={(e) => e.stopPropagation()}
                        >
                          <input
                            type="checkbox"
                            aria-label={`Compare ${d.name}`}
                            checked={inCompare}
                            onChange={() => toggleCompareCode(d.district_code)}
                            className="h-4 w-4 accent-brand-600"
                          />
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </aside>
      </div>

      {/* Compare 2–3 Districts Side by Side */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-bold text-slate-900">{t("compareTitle")}</h2>
            <p className="text-xs text-slate-600">{t("compareHint")}</p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {compareCodes.map((code) => (
              <span
                key={code}
                className="rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700"
              >
                {code}
              </span>
            ))}
            <button
              type="button"
              disabled={compareCodes.length < 2}
              onClick={() => runCompare(compareCodes)}
              className="min-h-[38px] rounded-lg bg-brand-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
            >
              {t("compareButton")}
            </button>
            {compareData && (
              <button
                type="button"
                onClick={() => setCompareData(null)}
                className="min-h-[38px] rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700"
              >
                {t("clearCompare")}
              </button>
            )}
          </div>
        </div>

        {compareData && compareChartRows.length > 0 && (
          <div className="mt-5 h-[280px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={compareChartRows}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="year" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend />
                {compareData.map((series, idx) => (
                  <Line
                    key={series.district_code}
                    type="monotone"
                    dataKey={series.district_code}
                    name={`${series.name} (${t("ratePer100k")})`}
                    stroke={COMPARE_COLORS[idx % COMPARE_COLORS.length]}
                    strokeWidth={2.5}
                    connectNulls={false}
                    dot={{ r: 3 }}
                  />
                ))}
              </LineChart>
            </ResponsiveContainer>
          </div>
        )}
      </section>
    </div>
  );
}
