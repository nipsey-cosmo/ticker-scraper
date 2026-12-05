import type { Impact } from '@/types/stock';

interface ImpactTagProps {
  impact: Impact | null | undefined;
}

const STYLES: Record<Impact, string> = {
  high: 'border-claret text-claret font-semibold',
  medium: 'text-ink',
  low: 'text-ink-muted',
};

const ImpactTag = ({ impact }: ImpactTagProps) => {
  if (!impact) return null;

  return (
    <span className={`ft-chip uppercase tracking-wide ${STYLES[impact]}`}>
      {impact}
      <span className="sr-only"> impact</span>
    </span>
  );
};

export default ImpactTag;
