import { useCallback, useEffect, useState } from 'react';
import { apiClient } from './api/client';
import type { HealthStatus, ViewId } from './api/types';
import { Layout } from './components/Layout';
import { BankNetworkView } from './views/BankNetworkView';
import { CommandOverviewView } from './views/CommandOverviewView';
import { ExperimentsReportsView } from './views/ExperimentsReportsView';
import { FraudScoringView } from './views/FraudScoringView';
import { GovernanceView } from './views/GovernanceView';
import { TrainingAuraView } from './views/TrainingAuraView';

export function App() {
  const [activeView, setActiveView] = useState<ViewId>('overview');
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [backendOnline, setBackendOnline] = useState(false);
  const [refreshSignal, setRefreshSignal] = useState(0);

  const checkHealth = useCallback(async () => {
    const res = await apiClient.getHealth();
    if (res.ok) {
      setHealth(res.data);
      setBackendOnline(res.data.status !== 'offline');
    } else {
      setHealth(null);
      setBackendOnline(false);
    }
  }, []);

  useEffect(() => {
    void checkHealth();
  }, [checkHealth, refreshSignal]);

  const handleRefresh = () => {
    setRefreshSignal((prev) => prev + 1);
  };

  return (
    <Layout
      activeView={activeView}
      onSelectView={setActiveView}
      health={health}
      backendOnline={backendOnline}
      onRefresh={handleRefresh}
    >
      {activeView === 'overview' && (
        <CommandOverviewView refreshSignal={refreshSignal} />
      )}
      {activeView === 'network' && (
        <BankNetworkView refreshSignal={refreshSignal} />
      )}
      {activeView === 'training' && (
        <TrainingAuraView refreshSignal={refreshSignal} />
      )}
      {activeView === 'scoring' && (
        <FraudScoringView refreshSignal={refreshSignal} />
      )}
      {activeView === 'governance' && (
        <GovernanceView refreshSignal={refreshSignal} />
      )}
      {activeView === 'experiments' && (
        <ExperimentsReportsView refreshSignal={refreshSignal} />
      )}
    </Layout>
  );
}

export default App;
