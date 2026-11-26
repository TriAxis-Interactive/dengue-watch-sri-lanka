/**
 * Live HTTP smoke test verifying every localized route renders HTTP 200 without SSR errors.
 * Usage:
 *   node scripts/smoke-test.mjs http://127.0.0.1:3099
 */
const baseUrl = (process.argv[2] || "http://127.0.0.1:3000").replace(/\/+$/, "");

const locales = ["en", "si", "ta"];
const routes = [
  "",
  "/atlas",
  "/atlas/LK-11",
  "/learn",
  "/report",
  "/alerts",
  "/phi",
  "/account",
  "/offline",
];

const urls = [
  ...locales.flatMap((locale) => routes.map((route) => `/${locale}${route}`)),
  "/manifest.webmanifest",
  "/sw.js",
];

let failed = 0;

for (const path of urls) {
  const url = `${baseUrl}${path}`;
  try {
    const res = await fetch(url, { redirect: "manual" });
    const body = await res.text();
    const hasServerErrorText =
      body.includes("Internal Server Error") || body.includes("__next_error__");
    if (res.status !== 200 || hasServerErrorText) {
      console.error(`FAIL ${path} -> status=${res.status}, errorText=${hasServerErrorText}`);
      failed += 1;
    } else {
      console.log(`PASS ${path} -> 200 (${body.length} bytes)`);
    }
  } catch (err) {
    console.error(`FAIL ${path} -> ${err.message}`);
    failed += 1;
  }
}

// Verify root `/` redirects cleanly to default locale
try {
  const rootRes = await fetch(`${baseUrl}/`, { redirect: "manual" });
  if (rootRes.status >= 300 && rootRes.status < 400) {
    console.log(`PASS / -> ${rootRes.status} (${rootRes.headers.get("location")})`);
  } else {
    console.error(`FAIL / -> expected redirect, got ${rootRes.status}`);
    failed += 1;
  }
} catch (err) {
  console.error(`FAIL / -> ${err.message}`);
  failed += 1;
}

if (failed > 0) {
  console.error(`\nSmoke test failed: ${failed} route(s) failed.`);
  process.exit(1);
}
console.log(`\nAll ${urls.length + 1} routes passed smoke test cleanly.`);
