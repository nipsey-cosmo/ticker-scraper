import { useQuery } from '@tanstack/react-query';

import { STALE_TIME } from '@/config/api';
import { getSectors } from '@/services/stockApi';

export const useSectors = () =>
  useQuery({
    queryKey: ['sectors'],
    queryFn: getSectors,
    staleTime: STALE_TIME.search,
  });
