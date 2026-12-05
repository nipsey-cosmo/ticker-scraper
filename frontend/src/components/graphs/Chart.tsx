import { useEffect, useRef } from 'react';

import Plotly from '@/lib/plotly';

import { CONFIG } from './theme';

interface ChartProps {
  data: unknown[];
  layout: object;
  label: string;
  height?: number;
}

// WORKAROUND: see ADR-0024
const Chart = ({ data, layout, label, height = 360 }: ChartProps) => {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (ref.current) Plotly.react(ref.current, data, layout, CONFIG);
  }, [data, layout]);

  useEffect(() => {
    const element = ref.current;
    // WORKAROUND: see ADR-0024
    return () => {
      if (element) Plotly.purge(element);
    };
  }, []);

  return <div ref={ref} role="img" aria-label={label} style={{ width: '100%', height }} />;
};

export default Chart;
