"use client";

import { useEffect, useState } from "react";

const STORAGE_KEY = "dw_local_fever_diary_v1";

interface FeverEntry {
  id: string;
  time: string;
  tempC: string;
  fluids: string;
  urineNormal: boolean;
  underNet: boolean;
}

export function FeverDiaryLocal() {
  const [entries, setEntries] = useState<FeverEntry[]>([]);
  const [tempC, setTempC] = useState("38.5");
  const [fluids, setFluids] = useState("ORS + King coconut water");
  const [urineNormal, setUrineNormal] = useState(true);
  const [underNet, setUnderNet] = useState(true);

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem(STORAGE_KEY);
      if (saved) setEntries(JSON.parse(saved) as FeverEntry[]);
    } catch {
      // ignore storage errors
    }
  }, []);

  function persist(next: FeverEntry[]) {
    setEntries(next);
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
    } catch {
      // ignore storage quota errors
    }
  }

  function addEntry(e: React.FormEvent) {
    e.preventDefault();
    const entry: FeverEntry = {
      id: `${Date.now()}`,
      time: new Date().toLocaleString(),
      tempC,
      fluids,
      urineNormal,
      underNet,
    };
    persist([entry, ...entries]);
  }

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h3 className="text-base font-bold text-slate-900">
            Private Home-Care Checklist &amp; Fever Diary
          </h3>
          <p className="mt-1 text-xs text-slate-600">
            Track temperature, oral fluids (ORS, king coconut, rice kanji, soups), urine output, and
            mosquito-net rest to share with your doctor.
          </p>
        </div>
        <span className="rounded-full bg-brand-50 px-3 py-1 text-[11px] font-semibold text-brand-700">
          100% On-Device · Never Uploaded
        </span>
      </div>

      <form onSubmit={addEntry} className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <label htmlFor="fd-temp" className="block text-xs font-semibold text-slate-700">
            Temperature (°C)
          </label>
          <input
            id="fd-temp"
            type="number"
            step="0.1"
            min="34"
            max="43"
            required
            value={tempC}
            onChange={(e) => setTempC(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>
        <div>
          <label htmlFor="fd-fluids" className="block text-xs font-semibold text-slate-700">
            Fluids Taken
          </label>
          <input
            id="fd-fluids"
            type="text"
            required
            value={fluids}
            onChange={(e) => setFluids(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>
        <label className="flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-800">
          <input
            type="checkbox"
            checked={urineNormal}
            onChange={(e) => setUrineNormal(e.target.checked)}
            className="h-4 w-4 accent-brand-600"
          />
          Passed urine in last 6h
        </label>
        <label className="flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-800">
          <input
            type="checkbox"
            checked={underNet}
            onChange={(e) => setUnderNet(e.target.checked)}
            className="h-4 w-4 accent-brand-600"
          />
          Resting under mosquito net
        </label>

        <div className="flex flex-wrap gap-2 sm:col-span-2 lg:col-span-4">
          <button
            type="submit"
            className="min-h-[40px] rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-700"
          >
            Add Fever Diary Entry
          </button>
          <button
            type="button"
            onClick={() => window.print()}
            className="min-h-[40px] rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Print for Doctor Visit
          </button>
          {entries.length > 0 && (
            <button
              type="button"
              onClick={() => persist([])}
              className="min-h-[40px] rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs font-semibold text-red-700"
            >
              Clear Local Log
            </button>
          )}
        </div>
      </form>

      {!urineNormal && (
        <div
          role="alert"
          className="mt-3 rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-xs font-bold text-red-800"
        >
          WARNING SIGN: Little or no urine for 6+ hours requires immediate hospital review (Call
          1990 Suwa Seriya).
        </div>
      )}

      {entries.length > 0 && (
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="py-2 pr-3">Time</th>
                <th className="py-2 pr-3">Temp</th>
                <th className="py-2 pr-3">Fluids</th>
                <th className="py-2 pr-3">Urine &lt;6h</th>
                <th className="py-2">Net</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {entries.map((entry) => (
                <tr key={entry.id}>
                  <td className="py-2 pr-3 text-slate-600">{entry.time}</td>
                  <td className="py-2 pr-3 font-bold text-slate-900">{entry.tempC} °C</td>
                  <td className="py-2 pr-3 text-slate-700">{entry.fluids}</td>
                  <td className="py-2 pr-3">
                    {entry.urineNormal ? (
                      <span className="text-brand-700">Yes</span>
                    ) : (
                      <span className="font-bold text-red-700">LOW — Hospital</span>
                    )}
                  </td>
                  <td className="py-2">{entry.underNet ? "Yes" : "No"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
