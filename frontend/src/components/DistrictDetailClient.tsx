"use client";

import { useEffect, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Link, type AppLocale } from "@/i18n/routing";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

interface DistrictDetailData {
  snapshot: {
    district_code: string;
    name: string;
    province_name: string;
    population: number;
    area_km2: number;
    urban_share_pct: number;
    latest_year: number;
    cases_ytd: number | null;
    deaths_ytd: number | null;
    rate_per_100k: number | null;
    national_rank: number | null;
    cmc_rollup_note: string | null;
  };
  trend: Array<{
    year: number;
    cases: number | null;
    deaths: number | null;
    rate_per_100k: number | null;
    has_data: boolean;
    missing_months: number;
    milestone_label: string | null;
  }>;
  seasonality: Array<{
    month: number;
    month_label: string;
    avg_cases: number | null;
  }>;
  moh_hotspots: Array<{
    moh_code: string;
    name: string;
    is_cmc: boolean;
    year: number;
    cases: number | null;
    rate_per_100k: number | null;
  }>;
  climate_overlay: Array<{
    month: number;
    month_label: string;
    avg_cases: number | null;
    rainfall_mm: number | null;
    temp_c: number | null;
    humidity_pct: number | null;
  }>;
  breeding_site_profile: {
    total_verified_reports: number;
    status_note: string;
    top_categories: Array<{
      category: string;
      label: string;
      verified_reports: number;
    }>;
  };
  contacts: Array<{
    contact_type: string;
    name: string;
    phone: string;
    address: string;
  }>;
  local_advice: {
    season_label: string;
    actions: string[];
    active_campaigns: string[];
  };
  source_note: string;
}

