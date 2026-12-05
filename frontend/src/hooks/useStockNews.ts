import { useInfiniteQuery, useQuery } from '@tanstack/react-query';
import { useCallback } from 'react';

import { STALE_TIME } from '@/config/api';
import { getNews, getTrendingNews, type SortKey } from '@/services/newsApi';
import type { NewsArticle } from '@/types/stock';

export type { SortKey };

export interface FeedFilter {
  symbol: string | null;
  query: string;
  sector: string | null;
  sort: SortKey;
}

export const DEFAULT_FILTER: FeedFilter = {
  symbol: null,
  query: '',
  sector: null,
  sort: 'recent',
};

export const isSearching = (filter: FeedFilter) => filter.query.trim().length > 0;

const isDefault = (filter: FeedFilter) =>
  !filter.symbol && !filter.query && !filter.sector && filter.sort === 'recent';

const asSymbols = (filter: FeedFilter) => (filter.symbol ? [filter.symbol] : undefined);

// WORKAROUND: see ADR-0022
const bootable = <K extends string>(filter: FeedFilter, key: K) =>
  isDefault(filter) ? key : undefined;

// WORKAROUND: see ADR-0010
export const dedupeByUrl = (articles: NewsArticle[]): NewsArticle[] => {
  const seen = new Set<string>();
  const kept: NewsArticle[] = [];
  for (const article of articles) {
    if (seen.has(article.url)) continue;
    seen.add(article.url);
    kept.push(article);
  }
  return kept;
};

export const TRENDING_LIMIT = 12;

// WORKAROUND: see ADR-0022
export const trendingQuery = (filter: FeedFilter) => ({
  symbols: asSymbols(filter),
  sector: filter.sector ?? undefined,
  days: filter.symbol ? 14 : 2,
  perStock: filter.symbol ? TRENDING_LIMIT : 3,
  limit: TRENDING_LIMIT,
});

export const useTrendingNews = (filter: FeedFilter = DEFAULT_FILTER) =>
  useQuery({
    queryKey: ['news', 'trending', filter.symbol, filter.sector],
    queryFn: ({ signal }) =>
      getTrendingNews(trendingQuery(filter), signal, bootable(filter, 'trending')),
    select: dedupeByUrl,
    // WORKAROUND: see ADR-0022
    enabled: !isSearching(filter),
    staleTime: STALE_TIME.news,
  });

export const LATEST_FETCH = 40;
export const LATEST_SHOWN = 14;

const PER_SOURCE = 2;
const PER_SYMBOL = 3;

export const diversify = (articles: NewsArticle[], capSymbols: boolean): NewsArticle[] => {
  const bySource = new Map<string, number>();
  const bySymbol = new Map<string, number>();
  const kept: NewsArticle[] = [];

  for (const article of dedupeByUrl(articles)) {
    if (kept.length >= LATEST_SHOWN) break;
    const source = article.source_domain ?? article.source;
    const sourceCount = bySource.get(source) ?? 0;
    const symbolCount = bySymbol.get(article.short_name) ?? 0;
    if (sourceCount >= PER_SOURCE) continue;
    if (capSymbols && symbolCount >= PER_SYMBOL) continue;
    bySource.set(source, sourceCount + 1);
    bySymbol.set(article.short_name, symbolCount + 1);
    kept.push(article);
  }
  return kept;
};

export const useLatestNews = (filter: FeedFilter = DEFAULT_FILTER) => {
  // WORKAROUND: see ADR-0022
  const select = useCallback(
    (articles: NewsArticle[]) => diversify(articles, filter.symbol === null),
    [filter.symbol],
  );

  return useQuery({
    queryKey: ['news', 'latest', filter.symbol, filter.sector],
    queryFn: ({ signal }) =>
      getNews(
        {
          symbols: asSymbols(filter),
          sector: filter.sector ?? undefined,
          days: 14,
          relevance: 'direct',
          limit: LATEST_FETCH,
        },
        signal,
        bootable(filter, 'latest'),
      ),
    select,
    enabled: !isSearching(filter),
    staleTime: STALE_TIME.news,
  });
};

export const RIVER_PAGE_SIZE = 50;

// WORKAROUND: see ADR-0022
export const useNewsRiver = (filter: FeedFilter = DEFAULT_FILTER) =>
  useInfiniteQuery({
    // WORKAROUND: see ADR-0022
    queryKey: ['news', 'river', filter.symbol, filter.query, filter.sector, filter.sort],
    initialPageParam: 0,
    queryFn: ({ pageParam, signal }) =>
      getNews(
        {
          symbols: asSymbols(filter),
          q: filter.query.trim() || undefined,
          sector: filter.sector ?? undefined,
          sort: filter.sort,
          days: 90,
          limit: RIVER_PAGE_SIZE,
          offset: (pageParam as number) * RIVER_PAGE_SIZE,
        },
        signal,
      ),
    // WORKAROUND: see ADR-0022
    getNextPageParam: (lastPage: NewsArticle[], allPages) =>
      lastPage.length < RIVER_PAGE_SIZE ? undefined : allPages.length,
    staleTime: STALE_TIME.news,
  });
