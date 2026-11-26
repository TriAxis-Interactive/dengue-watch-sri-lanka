import { useTranslations } from "next-intl";

export default function ReportPlaceholderPage() {
  const t = useTranslations();

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
      <span className="rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700">
        {t("modules.comingSoon")}
      </span>
      <h1 className="mt-3 text-2xl font-bold text-slate-900">{t("nav.report")}</h1>
      <p className="mt-2 text-sm text-slate-600">{t("modules.reportSubtitle")}</p>
    </section>
  );
}
