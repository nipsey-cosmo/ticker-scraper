export interface Stock {
  symbol: string;
  name: string | null;
  type: string | null;
  sector: string | null;
  industry: string | null;
  currencyCode: string | null;
  exchange: string | null;
  yahooSymbol: string | null;
  price: number | null;
  change: number | null;
  changePercent: number | null;
  priceUpdatedAt: string | null;
}

export type Relevance = 'direct' | 'related';

export type Impact = 'high' | 'medium' | 'low';

export interface NewsArticle {
  id: string;
  short_name: string;
  title: string;
  url: string;
  publish_time: string;
  source: string;
  source_domain: string | null;
  source_url: string | null;
  source_type: string | null;
  relevance: Relevance;
  lang: string | null;
  image: string | null;
  description: string | null;
  sentiment: number | null;
  ai_summary: string | null;
  // WORKAROUND: see ADR-0020
  impact?: Impact | null;
  movePercent?: number | null;
}

export interface PricePoint {
  ts: string;
  close: number;
}

export interface PriceSeries {
  symbol: string;
  currency: string | null;
  price: number | null;
  change: number | null;
  changePercent: number | null;
  points: PricePoint[];
}

export interface TrendingStock {
  symbol: string;
  name: string | null;
  articleCount: number;
  avgSentiment: number | null;
  changePercent: number | null;
}

export interface Trending {
  mostDiscussed: TrendingStock[];
  mostPositive: TrendingStock[];
  negativeSpikes: TrendingStock[];
}

export interface Mover {
  symbol: string;
  name: string | null;
  price: number | null;
  currencyCode: string | null;
  changePercent: number | null;
  sentiment: number | null;
  sentimentDelta: number | null;
  articleCount: number;
}

export interface SentimentHistory {
  short_name: string;
  date: string;
  avg_sentiment: number | null;
  article_count: number;
  positive_count: number;
  negative_count: number;
  neutral_count: number;
}

export interface AISummary {
  id?: number;
  symbol?: string;
  ai_summary: string;
  cached: boolean;
}

export interface SourceCount {
  source: string;
  article_count: number;
}

export interface Sector {
  sector: string;
  level: 'group' | 'industry';
  group: string | null;
  stockCount: number;
}

export interface StockListResponse {
  results: Stock[];
}

export interface SectorListResponse {
  results: Sector[];
}

export interface NewsListResponse {
  results: NewsArticle[];
}
