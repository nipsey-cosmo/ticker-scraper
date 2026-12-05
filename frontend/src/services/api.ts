import { API_BASE_URL } from '@/config/api';

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = 'ApiError';
  }

  get isConflict() {
    return this.status === 409;
  }

  get isUnavailable() {
    return this.status === 503;
  }
}

export type BootKey = 'watchlist' | 'trending' | 'latest' | 'movers';

declare global {
  interface Window {
    __BOOT__?: Partial<Record<BootKey, Promise<unknown>>>;
    __BOOT_BASE__?: string;
  }
}

// WORKAROUND: see ADR-0022
const takeBoot = <T>(key: BootKey): Promise<T> | null => {
  const boot = window.__BOOT__;
  if (!boot?.[key] || window.__BOOT_BASE__ !== API_BASE_URL) return null;
  const promise = boot[key] as Promise<T>;
  delete boot[key];
  return promise;
};

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'DELETE';
  body?: unknown;
  params?: Record<string, string | number | undefined | null>;
  signal?: AbortSignal;
  boot?: BootKey;
}

export const apiFetch = async <T>(path: string, options: RequestOptions = {}): Promise<T> => {
  const { method = 'GET', body, params, signal, boot } = options;

  if (boot) {
    const preloaded = takeBoot<T>(boot);
    // WORKAROUND: see ADR-0022
    if (preloaded) return preloaded.catch(() => apiFetch<T>(path, { ...options, boot: undefined }));
  }

  const url = new URL(`${API_BASE_URL}${path}`);
  if (params) {
    for (const [key, value] of Object.entries(params)) {
      if (value !== undefined && value !== null && value !== '') {
        url.searchParams.set(key, String(value));
      }
    }
  }

  const response = await fetch(url, {
    method,
    signal,
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });

  if (!response.ok) {
    throw new ApiError(response.status, await errorMessage(response));
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
};

const errorMessage = async (response: Response): Promise<string> => {
  try {
    const body = await response.json();
    // WORKAROUND: see ADR-0020
    if (typeof body?.detail === 'string') return body.detail;
    if (Array.isArray(body?.detail)) {
      return body.detail.map((d: { msg?: string }) => d.msg).filter(Boolean).join(', ');
    }
  } catch {
    /* not JSON — fall through to the status text */
  }
  return response.statusText || `Request failed (${response.status})`;
};
