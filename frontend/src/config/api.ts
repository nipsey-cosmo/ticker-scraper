export const API_BASE_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:5000';

export const STALE_TIME = {
  quotes: 60_000,
  news: 60_000,
  search: 30_000,
  insights: 120_000,
  prices: 300_000,
} as const;
