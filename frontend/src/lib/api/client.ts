import createClient from "openapi-fetch";
import type { paths } from "./schema";

const API_BASE_URL =
  typeof window === "undefined"
    ? (process.env.INTERNAL_API_BASE_URL ??
        process.env.NEXT_PUBLIC_API_BASE_URL ??
        "http://localhost:8000")
    : (process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000");

export const apiClient = createClient<paths>({
  baseUrl: API_BASE_URL,
  headers: {
    Accept: "application/json",
  },
});
