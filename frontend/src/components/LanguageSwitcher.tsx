"use client";

import { useLocale } from "next-intl";
import { usePathname, useRouter, type AppLocale } from "@/i18n/routing";

const LOCALE_OPTIONS: ReadonlyArray<{
  code: AppLocale;
  shortLabel: string;
  ariaLabel: string;
}> = [
  { code: "si", shortLabel: "සිංහල", ariaLabel: "Switch language to Sinhala" },
  { code: "ta", shortLabel: "தமிழ்", ariaLabel: "Switch language to Tamil" },
  { code: "en", shortLabel: "EN", ariaLabel: "Switch language to English" },
];

export function LanguageSwitcher() {
  const currentLocale = useLocale() as AppLocale;
  const pathname = usePathname();
  const router = useRouter();

  const handleSwitch = (nextLocale: AppLocale) => {
    if (nextLocale === currentLocale) {
      return;
    }
    router.replace(pathname, { locale: nextLocale });
  };

  return (
    <div
      role="group"
      aria-label="Language switcher"
      className="inline-flex items-center rounded-lg border border-slate-200 bg-slate-50 p-0.5"
    >
      {LOCALE_OPTIONS.map((item) => {
        const active = item.code === currentLocale;
        return (
          <button
            key={item.code}
            type="button"
            lang={item.code}
            aria-label={item.ariaLabel}
            aria-pressed={active}
            onClick={() => handleSwitch(item.code)}
            className={`min-h-[36px] rounded-md px-2.5 py-1 text-xs font-semibold transition-colors ${
              active
                ? "bg-brand-600 text-white shadow-sm"
                : "text-slate-700 hover:bg-white hover:text-slate-900"
            }`}
          >
            {item.shortLabel}
          </button>
        );
      })}
    </div>
  );
}
