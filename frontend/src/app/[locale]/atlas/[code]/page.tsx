import { setRequestLocale } from "next-intl/server";
import { DistrictDetailClient } from "@/components/DistrictDetailClient";
import type { AppLocale } from "@/i18n/routing";

export default async function DistrictDetailPage({
  params,
}: {
  params: Promise<{ locale: AppLocale; code: string }>;
}) {
  const { locale, code } = await params;
  setRequestLocale(locale);
  return <DistrictDetailClient code={code} />;
}
