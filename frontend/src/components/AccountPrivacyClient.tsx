"use client";

import { useEffect, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import type { AppLocale } from "@/i18n/routing";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

const CONSENT_VERSION = "2026.1-pdpa";

const PILOT_GN_OPTIONS = [
  { code: "GN-LK11-524A", label: "Maharagama Central (524A)" },
  { code: "GN-LK11-524B", label: "Nawinna (524B)" },
  { code: "GN-LK11-CMC-01", label: "Cinnamon Gardens (CMC-01)" },
  { code: "GN-LK11-CMC-02", label: "Borella North (CMC-02)" },
  { code: "GN-LK12-GAM-01", label: "Gampaha Town (GAM-01)" },
] as const;

interface UserProfile {
  id: string;
  masked_phone: string | null;
  display_name: string | null;
  role: string;
  preferred_lang: AppLocale;
  home_gn_code: string | null;
  assigned_moh_code: string | null;
  assigned_gn_codes: string[];
  trust_score: number;
  consent_version: string | null;
  consent_at: string | null;
}

export function AccountPrivacyClient() {
  const t = useTranslations("account");
  const locale = useLocale() as AppLocale;

  const [phone, setPhone] = useState("");
  const [otpCode, setOtpCode] = useState("");
  const [step, setStep] = useState<"phone" | "otp">("phone");
  const [devSandboxOtp, setDevSandboxOtp] = useState<string | null>(null);
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [user, setUser] = useState<UserProfile | null>(null);
  const [displayName, setDisplayName] = useState("");
  const [homeGn, setHomeGn] = useState("");
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // Restore session silently via HttpOnly refresh cookie across reloads and locale switches
  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/api/v1/auth/refresh`, {
          method: "POST",
          credentials: "include",
        });
        if (!active || !res.ok) return;
        const data = await res.json();
        setAccessToken(data.access_token);
        setUser(data.user);
        setDisplayName(data.user.display_name ?? "");
        setHomeGn(data.user.home_gn_code ?? "");
      } catch {
        // Not signed in or API offline
      }
    })();
    return () => {
      active = false;
    };
  }, []);

  async function handleRequestOtp(e: React.FormEvent) {
    e.preventDefault();
    setErrorMessage(null);
    setStatusMessage(null);
    setBusy(true);
    try {
      const res = await fetch(`${API_BASE_URL}/api/v1/auth/otp/request`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ phone, preferred_lang: locale }),
      });
      const data = await res.json();
      if (!res.ok) {
        setErrorMessage(data.detail ?? "Unable to send verification code.");
        return;
      }
      setDevSandboxOtp(data.dev_sandbox_otp ?? null);
      setStep("otp");
    } catch {
      setErrorMessage("Could not connect to backend API.");
    } finally {
      setBusy(false);
    }
  }

  async function handleVerifyOtp(e: React.FormEvent) {
    e.preventDefault();
    setErrorMessage(null);
    setStatusMessage(null);
    setBusy(true);
    try {
      const res = await fetch(`${API_BASE_URL}/api/v1/auth/otp/verify`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          phone,
          otp_code: otpCode,
          preferred_lang: locale,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        setErrorMessage(data.detail ?? "Verification failed.");
        return;
      }
      setAccessToken(data.access_token);
      setUser(data.user);
      setDisplayName(data.user.display_name ?? "");
      setHomeGn(data.user.home_gn_code ?? "");
      setOtpCode("");
      setDevSandboxOtp(null);
    } catch {
      setErrorMessage("Could not connect to backend API.");
    } finally {
      setBusy(false);
    }
  }

  async function handleUpdateProfile(acceptConsent = false) {
    if (!accessToken) return;
    setErrorMessage(null);
    setStatusMessage(null);
    setBusy(true);
    try {
      const payload: Record<string, string> = { preferred_lang: locale };
      if (displayName.trim()) payload.display_name = displayName.trim();
      if (homeGn) payload.home_gn_code = homeGn;
      if (acceptConsent) payload.accept_consent_version = CONSENT_VERSION;

      const res = await fetch(`${API_BASE_URL}/api/v1/users/me`, {
        method: "PATCH",
        credentials: "include",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${accessToken}`,
        },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) {
        setErrorMessage(data.detail ?? "Update failed.");
        return;
      }
      setUser(data);
      setStatusMessage(t("savedMsg"));
    } finally {
      setBusy(false);
    }
  }

  async function handleExportPdpa() {
    if (!accessToken) return;
    setErrorMessage(null);
    setBusy(true);
    try {
      const res = await fetch(`${API_BASE_URL}/api/v1/users/me/export`, {
        credentials: "include",
        headers: { Authorization: `Bearer ${accessToken}` },
      });
      if (!res.ok) {
        setErrorMessage("Unable to export personal data.");
        return;
      }
      const data = await res.json();
      const blob = new Blob([JSON.stringify(data, null, 2)], {
        type: "application/json",
      });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = "dengue-watch-my-pdpa-data.json";
      anchor.click();
      URL.revokeObjectURL(url);
    } finally {
      setBusy(false);
    }
  }

  async function handleDeleteAccount() {
    if (!accessToken) return;
    if (!window.confirm(t("deleteConfirm"))) return;
    setErrorMessage(null);
    setBusy(true);
    try {
      const res = await fetch(`${API_BASE_URL}/api/v1/users/me`, {
        method: "DELETE",
        credentials: "include",
        headers: { Authorization: `Bearer ${accessToken}` },
      });
      if (!res.ok) {
        setErrorMessage("Unable to delete account.");
        return;
      }
      setAccessToken(null);
      setUser(null);
      setStep("phone");
      setPhone("");
      setStatusMessage(t("deletedMsg"));
    } finally {
      setBusy(false);
    }
  }

  async function handleSignOut() {
    const headers: Record<string, string> = {};
    if (accessToken) {
      headers.Authorization = `Bearer ${accessToken}`;
    }
    await fetch(`${API_BASE_URL}/api/v1/auth/logout`, {
      method: "POST",
      credentials: "include",
      headers,
    }).catch(() => {});
    setAccessToken(null);
    setUser(null);
    setStep("phone");
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <header className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h1 className="text-2xl font-bold text-slate-900">{t("title")}</h1>
        <p className="mt-2 text-sm text-slate-600">{t("subtitle")}</p>
      </header>

      {errorMessage && (
        <div
          role="alert"
          className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
        >
          {errorMessage}
        </div>
      )}

      {statusMessage && (
        <div
          role="status"
          className="rounded-xl border border-brand-100 bg-brand-50 px-4 py-3 text-sm text-brand-900"
        >
          {statusMessage}
        </div>
      )}

      {!user ? (
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          {step === "phone" ? (
            <form onSubmit={handleRequestOtp} className="space-y-4">
              <div>
                <label
                  htmlFor="phone-input"
                  className="block text-sm font-semibold text-slate-800"
                >
                  {t("phoneLabel")}
                </label>
                <input
                  id="phone-input"
                  type="tel"
                  required
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder={t("phonePlaceholder")}
                  className="mt-1.5 w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm text-slate-900 focus:border-brand-600 focus:outline-none"
                />
              </div>
              <button
                type="submit"
                disabled={busy}
                className="min-h-[44px] w-full rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
              >
                {t("requestOtp")}
              </button>
            </form>
          ) : (
            <form onSubmit={handleVerifyOtp} className="space-y-4">
              {devSandboxOtp && (
                <div className="rounded-lg border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs font-medium text-amber-900">
                  {t("devHint")}: <span className="font-mono font-bold">{devSandboxOtp}</span>
                </div>
              )}
              <div>
                <label
                  htmlFor="otp-input"
                  className="block text-sm font-semibold text-slate-800"
                >
                  {t("otpLabel")}
                </label>
                <input
                  id="otp-input"
                  type="text"
                  inputMode="numeric"
                  pattern="\d{6}"
                  maxLength={6}
                  required
                  value={otpCode}
                  onChange={(e) => setOtpCode(e.target.value.replace(/\D/g, ""))}
                  placeholder="123456"
                  className="mt-1.5 w-full rounded-lg border border-slate-300 px-3.5 py-2.5 font-mono text-base tracking-widest text-slate-900 focus:border-brand-600 focus:outline-none"
                />
              </div>
              <div className="flex flex-wrap gap-3">
                <button
                  type="submit"
                  disabled={busy}
                  className="min-h-[44px] flex-1 rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
                >
                  {t("verifyOtp")}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setStep("phone");
                    setOtpCode("");
                  }}
                  className="min-h-[44px] rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
                >
                  {t("changePhone")}
                </button>
              </div>
            </form>
          )}
        </section>
      ) : (
        <>
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-brand-700">
                  {t("signedInAs")}
                </p>
                <p className="mt-0.5 text-lg font-bold text-slate-900">
                  {user.masked_phone ?? user.id}
                </p>
                <p className="text-xs text-slate-600">
                  {t("roleLabel")}: <span className="font-semibold uppercase">{user.role}</span> ·{" "}
                  {t("trustScoreLabel")}: {(user.trust_score * 100).toFixed(0)}%
                </p>
              </div>
              <button
                type="button"
                onClick={handleSignOut}
                className="min-h-[40px] rounded-lg border border-slate-300 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                {t("signOut")}
              </button>
            </div>

            <div className="border-t border-slate-100 pt-4 space-y-4">
              <h2 className="text-base font-semibold text-slate-900">{t("profileTitle")}</h2>
              <div>
                <label
                  htmlFor="display-name-input"
                  className="block text-sm font-medium text-slate-700"
                >
                  {t("displayNameLabel")}
                </label>
                <input
                  id="display-name-input"
                  type="text"
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm text-slate-900"
                />
              </div>

              <div>
                <label
                  htmlFor="home-gn-select"
                  className="block text-sm font-medium text-slate-700"
                >
                  {t("homeGnLabel")}
                </label>
                <select
                  id="home-gn-select"
                  value={homeGn}
                  onChange={(e) => setHomeGn(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-900"
                >
                  <option value="">—</option>
                  {PILOT_GN_OPTIONS.map((opt) => (
                    <option key={opt.code} value={opt.code}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>

              <button
                type="button"
                disabled={busy}
                onClick={() => handleUpdateProfile(false)}
                className="min-h-[44px] rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
              >
                {t("saveProfile")}
              </button>
            </div>
          </section>

          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
            <h2 className="text-base font-semibold text-slate-900">{t("pdpaTitle")}</h2>
            <p className="text-sm text-slate-600">{t("pdpaSummary")}</p>

            {user.consent_version ? (
              <p className="rounded-lg bg-brand-50 px-3.5 py-2 text-xs font-semibold text-brand-700">
                {t("consentAccepted", { version: user.consent_version })}
              </p>
            ) : (
              <button
                type="button"
                disabled={busy}
                onClick={() => handleUpdateProfile(true)}
                className="min-h-[44px] rounded-lg border border-brand-600 bg-brand-50 px-4 py-2 text-sm font-semibold text-brand-700 hover:bg-brand-100"
              >
                {t("acceptConsent")}
              </button>
            )}

            <div className="flex flex-wrap gap-3 border-t border-slate-100 pt-4">
              <button
                type="button"
                disabled={busy}
                onClick={handleExportPdpa}
                className="min-h-[44px] rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-800 hover:bg-slate-50"
              >
                {t("exportData")}
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={handleDeleteAccount}
                className="min-h-[44px] rounded-lg border border-red-300 bg-red-50 px-4 py-2 text-sm font-semibold text-red-700 hover:bg-red-100"
              >
                {t("deleteAccount")}
              </button>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
