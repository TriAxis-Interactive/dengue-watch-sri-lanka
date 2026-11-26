import { apiClient } from "@/lib/api/client";

const PHASES = [
  { id: "Phase 0", title: "Engineering Foundation & DevSecOps", status: "Active" },
  { id: "Phase 1", title: "Spatial Administrative Core & Trilingual PWA", status: "Next" },
  { id: "Phase 2", title: "Phone OTP Auth, RBAC, Audit & PDPA Core", status: "Planned" },
  { id: "Phase 3", title: "District Case Atlas (2010–Present)", status: "Planned" },
  { id: "Phase 4", title: "Trilingual Education Hub & Clinical CMS", status: "Planned" },
  { id: "Phase 5", title: "Citizen Reporting & Media Privacy Pipeline", status: "Planned" },
  { id: "Phase 6", title: "PHI/MOH Operations Console & GN Risk Map", status: "Planned" },
  { id: "Phase 7", title: "Multi-Channel Alerts & Approval Gate", status: "Planned" },
  { id: "Phase 8", title: "Security Hardening, Field QA & Pilot Launch", status: "Planned" },
] as const;

export const dynamic = "force-dynamic";

async function fetchPlatformInfo() {
  try {
    const { data } = await apiClient.GET("/api/v1/system/info");
    return data ?? null;
  } catch {
    return null;
  }
}

export default async function HomePage() {
  const platformInfo = await fetchPlatformInfo();

  return (
    <main className="mx-auto flex min-h-screen max-w-5xl flex-col gap-8 px-4 py-12 sm:px-6 lg:px-8">
      <header className="rounded-2xl border border-brand-100 bg-white p-8 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-sm font-semibold uppercase tracking-wider text-brand-700">
              Sri Lanka Public Health Prevention Layer
            </p>
            <h1 className="mt-2 text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
              Dengue Watch Sri Lanka
            </h1>
            <p className="mt-2 max-w-2xl text-base text-slate-600">
              Trilingual (<span lang="si">සිංහල</span> · <span lang="ta">தமிழ்</span> · English)
              platform for historical district case exploration, clinician-reviewed prevention &amp;
              care education, verified citizen reporting, and public health alerts.
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm">
            <div className="font-semibold text-slate-800">Backend API Status</div>
            {platformInfo ? (
              <div className="mt-1 flex items-center gap-2 text-brand-700">
                <span className="inline-block h-2.5 w-2.5 rounded-full bg-brand-500" />
                <span>
                  Connected · v{platformInfo.version} ({platformInfo.timezone})
                </span>
              </div>
            ) : (
              <div className="mt-1 flex items-center gap-2 text-amber-700">
                <span className="inline-block h-2.5 w-2.5 rounded-full bg-amber-500" />
                <span>Offline / Start backend API on port 8000</span>
              </div>
            )}
          </div>
        </div>
      </header>

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold text-slate-900">Phase-by-Phase Build Status</h2>
        <p className="mt-1 text-sm text-slate-600">
          AI Breeding-Site Finder (Phase 9) and 1–2 Year Forecasting (Phase 10) are cleanly deferred
          behind feature flags until Version 2.
        </p>
        <ol className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {PHASES.map((phase) => (
            <li
              key={phase.id}
              className="rounded-xl border border-slate-200 bg-slate-50/70 p-4"
            >
              <div className="flex items-center justify-between text-xs font-semibold">
                <span className="text-brand-700">{phase.id}</span>
                <span className="rounded-full bg-white px-2.5 py-0.5 text-slate-700 ring-1 ring-slate-200">
                  {phase.status}
                </span>
              </div>
              <p className="mt-2 text-sm font-medium text-slate-900">{phase.title}</p>
            </li>
          ))}
        </ol>
      </section>
    </main>
  );
}
