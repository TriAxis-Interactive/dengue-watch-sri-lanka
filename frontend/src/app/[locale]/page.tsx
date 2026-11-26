import { getTranslations } from "next-intl/server";
import { Link, type AppLocale } from "@/i18n/routing";
import { apiClient } from "@/lib/api/client";

export const dynamic = "force-dynamic";

async function fetchDistrictCount(locale: AppLocale): Promise<{
  connected: boolean;
  districtCount: number;
}> {
  try {
    const { data } = await apiClient.GET("/api/v1/geography/districts", {
      params: { query: { lang: locale } },
    });
    if (data) {
      return { connected: true, districtCount: data.length };
    }
  } catch {
    // Graceful offline / dev preview fallback
  }
  return { connected: false, districtCount: 25 };
}

export default async function HomePage({
  params,
}: {
  params: Promise<{ locale: AppLocale }>;
}) {
  const { locale } = await params;
  const t = await getTranslations({ locale });
  const spatialStatus = await fetchDistrictCount(locale);

  const cards = [
    { href: "/atlas", title: t("nav.atlas"), desc: t("home.atlasCardDesc") },
    { href: "/learn", title: t("nav.learn"), desc: t("home.learnCardDesc") },
    { href: "/report", title: t("nav.report"), desc: t("home.reportCardDesc") },
    { href: "/alerts", title: t("nav.alerts"), desc: t("home.alertsCardDesc") },
  ] as const;

  return (
    <div className="space-y-8">
      <section className="rounded-2xl border border-brand-100 bg-white p-6 shadow-sm sm:p-8">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-2xl space-y-3">
            <span className="inline-flex items-center rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700">
              {t("brand.badge")}
            </span>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-4xl">
              {t("home.heroTitle")}
            </h1>
            <p className="text-sm text-slate-600 sm:text-base">
              {t("home.heroSubtitle")}
            </p>
          </div>

          <div className="w-full rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm sm:w-auto sm:min-w-[260px]">
            <div className="font-semibold text-slate-900">
              {t("home.spatialStatusTitle")}
            </div>
            <p className="mt-1 text-xs text-slate-600">
              {t("home.districtsLoaded", { count: spatialStatus.districtCount })}
            </p>
            <div className="mt-2.5 flex items-center gap-2 text-xs font-medium">
              <span
                className={`h-2.5 w-2.5 rounded-full ${
                  spatialStatus.connected ? "bg-brand-500" : "bg-amber-500"
                }`}
              />
              <span
                className={
                  spatialStatus.connected ? "text-brand-700" : "text-amber-700"
                }
              >
                {spatialStatus.connected
                  ? t("home.apiConnected")
                  : t("home.apiOffline")}
              </span>
            </div>
          </div>
        </div>
      </section>

      <section aria-labelledby="quick-actions-heading" className="space-y-4">
        <h2
          id="quick-actions-heading"
          className="text-lg font-semibold text-slate-900"
        >
          {t("home.quickActionsTitle")}
        </h2>
        <div className="grid gap-4 sm:grid-cols-2">
          {cards.map((card) => (
            <Link
              key={card.href}
              href={card.href}
              className="group rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:border-brand-500 hover:shadow-md"
            >
              <h3 className="text-base font-semibold text-slate-900 group-hover:text-brand-700">
                {card.title}
              </h3>
              <p className="mt-2 text-sm text-slate-600">{card.desc}</p>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
