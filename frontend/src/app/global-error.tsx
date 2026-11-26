"use client";

export default function GlobalError({
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <html lang="en">
      <body className="flex min-h-screen items-center justify-center bg-slate-50 p-6 text-slate-900">
        <div className="max-w-md rounded-2xl border border-slate-200 bg-white p-8 text-center shadow-sm">
          <h1 className="text-xl font-bold">Dengue Watch Sri Lanka</h1>
          <p className="mt-2 text-sm text-slate-600">
            Something went wrong while loading this page. Please try reloading.
          </p>
          <button
            type="button"
            onClick={reset}
            className="mt-5 min-h-[44px] rounded-lg bg-[#0b7f65] px-5 py-2.5 text-sm font-semibold text-white"
          >
            Reload Page
          </button>
        </div>
      </body>
    </html>
  );
}
