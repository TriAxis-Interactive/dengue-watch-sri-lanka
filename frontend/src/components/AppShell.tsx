"use client";

import { useTranslations } from "next-intl";
import { Link, usePathname } from "@/i18n/routing";
import { LanguageSwitcher } from "./LanguageSwitcher";
import { PwaRegister } from "./PwaRegister";

const NAV_ITEMS = [
  { href: "/", key: "home" },
  { href: "/atlas", key: "atlas" },
  { href: "/learn", key: "learn" },
  { href: "/report", key: "report" },
  { href: "/alerts", key: "alerts" },
] as const;

export function AppShell({ children }: { children: React.ReactNode }) {
  const t = useTranslations();
  const pathname = usePathname();

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 pb-20 md:pb-0">
      <PwaRegister />

      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <Link href="/" className="flex items-center gap-2.5">
            <span
              aria-hidden="true"
              className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-brand-600 text-sm font-bold text-white"
            >
              DW
            </span>
            <div className="leading-tight">
              <div className="text-sm font-bold text-slate-900 sm:text-base">
                {t("brand.name")}
              </div>
              <div className="hidden text-xs text-slate-500 sm:block">
                {t("brand.badge")}
              </div>
            </div>
          </Link>

          <nav
            aria-label="Primary navigation"
            className="hidden items-center gap-1 md:flex"
          >
            {NAV_ITEMS.map((item) => {
              const active =
                item.href === "/"
                  ? pathname === "/"
                  : pathname.startsWith(item.href);
              return (
                <Link
                  key={item.key}
                  href={item.href}
                  className={`rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                    active
                      ? "bg-brand-50 text-brand-700"
                      : "text-slate-700 hover:bg-slate-100 hover:text-slate-900"
                  }`}
                >
                  {t(`nav.${item.key}`)}
                </Link>
              );
            })}
            <Link
              href="/phi"
              className={`ml-1 rounded-lg border px-3 py-1.5 text-xs font-semibold transition-colors ${
                pathname.startsWith("/phi")
                  ? "border-brand-600 bg-brand-600 text-white"
                  : "border-slate-300 bg-white text-slate-700 hover:border-brand-500 hover:text-brand-700"
              }`}
            >
              {t("nav.phi")}
            </Link>
            <Link
              href="/account"
              className={`rounded-lg border px-3 py-1.5 text-xs font-semibold transition-colors ${
                pathname.startsWith("/account")
                  ? "border-brand-600 bg-brand-600 text-white"
                  : "border-slate-300 bg-white text-slate-700 hover:border-brand-500 hover:text-brand-700"
              }`}
            >
              {t("nav.account")}
            </Link>
          </nav>

          <div className="flex items-center gap-2">
            <Link
              href="/account"
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 md:hidden"
            >
              {t("nav.account")}
            </Link>
            <LanguageSwitcher />
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6 sm:py-8">
        {children}
      </main>

      <footer className="border-t border-slate-200 bg-white px-4 py-6 text-xs text-slate-600 sm:px-6">
        <div className="mx-auto max-w-6xl space-y-2">
          <p className="font-medium text-slate-800">{t("brand.name")}</p>
          <p>{t("home.medicalNotice")}</p>
        </div>
      </footer>

      {/* Mobile-first Bottom Navigation Bar */}
      <nav
        aria-label="Mobile navigation"
        className="fixed inset-x-0 bottom-0 z-30 border-t border-slate-200 bg-white md:hidden"
      >
        <ul className="grid grid-cols-5">
          {NAV_ITEMS.map((item) => {
            const active =
              item.href === "/"
                ? pathname === "/"
                : pathname.startsWith(item.href);
            return (
              <li key={item.key}>
                <Link
                  href={item.href}
                  className={`flex min-h-[56px] flex-col items-center justify-center px-1 py-1.5 text-center text-[11px] font-medium leading-tight ${
                    active ? "text-brand-700" : "text-slate-600"
                  }`}
                >
                  <span
                    className={`mb-1 h-1.5 w-6 rounded-full ${
                      active ? "bg-brand-600" : "bg-transparent"
                    }`}
                  />
                  <span className="line-clamp-2">{t(`nav.${item.key}`)}</span>
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>
    </div>
  );
}
