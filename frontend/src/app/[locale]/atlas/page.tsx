import { setRequestLocale } from "next-intl/server";
import { AtlasExplorerClient } from "@/components/AtlasExplorerClient";
import type { AppLocale } from "@/i18n/routing";

export default async function AtlasPage({
  params,
}: {
  params: Promise<{ locale: AppLocale }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale);
  return <AtlasExplorerClient />;
}
