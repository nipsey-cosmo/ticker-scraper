import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { getConfig, setConfig, type AppConfig, type ConfigUpdate } from '@/services/configApi';

export const CONFIG_KEY = ['config'] as const;

export const useAppConfig = () => {
  const queryClient = useQueryClient();

  const query = useQuery({
    queryKey: CONFIG_KEY,
    queryFn: getConfig,
    staleTime: Infinity,
  });

  const mutation = useMutation({
    mutationFn: (update: ConfigUpdate) => setConfig(update),
    onSuccess: (config: AppConfig) => queryClient.setQueryData(CONFIG_KEY, config),
  });

  return {
    config: query.data,
    loading: query.isLoading,
    error: query.error instanceof Error ? query.error.message : null,
    saving: mutation.isPending,
    update: (patch: ConfigUpdate) => mutation.mutateAsync(patch),
  };
};
