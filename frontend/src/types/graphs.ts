export type Bucket = 'day' | 'week' | 'month';

// WORKAROUND: see ADR-0024
export interface BarSeries {
  bucket: Bucket;
  buckets: string[];
  labels: string[];
  open: (number | null)[];
  high: (number | null)[];
  low: (number | null)[];
  close: (number | null)[];
  articles: number[];
}

export interface StockGraph {
  symbol: string;
  name: string | null;
  currency: string | null;
  bucket: Bucket;
  buckets: string[];
  labels: string[];
  close: (number | null)[];
  bars: BarSeries;
  maShort: (number | null)[];
  maLong: (number | null)[];
  maShortWindow: number;
  maLongWindow: number;
  drawdown: (number | null)[];
  sentiment: (number | null)[];
  articles: number[];
  positive: number[];
  negative: number[];
  neutral: number[];
  samples: number[][];
  periodReturn: number | null;
  returnFrom: string | null;
  returnTo: string | null;
  maxDrawdown: number | null;
  correlation: number | null;
  totalArticles: number;
  dataThrough: string | null;
}

export interface UniverseStock {
  symbol: string;
  name: string | null;
  sector: string | null;
  sentiment: (number | null)[];
  articles: number[];
  latestSentiment: number | null;
  sentimentChange: number | null;
  periodReturn: number | null;
  returnFrom: string | null;
  returnTo: string | null;
  divergence: number | null;
  totalArticles: number;
}

export interface UniverseGraph {
  bucket: Bucket;
  buckets: string[];
  labels: string[];
  stocks: UniverseStock[];
  dataThrough: string | null;
}

export const TIMEFRAMES = [
  { days: 7, label: '7 days' },
  { days: 30, label: '30 days' },
  { days: 90, label: '90 days' },
  { days: 365, label: '1 year' },
] as const;

export const DEFAULT_DAYS = 30;

export const BUCKET_NOUN: Record<Bucket, string> = {
  day: 'day',
  week: 'week',
  month: 'month',
};
