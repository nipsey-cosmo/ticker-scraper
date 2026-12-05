import type { NewsArticle } from '@/types/stock';

interface HeadlineProps {
  article: NewsArticle;
  onOpen: (article: NewsArticle) => void;
}

// WORKAROUND: see ADR-0026
const Headline = ({ article, onOpen }: HeadlineProps) => (
  <button
    type="button"
    onClick={() => onOpen(article)}
    className="text-left hover:underline"
  >
    {article.title}
  </button>
);

export default Headline;
