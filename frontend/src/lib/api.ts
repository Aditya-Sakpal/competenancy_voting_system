// Axios API client.
//
// * Base URL comes from VITE_API_BASE_URL (defaults to "/api/v1", proxied to
//   the backend in dev).
// * The JWT access token is attached to every request and persisted in
//   localStorage so sessions survive reloads.
// * A response interceptor clears the token and redirects to /auth on 401.

import axios, { type AxiosError, type InternalAxiosRequestConfig } from "axios";

import type {
  AnswerResponse,
  CurrentQuestionResponse,
  GeneratedQuestionPreview,
  GenerationLogEntry,
  PromptVersionResponse,
  ReviewResponse,
  ScoreResponse,
  StartResponse,
  StatisticsResponse,
  TokenResponse,
  User,
} from "@/types";

const TOKEN_KEY = "cca.access_token";

export const tokenStorage = {
  get: (): string | null => localStorage.getItem(TOKEN_KEY),
  set: (token: string): void => localStorage.setItem(TOKEN_KEY, token),
  clear: (): void => localStorage.removeItem(TOKEN_KEY),
};

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "/api/v1",
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = tokenStorage.get();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401 && tokenStorage.get()) {
      tokenStorage.clear();
      if (!window.location.pathname.startsWith("/auth")) {
        window.location.assign("/auth");
      }
    }
    return Promise.reject(error);
  },
);

/** Extract a human-readable message from an Axios error. */
export function apiErrorMessage(error: unknown, fallback = "Something went wrong."): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail[0]?.msg) return String(detail[0].msg);
  }
  return fallback;
}

// ----- Typed endpoint wrappers ------------------------------------------- //

export const authApi = {
  register: (data: { email: string; password: string; full_name?: string }) =>
    api.post<TokenResponse>("/auth/register", data).then((r) => r.data),
  login: (data: { email: string; password: string }) =>
    api.post<TokenResponse>("/auth/login", data).then((r) => r.data),
  me: () => api.get<User>("/auth/me").then((r) => r.data),
};

export const assessmentApi = {
  start: () => api.post<StartResponse>("/assessment/start").then((r) => r.data),
  current: () => api.get<CurrentQuestionResponse>("/assessment/current").then((r) => r.data),
  next: () => api.post<CurrentQuestionResponse>("/assessment/next").then((r) => r.data),
  skipSection: () =>
    api.post<CurrentQuestionResponse>("/assessment/skip-section").then((r) => r.data),
  answer: (data: { question_id: string; selected_option: number; time_taken_ms?: number }) =>
    api.post<AnswerResponse>("/assessment/answer", data).then((r) => r.data),
  finish: () => api.post<ScoreResponse>("/assessment/finish").then((r) => r.data),
  results: () => api.get<ScoreResponse>("/assessment/results").then((r) => r.data),
  review: () => api.get<ReviewResponse>("/assessment/review").then((r) => r.data),
};

export const adminApi = {
  statistics: () => api.get<StatisticsResponse>("/admin/statistics").then((r) => r.data),
  generationLogs: (limit = 50) =>
    api.get<GenerationLogEntry[]>(`/admin/generation-logs?limit=${limit}`).then((r) => r.data),
  prompts: () => api.get<PromptVersionResponse[]>("/admin/prompts").then((r) => r.data),
  generateQuestion: (data: { section: string; difficulty: string; category?: string }) =>
    api.post<GeneratedQuestionPreview>("/admin/generate-question", data).then((r) => r.data),
};
