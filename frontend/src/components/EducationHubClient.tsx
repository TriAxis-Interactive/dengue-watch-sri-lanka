"use client";

import { useEffect, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import type { AppLocale } from "@/i18n/routing";
import { CareFinderWidget } from "./CareFinderWidget";
import { FeverDiaryLocal } from "./FeverDiaryLocal";
import { MosquitoInteractiveTools } from "./MosquitoInteractiveTools";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

interface LessonCard {
  slug: string;
  title: string;
  summary: string;
  body_points: string[];
  attribution: {
    reviewer_name: string | null;
    reviewer_org: string | null;
    version: number;
    approved_on: string | null;
  };
}

interface QuizData {
  quiz_id: string;
  track: string;
  title: string;
  questions: Array<{
    question_id: string;
    prompt: string;
    options: string[];
  }>;
}

interface HubData {
  locale: AppLocale;
  medical_disclaimer: string;
  emergency_number: string;
  track_a_lessons: LessonCard[];
  track_b_lessons: LessonCard[];
  species_guide: Array<{
    species: string;
    role_in_sri_lanka: string;
    how_to_recognise: string;
    is_dengue_vector: boolean;
  }>;
  myth_fact_cards: Array<{
    id: string;
    statement: string;
    verdict: "myth" | "fact";
    explanation: string;
  }>;
  fix_cards: Array<{
    fix_key: string;
    category: string;
    examples: string;
    action_fix: string;
  }>;
  quizzes: QuizData[];
}

export function EducationHubClient() {
  const t = useTranslations("learn");
  const locale = useLocale() as AppLocale;

  const [hub, setHub] = useState<HubData | null>(null);
  const [tab, setTab] = useState<"trackA" | "trackB" | "myths">("trackA");
  const [speakingSlug, setSpeakingSlug] = useState<string | null>(null);
  const [revealedMyths, setRevealedMyths] = useState<Record<string, boolean>>({});
  const [quizAnswers, setQuizAnswers] = useState<Record<string, Record<string, number>>>({});
  const [quizScores, setQuizScores] = useState<
    Record<string, { score: number; total: number; pct: number }>
  >({});
  const [suggestionText, setSuggestionText] = useState("");
  const [suggestionSent, setSuggestionSent] = useState(false);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/api/v1/education/hub?lang=${locale}`);
        if (active && res.ok) {
          setHub(await res.json());
        }
      } catch {
        // offline fallback handled gracefully
      }
    })();
    return () => {
      active = false;
      if (typeof window !== "undefined" && "speechSynthesis" in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, [locale]);

  function toggleAudio(lesson: LessonCard) {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
    if (speakingSlug === lesson.slug) {
      window.speechSynthesis.cancel();
      setSpeakingSlug(null);
      return;
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(
      `${lesson.title}. ${lesson.summary}. ${lesson.body_points.join(" ")}`,
    );
    utterance.lang = locale === "si" ? "si-LK" : locale === "ta" ? "ta-LK" : "en-GB";
    utterance.onend = () => setSpeakingSlug(null);
    setSpeakingSlug(lesson.slug);
    window.speechSynthesis.speak(utterance);
  }

  async function submitQuiz(quiz: QuizData) {
    const answers = quizAnswers[quiz.quiz_id] ?? {};
    const res = await fetch(`${API_BASE_URL}/api/v1/education/quizzes/${quiz.quiz_id}/attempt`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lang: locale, answers }),
    });
    if (res.ok) {
      const data = await res.json();
      setQuizScores((prev) => ({
        ...prev,
        [quiz.quiz_id]: {
          score: data.score,
          total: data.total_questions,
          pct: data.percentage,
        },
      }));
    }
  }

  async function handleSuggestion(e: React.FormEvent) {
    e.preventDefault();
    if (!suggestionText.trim()) return;
    const res = await fetch(`${API_BASE_URL}/api/v1/education/suggestions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        content_slug: "education-hub",
        lang: locale,
        suggested_text: suggestionText.trim(),
      }),
    });
    if (res.ok) {
      setSuggestionText("");
      setSuggestionSent(true);
    }
  }

  const whatsappText = encodeURIComponent(
    "Dengue Watch Sri Lanka — Weekly 10-minute routine: Empty & scrub water containers, clear roof gutters, invert buckets. Warning signs (abdominal pain, vomiting, bleeding, <6h urine) -> Hospital / Call 1990.",
  );

  const activeQuizzes = (hub?.quizzes ?? []).filter((q) =>
    tab === "trackA"
      ? q.track === "mosquito_prevention"
      : tab === "trackB"
        ? q.track === "dengue_illness"
        : false,
  );

  return (
    <div className="space-y-6">
      {/* Permanent Medical Disclaimer Banner */}
      <div
        role="note"
        className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-300 bg-amber-50 px-5 py-3.5 text-xs text-amber-950"
      >
        <p className="max-w-3xl font-medium">
          {hub?.medical_disclaimer ??
            "General health education only — not a medical diagnosis tool. Call 1990 for emergency warning signs."}
        </p>
        <a
          href="tel:1990"
          className="inline-flex min-h-[36px] shrink-0 items-center rounded-lg bg-red-600 px-3.5 py-1.5 text-xs font-bold text-white hover:bg-red-700"
        >
          {t("call1990")}
        </a>
      </div>

      <header className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h1 className="text-2xl font-bold text-slate-900 sm:text-3xl">{t("title")}</h1>
        <p className="mt-2 text-sm text-slate-600">{t("subtitle")}</p>

        <div className="mt-5 flex flex-wrap gap-2">
          {(
            [
              ["trackA", t("tabTrackA")],
              ["trackB", t("tabTrackB")],
              ["myths", t("tabMythsShare")],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => setTab(key)}
              className={`min-h-[42px] rounded-xl px-4 py-2 text-xs font-semibold transition sm:text-sm ${
                tab === key
                  ? "bg-brand-600 text-white shadow-sm"
                  : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </header>

      {/* Track A: Mosquitoes & Prevention */}
      {tab === "trackA" && (
        <div className="space-y-6">
          <div className="grid gap-4 lg:grid-cols-3">
            {(hub?.track_a_lessons ?? []).map((lesson) => (
              <article
                key={lesson.slug}
                className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <h2 className="text-base font-bold text-slate-900">{lesson.title}</h2>
                    <button
                      type="button"
                      onClick={() => toggleAudio(lesson)}
                      className="shrink-0 rounded-lg border border-brand-200 bg-brand-50 px-2.5 py-1 text-[11px] font-semibold text-brand-700"
                    >
                      {speakingSlug === lesson.slug ? t("stopAudio") : t("listen")}
                    </button>
                  </div>
                  <p className="mt-1.5 text-xs text-slate-600">{lesson.summary}</p>
                  <ul className="mt-3 list-disc space-y-2 pl-4 text-xs text-slate-800">
                    {lesson.body_points.map((pt, idx) => (
                      <li key={idx}>{pt}</li>
                    ))}
                  </ul>
                </div>
                <p className="mt-4 border-t border-slate-100 pt-2 text-[11px] text-slate-500">
                  {t("reviewedBy")}: {lesson.attribution.reviewer_name ?? "NDCU"} (v
                  {lesson.attribution.version})
                </p>
              </article>
            ))}
          </div>

          <MosquitoInteractiveTools />

          {/* Species Identification Matrix */}
          {hub && (
            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-base font-bold text-slate-900">{t("speciesTitle")}</h2>
              <div className="mt-4 overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-500">
                      <th className="py-2 pr-3">Species</th>
                      <th className="py-2 pr-3">Status</th>
                      <th className="py-2 pr-3">Role in Sri Lanka</th>
                      <th className="py-2">How to Recognise</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {hub.species_guide.map((sp) => (
                      <tr key={sp.species}>
                        <td className="py-2.5 pr-3 font-bold italic text-slate-900">
                          {sp.species}
                        </td>
                        <td className="py-2.5 pr-3">
                          <span
                            className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold ${
                              sp.is_dengue_vector
                                ? "bg-red-100 text-red-800"
                                : "bg-slate-100 text-slate-700"
                            }`}
                          >
                            {sp.is_dengue_vector ? t("dengueVector") : t("notDengueVector")}
                          </span>
                        </td>
                        <td className="py-2.5 pr-3 text-slate-700">{sp.role_in_sri_lanka}</td>
                        <td className="py-2.5 text-slate-700">{sp.how_to_recognise}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {/* Reviewed 6-Category Fix-Card Library */}
          {hub && (
            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-base font-bold text-slate-900">{t("fixCardsTitle")}</h2>
              <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {hub.fix_cards.map((fc) => (
                  <div
                    key={fc.fix_key}
                    className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs"
                  >
                    <h3 className="font-bold text-brand-700">{fc.category}</h3>
                    <p className="mt-1 text-slate-600">{fc.examples}</p>
                    <p className="mt-2 font-semibold text-slate-900">{fc.action_fix}</p>
                  </div>
                ))}
              </div>
            </section>
          )}
        </div>
      )}

      {/* Track B: Dengue Illness, Warning Signs, Care Finder & Local Fever Diary */}
      {tab === "trackB" && (
        <div className="space-y-6">
          <div className="grid gap-4 lg:grid-cols-3">
            {(hub?.track_b_lessons ?? []).map((lesson) => (
              <article
                key={lesson.slug}
                className={`flex flex-col justify-between rounded-2xl border p-5 shadow-sm ${
                  lesson.slug === "dengue-warning-signs"
                    ? "border-red-300 bg-red-50/40"
                    : "border-slate-200 bg-white"
                }`}
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <h2 className="text-base font-bold text-slate-900">{lesson.title}</h2>
                    <button
                      type="button"
                      onClick={() => toggleAudio(lesson)}
                      className="shrink-0 rounded-lg border border-brand-200 bg-brand-50 px-2.5 py-1 text-[11px] font-semibold text-brand-700"
                    >
                      {speakingSlug === lesson.slug ? t("stopAudio") : t("listen")}
                    </button>
                  </div>
                  <p className="mt-1.5 text-xs text-slate-600">{lesson.summary}</p>
                  <ul className="mt-3 list-disc space-y-2 pl-4 text-xs text-slate-800">
                    {lesson.body_points.map((pt, idx) => (
                      <li key={idx}>{pt}</li>
                    ))}
                  </ul>
                </div>
                <p className="mt-4 border-t border-slate-100 pt-2 text-[11px] text-slate-500">
                  {t("reviewedBy")}: {lesson.attribution.reviewer_name ?? "NDCU"} (v
                  {lesson.attribution.version})
                </p>
              </article>
            ))}
          </div>

          <CareFinderWidget />
          <FeverDiaryLocal />
        </div>
      )}

      {/* Per-Track Interactive Quizzes */}
      {activeQuizzes.map((quiz) => {
        const result = quizScores[quiz.quiz_id];
        return (
          <section
            key={quiz.quiz_id}
            className="rounded-2xl border border-brand-100 bg-white p-6 shadow-sm space-y-4"
          >
            <h2 className="text-base font-bold text-slate-900">{quiz.title}</h2>
            {quiz.questions.map((q) => (
              <div key={q.question_id} className="space-y-2">
                <p className="text-sm font-semibold text-slate-800">{q.prompt}</p>
                <div className="grid gap-2">
                  {q.options.map((opt, idx) => (
                    <label
                      key={idx}
                      className="flex cursor-pointer items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-800"
                    >
                      <input
                        type="radio"
                        name={`${quiz.quiz_id}-${q.question_id}`}
                        checked={quizAnswers[quiz.quiz_id]?.[q.question_id] === idx}
                        onChange={() =>
                          setQuizAnswers((prev) => ({
                            ...prev,
                            [quiz.quiz_id]: {
                              ...(prev[quiz.quiz_id] ?? {}),
                              [q.question_id]: idx,
                            },
                          }))
                        }
                        className="accent-brand-600"
                      />
                      <span>{opt}</span>
                    </label>
                  ))}
                </div>
              </div>
            ))}
            <div className="flex flex-wrap items-center gap-4">
              <button
                type="button"
                onClick={() => void submitQuiz(quiz)}
                className="min-h-[40px] rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-700"
              >
                {t("quizSubmit")}
              </button>
              {result && (
                <span className="rounded-full bg-brand-50 px-3 py-1 text-xs font-bold text-brand-700">
                  {t("quizScore", {
                    score: result.score,
                    total: result.total,
                    pct: result.pct,
                  })}
                </span>
              )}
            </div>
          </section>
        );
      })}

      {/* Myths, Printable Posters, WhatsApp Share & Translation Corrections */}
      {tab === "myths" && (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2">
            {(hub?.myth_fact_cards ?? []).map((card) => {
              const revealed = !!revealedMyths[card.id];
              return (
                <button
                  key={card.id}
                  type="button"
                  onClick={() =>
                    setRevealedMyths((prev) => ({ ...prev, [card.id]: !prev[card.id] }))
                  }
                  className="rounded-2xl border border-slate-200 bg-white p-5 text-left shadow-sm transition hover:border-brand-500"
                >
                  <p className="text-sm font-bold text-slate-900">{card.statement}</p>
                  {revealed ? (
                    <div className="mt-3 space-y-1.5">
                      <span
                        className={`inline-block rounded-full px-2.5 py-0.5 text-[10px] font-bold ${
                          card.verdict === "myth"
                            ? "bg-red-100 text-red-800"
                            : "bg-brand-100 text-brand-800"
                        }`}
                      >
                        {card.verdict === "myth" ? t("mythLabel") : t("factLabel")}
                      </span>
                      <p className="text-xs text-slate-700">{card.explanation}</p>
                    </div>
                  ) : (
                    <p className="mt-3 text-xs font-semibold text-brand-700">{t("revealAnswer")}</p>
                  )}
                </button>
              );
            })}
          </div>

          <section className="flex flex-wrap gap-3 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <a
              href={`https://wa.me/?text=${whatsappText}`}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex min-h-[42px] items-center rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700"
            >
              {t("whatsappShare")}
            </a>
            <button
              type="button"
              onClick={() => window.print()}
              className="min-h-[42px] rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-800 hover:bg-slate-50"
            >
              {t("printPoster")}
            </button>
          </section>

          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-base font-bold text-slate-900">{t("suggestTitle")}</h2>
            <form onSubmit={handleSuggestion} className="mt-3 space-y-3">
              <textarea
                rows={3}
                value={suggestionText}
                onChange={(e) => setSuggestionText(e.target.value)}
                placeholder={t("suggestPlaceholder")}
                className="w-full rounded-lg border border-slate-300 p-3 text-sm text-slate-900"
              />
              <button
                type="submit"
                className="min-h-[40px] rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-700"
              >
                {t("suggestButton")}
              </button>
              {suggestionSent && (
                <p className="text-xs font-semibold text-brand-700">{t("suggestSent")}</p>
              )}
            </form>
          </section>
        </div>
      )}
    </div>
  );
}