export function DistrictDetailClient({ code }: { code: string }) {
  const t = useTranslations("atlas");
  const locale = useLocale() as AppLocale;
  const [data, setData] = useState<DistrictDetailData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const res = await fetch(
          `${API_BASE_URL}/api/v1/atlas/districts/${encodeURIComponent(code)}?from_year=2010&lang=${locale}`,
        );
        if (!active) return;
        if (!res.ok) {
          setError("District data could not be loaded.");
          return;
        }
        setData(await res.json());
        setError(null);
      } catch {
        if (active) setError(t("offlineFallback"));
      }
    })();
    return () => {
      active = false;
    };
  }, [code, locale, t]);

  if (error) {
    return (
      <div className="space-y-4">
        <Link href="/atlas" className="text-sm font-semibold text-brand-700 hover:underline">
          ← {t("backToAtlas")}
        </Link>
        <div className="rounded-2xl border border-amber-200 bg-amber-50 p-6 text-sm text-amber-900">
          {error}
        </div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-8 text-sm text-slate-500">
        Loading {code.toUpperCase()}...
      </div>
    );
  }

  const { snapshot } = data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link href="/atlas" className="text-sm font-semibold text-brand-700 hover:underline">
          ← {t("backToAtlas")}
        </Link>
        <a
          href={`${API_BASE_URL}/api/v1/atlas/export.csv?codes=${snapshot.district_code}&lang=${locale}`}
          download
          className="inline-flex min-h-[38px] items-center rounded-lg border border-slate-300 bg-white px-3.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
        >
          {t("downloadCsv")}
        </a>
      </div>

      {/* Block 1: District Snapshot */}
      <section className="rounded-2xl border border-brand-100 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-brand-700">
              {snapshot.province_name} · {snapshot.district_code}
            </p>
            <h1 className="mt-1 text-2xl font-bold text-slate-900 sm:text-3xl">
              {snapshot.name}
            </h1>
          </div>
          {snapshot.national_rank && (
            <span className="rounded-full bg-brand-50 px-3.5 py-1.5 text-xs font-bold text-brand-700">
              {t("rank")} #{snapshot.national_rank} / 25
            </span>
          )}
        </div>

        <dl className="mt-5 grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
          <div className="rounded-xl bg-slate-50 p-3.5">
            <dt className="text-xs text-slate-500">{t("population")}</dt>
            <dd className="mt-1 text-base font-bold text-slate-900">
              {snapshot.population.toLocaleString()}
            </dd>
          </div>
          <div className="rounded-xl bg-slate-50 p-3.5">
            <dt className="text-xs text-slate-500">{t("area")}</dt>
            <dd className="mt-1 text-base font-bold text-slate-900">
              {snapshot.area_km2.toLocaleString()} km²
            </dd>
          </div>
          <div className="rounded-xl bg-slate-50 p-3.5">
            <dt className="text-xs text-slate-500">{t("urbanShare")}</dt>
            <dd className="mt-1 text-base font-bold text-slate-900">
              {snapshot.urban_share_pct}%
            </dd>
          </div>
          <div className="rounded-xl bg-slate-50 p-3.5">
            <dt className="text-xs text-slate-500">
              {t("casesThisYear", { year: snapshot.latest_year })}
            </dt>
            <dd className="mt-1 text-base font-bold text-slate-900">
              {snapshot.cases_ytd !== null ? snapshot.cases_ytd.toLocaleString() : t("noData")}
            </dd>
          </div>
          <div className="rounded-xl bg-slate-50 p-3.5">
            <dt className="text-xs text-slate-500">{t("ratePer100k")}</dt>
            <dd className="mt-1 text-base font-bold text-brand-700">
              {snapshot.rate_per_100k !== null ? snapshot.rate_per_100k.toFixed(1) : t("noData")}
            </dd>
          </div>
          <div className="rounded-xl bg-slate-50 p-3.5">
            <dt className="text-xs text-slate-500">{t("metricDeaths")}</dt>
            <dd className="mt-1 text-base font-bold text-slate-900">
              {snapshot.deaths_ytd !== null ? snapshot.deaths_ytd : t("noData")}
            </dd>
          </div>
        </dl>

        {snapshot.cmc_rollup_note && (
          <p className="mt-4 rounded-lg border border-sky-200 bg-sky-50 px-3.5 py-2 text-xs text-sky-900">
            {snapshot.cmc_rollup_note}
          </p>
        )}
      </section>

      {/* Block 2 & Block 3: Yearly Trend & Monsoon Seasonality */}
      <div className="grid gap-6 lg:grid-cols-12">
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-7">
          <h2 className="text-base font-bold text-slate-900">{t("blockTrend")}</h2>
          <div className="mt-4 h-[260px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.trend}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="year" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="cases" name={t("metricCases")} fill="#0b7f65" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-5">
          <h2 className="text-base font-bold text-slate-900">{t("blockSeasonality")}</h2>
          <div className="mt-4 h-[260px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.seasonality}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month_label" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Area
                  type="monotone"
                  dataKey="avg_cases"
                  name={t("avgCases")}
                  stroke="#0f9f7d"
                  fill="#d5f5eb"
                  strokeWidth={2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>

      {/* Block 4 & Block 5: MOH Hotspots & Climate Overlay */}
      <div className="grid gap-6 lg:grid-cols-12">
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-5">
          <h2 className="text-base font-bold text-slate-900">{t("blockHotspots")}</h2>
          {data.moh_hotspots.length === 0 ? (
            <p className="mt-3 text-sm text-slate-500">{t("noData")}</p>
          ) : (
            <ul className="mt-4 space-y-3">
              {data.moh_hotspots.map((moh) => (
                <li
                  key={moh.moh_code}
                  className="flex items-center justify-between gap-2 rounded-xl border border-slate-100 bg-slate-50 px-3.5 py-2.5 text-sm"
                >
                  <div>
                    <div className="font-semibold text-slate-900">{moh.name}</div>
                    {moh.is_cmc && (
                      <span className="mt-0.5 inline-block rounded bg-brand-100 px-2 py-0.5 text-[10px] font-bold text-brand-700">
                        {t("cmcBadge")}
                      </span>
                    )}
                  </div>
                  <div className="text-right">
                    <div className="font-bold text-slate-900">
                      {moh.cases !== null ? moh.cases.toLocaleString() : t("noData")}
                    </div>
                    {moh.rate_per_100k !== null && (
                      <div className="text-[11px] text-slate-500">
                        {moh.rate_per_100k.toFixed(1)} / 100k
                      </div>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-7">
          <h2 className="text-base font-bold text-slate-900">{t("blockClimate")}</h2>
          <div className="mt-4 h-[260px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={data.climate_overlay}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month_label" tick={{ fontSize: 11 }} />
                <YAxis yAxisId="left" tick={{ fontSize: 11 }} />
                <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Bar
                  yAxisId="left"
                  dataKey="rainfall_mm"
                  name={t("rainfall")}
                  fill="#93c5fd"
                  radius={[3, 3, 0, 0]}
                />
                <Line
                  yAxisId="right"
                  type="monotone"
                  dataKey="avg_cases"
                  name={t("avgCases")}
                  stroke="#dc2626"
                  strokeWidth={2.5}
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>

      {/* Block 6, 7 & 8: Breeding Profile, Contacts, and Local Advice */}
      <div className="grid gap-6 lg:grid-cols-3">
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-base font-bold text-slate-900">{t("blockBreeding")}</h2>
          <p className="mt-2 text-xs text-slate-600">{data.breeding_site_profile.status_note}</p>
          <ul className="mt-4 space-y-2">
            {data.breeding_site_profile.top_categories.map((cat) => (
              <li
                key={cat.category}
                className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 text-xs"
              >
                <span className="font-medium text-slate-800">{cat.label}</span>
                <span className="font-bold text-slate-600">{cat.verified_reports}</span>
              </li>
            ))}
          </ul>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-base font-bold text-slate-900">{t("blockContacts")}</h2>
          <ul className="mt-3 space-y-3">
            {data.contacts.map((c, idx) => (
              <li key={idx} className="rounded-xl bg-slate-50 p-3 text-xs">
                <div className="font-semibold text-slate-900">{c.name}</div>
                <div className="mt-1 text-slate-600">{c.address}</div>
                <a
                  href={`tel:${c.phone.replace(/\s+/g, "")}`}
                  className="mt-1.5 inline-block font-bold text-brand-700 hover:underline"
                >
                  {c.phone}
                </a>
              </li>
            ))}
          </ul>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-base font-bold text-slate-900">{t("blockAdvice")}</h2>
          <p className="mt-1 text-xs font-semibold text-brand-700">
            {data.local_advice.season_label}
          </p>
          <ul className="mt-3 list-disc space-y-2 pl-4 text-xs text-slate-700">
            {data.local_advice.actions.map((action, idx) => (
              <li key={idx}>{action}</li>
            ))}
          </ul>
          <div className="mt-4 border-t border-slate-100 pt-3">
            {data.local_advice.active_campaigns.map((camp, idx) => (
              <p key={idx} className="text-xs font-medium text-slate-800">
                • {camp}
              </p>
            ))}
          </div>
        </section>
      </div>

      <p className="text-xs text-slate-500">{data.source_note}</p>
    </div>
  );
}
