import { setRequestLocale } from "next-intl/server";
import { EducationHubClient } from "@/components/EducationHubClient";
import type { AppLocale } from "@/i18n/routing";

export default async function LearnPage({
  params,
}: {
  params: Promise<{ locale: AppLocale }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale);
  return <EducationHubClient />;
}
