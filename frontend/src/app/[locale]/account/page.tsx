import { setRequestLocale } from "next-intl/server";
import { AccountPrivacyClient } from "@/components/AccountPrivacyClient";
import type { AppLocale } from "@/i18n/routing";

export default async function AccountPage({
  params,
}: {
  params: Promise<{ locale: AppLocale }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale);
  return <AccountPrivacyClient />;
}
