import { useCallback, useEffect, useState } from 'react';
import { Building2, KeyRound, Lock, ShieldCheck } from 'lucide-react';
import { apiClient } from '../api/client';
import type { BankNetworkData, BankStatus } from '../api/types';
import {
  EmptyState,
  KpiCard,
  LoadingState,
  OfflineBanner,
  StatusBadge,
} from '../components/StateFeedback';

interface BankNetworkViewProps {
  refreshSignal: number;
}

const STATUS_TONE: Record<BankStatus, 'emerald' | 'cyan' | 'rose' | 'slate'> = {
  online: 'emerald',
  training: 'cyan',
  quarantined: 'rose',
  offline: 'slate',
};

export function BankNetworkView({ refreshSignal }: BankNetworkViewProps) {
  const [data, setData] = useState<BankNetworkData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [offline, setOffline] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    const res = await apiClient.getBankNetwork();
    if (res.ok) {
      setData(res.data);
      setError(null);
      setOffline(false);
    } else {
      setError(res.error);
      setOffline(res.offline);
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    void load();
  }, [load, refreshSignal]);

  if (loading && !data) {
    return <LoadingState message="Loading federated bank nodes & privacy ledger..." />;
  }

  return (
    <div className="space-y-6">
      {error && (
        <OfflineBanner error={error} offline={offline} onRetry={() => void load()} />
      )}

      {!data ? (
        <EmptyState
          title="No Bank Nodes Registered"
          description="Once the FEDGUARD coordinator is running, participating financial institutions and their differential privacy budgets will appear here."
          actionLabel="Refresh Network"
          onAction={() => void load()}
        />
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <KpiCard
              label="DP Mechanism"
              value={data.dp_mechanism}
              sublabel="Renyi Differential Privacy"
              icon={<Lock className="h-5 w-5" />}
              accent="emerald"
            />
            <KpiCard
              label="Noise Multiplier (σ)"
              value={data.noise_multiplier.toFixed(2)}
              sublabel="Gaussian gradient perturbation"
              icon={<KeyRound className="h-5 w-5" />}
              accent="cyan"
            />
            <KpiCard
              label="Clipping Norm (C)"
              value={data.clipping_norm.toFixed(2)}
              sublabel="Per-sample L2 bound"
              icon={<ShieldCheck className="h-5 w-5" />}
              accent="slate"
            />
            <KpiCard
              label="Secure Aggregation"
              value={data.secure_aggregation ? 'Enabled' : 'Disabled'}
              sublabel={`${data.banks.length} registered institutions`}
              icon={<Building2 className="h-5 w-5" />}
              accent={data.secure_aggregation ? 'emerald' : 'amber'}
            />
          </div>

          <div className="overflow-hidden rounded-xl border border-slate-800 bg-slate-900/60">
            <div className="border-b border-slate-800 px-5 py-4">
              <h2 className="text-sm font-semibold text-slate-100">
                Participating Bank Institutions
              </h2>
              <p className="text-xs text-slate-400">
                Local data remains sovereign inside each bank&apos;s enclave
              </p>
            </div>

            {data.banks.length === 0 ? (
              <div className="p-6">
                <EmptyState
                  title="Zero Institutions Connected"
                  description="Start Flower bank clients to register them with the coordinator."
                />
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-800 bg-slate-950/60 text-[11px] uppercase tracking-wider text-slate-400">
                    <tr>
                      <th className="px-4 py-3">Institution</th>
                      <th className="px-4 py-3">Region</th>
                      <th className="px-4 py-3">Status</th>
                      <th className="px-4 py-3 text-right">Samples</th>
                      <th className="px-4 py-3 text-right">Local AUC-PR</th>
                      <th className="px-4 py-3">Privacy Budget (ε)</th>
                      <th className="px-4 py-3 text-right">Drift Score</th>
                      <th className="px-4 py-3">Last Sync</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/80">
                    {data.banks.map((bank) => {
                      const ratio = Math.min(
                        100,
                        (bank.epsilon_spent / Math.max(bank.epsilon_budget, 0.01)) * 100,
                      );
                      return (
                        <tr key={bank.bank_id} className="hover:bg-slate-800/30">
                          <td className="px-4 py-3">
                            <p className="font-semibold text-slate-100">{bank.name}</p>
                            <p className="font-mono text-[11px] text-slate-500">
                              {bank.bank_id}
                            </p>
                          </td>
                          <td className="px-4 py-3 text-slate-300">{bank.region}</td>
                          <td className="px-4 py-3">
                            <StatusBadge
                              label={bank.status}
                              tone={STATUS_TONE[bank.status]}
                            />
                          </td>
                          <td className="px-4 py-3 text-right tabular-nums text-slate-200">
                            {bank.samples_count.toLocaleString()}
                          </td>
                          <td className="px-4 py-3 text-right tabular-nums text-emerald-300">
                            {(bank.local_auc_pr * 100).toFixed(2)}%
                          </td>
                          <td className="px-4 py-3">
                            <div className="w-36">
                              <div className="flex justify-between text-[11px] tabular-nums text-slate-300">
                                <span>{bank.epsilon_spent.toFixed(2)}</span>
                                <span className="text-slate-500">
                                  / {bank.epsilon_budget.toFixed(1)}
                                </span>
                              </div>
                              <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                                <div
                                  className={`h-full rounded-full ${
                                    ratio > 85 ? 'bg-amber-400' : 'bg-emerald-400'
                                  }`}
                                  style={{ width: `${ratio}%` }}
                                />
                              </div>
                            </div>
                          </td>
                          <td className="px-4 py-3 text-right tabular-nums text-slate-300">
                            {bank.drift_score.toFixed(3)}
                          </td>
                          <td className="px-4 py-3 text-slate-400">
                            {bank.last_sync}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
