import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Suspense, lazy } from 'react';

import { usePath } from './lib/router';
import Home from './pages/Home';

const Graphs = lazy(() => import('./pages/Graphs'));

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

const Routes = () => {
  const path = usePath();

  if (path === '/graphs') {
    return (
      <Suspense fallback={<div className="min-h-screen bg-paper" />}>
        <Graphs />
      </Suspense>
    );
  }
  return <Home />;
};

const App = () => (
  <QueryClientProvider client={queryClient}>
    <Routes />
  </QueryClientProvider>
);

export default App;
