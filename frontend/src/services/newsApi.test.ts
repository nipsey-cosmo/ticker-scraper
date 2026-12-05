import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { getNews, getTrendingNews } from './newsApi';

const mockFetch = vi.fn();

beforeEach(() => {
  mockFetch.mockReset();
  mockFetch.mockResolvedValue(
    new Response(JSON.stringify({ results: [] }), {
      status: 200,
      headers: { 'Content-Type': 'application/json' },
    }),
  );
  vi.stubGlobal('fetch', mockFetch);
});

afterEach(() => vi.unstubAllGlobals());

const requestedUrl = () => new URL(mockFetch.mock.calls[0][0].toString());

describe('news queries', () => {
  it('sends the ticker filter to the server rather than filtering locally', async () => {
    await getNews({ symbols: ['TSLA'] });
    const url = requestedUrl();
    expect(url.pathname).toBe('/news');
    expect(url.searchParams.get('symbols')).toBe('TSLA');
  });

  it('omits the symbol param entirely when nothing is filtered', async () => {
    await getNews({ days: 14 });
    expect(requestedUrl().searchParams.has('symbols')).toBe(false);
  });

  it('pages the river by offset', async () => {
    await getNews({ limit: 20, offset: 40 });
    const url = requestedUrl();
    expect(url.searchParams.get('limit')).toBe('20');
    expect(url.searchParams.get('offset')).toBe('40');
  });

  it('sends offset 0 as a real value, not a dropped falsy one', async () => {
    await getNews({ offset: 0 });
    expect(requestedUrl().searchParams.get('offset')).toBe('0');
  });

  it('asks the trending endpoint for its own ranking', async () => {
    await getTrendingNews({ days: 2, perStock: 3, limit: 12 });
    const url = requestedUrl();
    expect(url.pathname).toBe('/news/trending');
    expect(url.searchParams.get('per_stock')).toBe('3');
  });

  it('searches the server, not the loaded page', async () => {
    await getNews({ q: 'launch failure' });
    expect(requestedUrl().searchParams.get('q')).toBe('launch failure');
  });

  it('sorts on the server, not the loaded page', async () => {
    await getNews({ sort: 'sentiment' });
    expect(requestedUrl().searchParams.get('sort')).toBe('sentiment');
  });

  it('sends the sector filter to the server', async () => {
    await getNews({ sector: 'Aerospace & Defense' });
    expect(requestedUrl().searchParams.get('sector')).toBe('Aerospace & Defense');
  });

  it('drops an empty search rather than sending q=', async () => {
    await getNews({ q: '', sector: '' });
    const url = requestedUrl();
    expect(url.searchParams.has('q')).toBe(false);
    expect(url.searchParams.has('sector')).toBe(false);
  });

  it('narrows the lead section by sector too', async () => {
    await getTrendingNews({ sector: 'Industrials' });
    expect(requestedUrl().searchParams.get('sector')).toBe('Industrials');
  });
});
