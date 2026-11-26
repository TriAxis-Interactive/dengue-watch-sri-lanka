import { useTranslations } from "next-intl";
import { Link } from "@/i18n/routing";

export default function OfflinePage() {
  const t = useTranslations("offline");

  return (
    <div className="mx-auto max-w-xl rounded-2xl border border-amber-200 bg-white p-8 text-center shadow-sm">
      <h1 className="text-2xl font-bold text-slate-900">{t("title")}</h1>
      <p className="mt-3 text-sm text-slate-600">{t("body")}</p>
      <Link
        href="/"
        className="mt-6 inline-flex min-h-[44px] items-center justify-center rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-700"
      >
        {t("retry")}
      </Link>
    </div>
  );
}
