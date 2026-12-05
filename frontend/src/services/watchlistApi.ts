import type { Stock, StockListResponse } from '@/types/stock';

import { apiFetch } from './api';

export const getWatchlist = (boot?: 'watchlist'): Promise<Stock[]> =>
  apiFetch<StockListResponse>('/watchlist', { boot }).then((data) => data.results);

export const addToWatchlist = (symbol: string): Promise<void> =>
  apiFetch('/watchlist', { method: 'POST', body: { symbol } });

export const removeFromWatchlist = (symbol: string): Promise<void> =>
  apiFetch(`/watchlist/${encodeURIComponent(symbol)}`, { method: 'DELETE' });

export const reorderWatchlist = (symbols: string[]): Promise<void> =>
  apiFetch('/watchlist/reorder', { method: 'PUT', body: { symbols } });

export const refreshStock = (symbol: string): Promise<void> =>
  apiFetch(`/watchlist/${encodeURIComponent(symbol)}/refresh`, { method: 'POST' });
