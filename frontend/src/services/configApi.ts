import { apiFetch } from './api';

export interface AppConfig {
  llmScraping: boolean;
  aiSummaries: boolean;
  keyPresent: boolean;
  keyRejected: boolean;
  scrapingGradesImpact: boolean;
  summariesAvailable: boolean;
}

export type ConfigUpdate = Partial<Pick<AppConfig, 'llmScraping' | 'aiSummaries'>>;

export const getConfig = (): Promise<AppConfig> => apiFetch<AppConfig>('/config');

export const setConfig = (update: ConfigUpdate): Promise<AppConfig> =>
  apiFetch<AppConfig>('/config', { method: 'PUT', body: update });

export const describeChange = (patch: ConfigUpdate, next: AppConfig): string | null => {
  if (patch.llmScraping !== undefined) {
    if (!next.llmScraping) {
      return 'LLM scraping off — news still scrapes, just without impact grading.';
    }
    return next.scrapingGradesImpact
      ? 'LLM scraping on — new articles will be graded for impact.'
      : 'LLM scraping on, but there is no usable DSEEK key yet.';
  }

  if (patch.aiSummaries !== undefined) {
    if (!next.aiSummaries) return 'AI summaries off.';
    return next.summariesAvailable
      ? 'AI summaries on.'
      : 'AI summaries on, but there is no usable DSEEK key yet.';
  }

  return null;
};
