"use client";

import { useState } from "react";
import { useLocale } from "next-intl";
import type { AppLocale } from "@/i18n/routing";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

const RED_FLAGS = [
  "Severe abdominal pain or persistent vomiting",
  "Bleeding from gums, nose, vomit, or black stools",
  "Cold clammy skin, drowsiness, restlessness, or fainting",
  "Very little or no urine for 6+ hours",
  "Difficulty breathing, or feeling worse as fever settles",
] as const;

interface Facility {
  district_code: string;
  contact_type: string;
  name: string;
  phone: string;
  address: string;
  distance_km: number | null;
}

export function CareFinderWidget() {
  const locale = useLocale() as AppLocale;
  const [checkedFlags, setCheckedFlags] = useState<string[]>([]);
  const [feverDays, setFeverDays] = useState(0);
  const [facilities, setFacilities] = useState<Facility[]>([]);
  const [loading, setLoading] = useState(false);

  const hasRedFlag = checkedFlags.length > 0;

  function toggleFlag(flag: string) {
    setCheckedFlags((prev) =>
      prev.includes(flag) ? prev.filter((item) => item !== flag) : [...prev, flag],
    );
  }

  async function lookupByCoords(lat: number, lng: number) {
    setLoading(true);
    try {
      const res = await fetch(
        `${API_BASE_URL}/api/v1/education/care-finder?lat=${lat}&lng=${lng}&lang=${locale}`,
      );
      if (res.ok) {
        const json = await res.json();
        setFacilities(json.facilities ?? []);
      }
    } finally {
      setLoading(false);
    }
  }

  async function lookupByDistrict(districtCode: string) {
    if (!districtCode) return;
    setLoading(true);
    try {
      const res = await fetch(
        `${API_BASE_URL}/api/v1/education/care-finder?district_code=${districtCode}&lang=${locale}`,
      );
      if (res.ok) {
        const json = await res.json();
        setFacilities(json.facilities ?? []);
      }
    } finally {
      setLoading(false);
    }
  }

  function handleUseGps() {
    if (!navigator.geolocation) {
      void lookupByDistrict("LK-11");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        void lookupByCoords(pos.coords.latitude, pos.coords.longitude);
      },
      () => {
        void lookupByDistrict("LK-11");
      },
      { timeout: 8000 },
    );
  }

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
      <div>
        <span className="rounded-full bg-red-50 px-3 py-1 text-[11px] font-bold text-red-700">
          Warning-Sign Self-Check · NOT a Medical Diagnosis
        </span>
        <h3 className="mt-2 text-base font-bold text-slate-900">
          Check Warning Signs &amp; Find Nearest Hospital / RDHS Care
        </h3>
      </div>

      <div className="space-y-2">
        {RED_FLAGS.map((flag) => (
          <label
            key={flag}
            className="flex cursor-pointer items-start gap-2.5 rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs text-slate-800"
          >
            <input
              type="checkbox"
              checked={checkedFlags.includes(flag)}
              onChange={() => toggleFlag(flag)}
              className="mt-0.5 h-4 w-4 accent-red-600"
            />
            <span>{flag}</span>
          </label>
        ))}
      </div>

      <div className="flex flex-wrap items-center gap-3 text-xs">
        <label htmlFor="fever-days" className="font-semibold text-slate-700">
          Days of fever:
        </label>
        <select
          id="fever-days"
          value={feverDays}
          onChange={(e) => setFeverDays(Number(e.target.value))}
          className="rounded-lg border border-slate-300 bg-white px-3 py-1.5"
        >
          <option value={0}>No fever</option>
          <option value={1}>Day 1</option>
          <option value={2}>Day 2</option>
          <option value={3}>Day 3 or more</option>
        </select>
      </div>

      {hasRedFlag ? (
        <div
          role="alert"
          className="rounded-xl border border-red-300 bg-red-50 p-4 text-sm text-red-900"
        >
          <p className="font-bold">GO TO HOSPITAL IMMEDIATELY — DO NOT WAIT</p>
          <p className="mt-1 text-xs">
            One or more emergency dengue warning signs are selected. Go to the nearest hospital
            emergency unit now or call <strong>1990 Suwa Seriya</strong>.
          </p>
          <a
            href="tel:1990"
            className="mt-3 inline-flex min-h-[40px] items-center rounded-lg bg-red-600 px-4 py-2 text-xs font-bold text-white hover:bg-red-700"
          >
            Call 1990 Suwa Seriya Now
          </a>
        </div>
      ) : feverDays >= 2 ? (
        <div className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-xs text-amber-900">
          <strong>See a doctor today:</strong> Fever lasting 2 or more days requires medical
          evaluation and an FBC blood test if advised. Use paracetamol only; avoid NSAIDs.
        </div>
      ) : null}

      <div className="flex flex-wrap items-center gap-3 border-t border-slate-100 pt-4">
        <button
          type="button"
          disabled={loading}
          onClick={handleUseGps}
          className="min-h-[40px] rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
        >
          Find Nearest Hospital Using GPS
        </button>
        <select
          aria-label="Find care by district"
          defaultValue=""
          onChange={(e) => void lookupByDistrict(e.target.value)}
          className="min-h-[40px] rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs"
        >
          <option value="">Or select district...</option>
          <option value="LK-11">Colombo (LK-11)</option>
          <option value="LK-12">Gampaha (LK-12)</option>
          <option value="LK-13">Kalutara (LK-13)</option>
          <option value="LK-21">Kandy (LK-21)</option>
          <option value="LK-32">Matara (LK-32)</option>
          <option value="LK-41">Jaffna (LK-41)</option>
        </select>
      </div>

      {facilities.length > 0 && (
        <ul className="grid gap-3 sm:grid-cols-2">
          {facilities.map((f, idx) => (
            <li key={idx} className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs">
              <div className="flex items-start justify-between gap-2">
                <span className="font-bold text-slate-900">{f.name}</span>
                {f.distance_km !== null && (
                  <span className="shrink-0 rounded bg-brand-100 px-2 py-0.5 text-[10px] font-bold text-brand-700">
                    {f.distance_km} km
                  </span>
                )}
              </div>
              <p className="mt-1 text-slate-600">{f.address}</p>
              <a
                href={`tel:${f.phone.replace(/\s+/g, "")}`}
                className="mt-1.5 inline-block font-bold text-brand-700 hover:underline"
              >
                {f.phone}
              </a>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
