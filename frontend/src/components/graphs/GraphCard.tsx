import type { ReactNode } from 'react';

interface GraphCardProps {
  index: string;
  title: string;
  caveat?: string;
  children: ReactNode;
}

const GraphCard = ({ index, title, caveat, children }: GraphCardProps) => (
  <article id={`chart-${index}`} className="ft-section scroll-mt-4">
    <div className="flex items-baseline justify-between gap-4">
      <h3 className="ft-headline min-w-0 text-lg">
        <span className="mr-2 font-mono text-[11px] align-middle text-ftblue">{index}</span>
        {title}
      </h3>
      {caveat && <span className="ft-chip shrink-0 uppercase">{caveat}</span>}
    </div>

    <div className="mt-3">{children}</div>
  </article>
);

export default GraphCard;
