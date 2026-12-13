import { useCallback, useEffect, useState } from 'react';
import {
  Activity,
  Building2,
  Lock,
  ShieldAlert,
  TrendingUp,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiClient } from '../api/client';
import type { CommandOverviewData } from '../api/types';
import {
  EmptyState,
  KpiCard,
  LoadingState,
  OfflineBanner,
  StatusBadge,
} from '../components/StateFeedback';

interface CommandOverviewViewProps {
  refreshSignal: number;
}

export function CommandOverviewView({ refreshSignal }: CommandOverviewViewProps) {
  const [data, setData] = useState<CommandOverviewData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [offline, setOffline] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    const res = await apiClient.getOverview();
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
    return <LoadingState message="Fetching global command overview..." />;
  }

  return (
    <div className="space-y-6">
      {error && (
        <OfflineBanner error={error} offline={offline} onRetry={() => void load()} />
      )}

      {!data ? (
        <EmptyState
          title="No Command Overview Telemetry Yet"
          description="Connect the FEDGUARD FastAPI backend to stream global AUC-PR, fraud catch rates, privacy budget consumption, and federation alerts."
          actionLabel="Check Backend"
          onAction={() => void load()}
        />
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <KpiCard
              label="Global AUC-PR"
              value={(data.global_auc_pr * 100).toFixed(2) + '%'}
              sublabel={`Round #${data.current_round}`}
              icon={<TrendingUp className="h-5 w-5" />}
              accent="emerald"
              trend={`Catch Rate: ${(data.fraud_catch_rate * 100).toFixed(1)}%`}
            />
            <KpiCard
              label="False Positive Rate"
              value={(data.false_positive_rate * 100).toFixed(2) + '%'}
              sublabel="Cross-bank calibrated threshold"
              icon={<ShieldAlert className="h-5 w-5" />}
              accent="cyan"
              trend="Target ceiling: < 1.50%"
            />
            <KpiCard
              label="Active Bank Nodes"
              value={`${data.active_banks} / ${data.total_banks}`}
              sublabel="Participating in current round"
              icon={<Building2 className="h-5 w-5" />}
              accent="slate"
              trend="Zero raw data leaves premises"
            />
            <KpiCard
              label="Privacy Budget (ε)"
              value={`${data.epsilon_spent.toFixed(2)} / ${data.epsilon_limit.toFixed(1)}`}
              sublabel="Differential Privacy ledger"
              icon={<Lock className="h-5 w-5" />}
              accent={
                data.epsilon_spent / Math.max(data.epsilon_limit, 0.01) > 0.85
                  ? 'amber'
                  : 'emerald'
              }
              trend={`${Math.max(0, data.epsilon_limit - data.epsilon_spent).toFixed(2)} ε remaining`}
            />
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5 lg:col-span-2">
              <div className="mb-4 flex items-center justify-between">
                <div>
                  <h2 className="text-sm font-semibold text-slate-100">
                    Global Federation Convergence
                  </h2>
                  <p className="text-xs text-slate-400">
                    AUC-PR &amp; F1 progression across federated rounds
                  </p>
                </div>
                <Activity className="h-4 w-4 text-emerald-400" />
              </div>

              {data.round_metrics.length === 0 ? (
                <EmptyState
                  title="No Round History"
                  description="Start a federated training round to observe convergence curves."
                />
              ) : (
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={data.round_metrics}>
                      <defs>
                        <linearGradient id="aucGradient" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#10b981" stopOpacity={0.35} />
                          <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis dataKey="round" stroke="#64748b" fontSize={12} />
                      <YAxis domain={[0, 1]} stroke="#64748b" fontSize={12} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#0f172a',
                          borderColor: '#334155',
                          borderRadius: '8px',
                          fontSize: '12px',
                        }}
                      />
                      <Area
                        type="monotone"
                        dataKey="global_auc_pr"
                        name="AUC-PR"
                        stroke="#10b981"
                        fill="url(#aucGradient)"
                        strokeWidth={2}
                      />
                      <Area
                        type="monotone"
                        dataKey="global_f1"
                        name="F1 Score"
                        stroke="#06b6d4"
                        fill="transparent"
                        strokeWidth={2}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
              <h2 className="text-sm font-semibold text-slate-100">
                Recent Federation Alerts
              </h2>
              <p className="mb-4 text-xs text-slate-400">
                Drift, poisoning, and privacy threshold events
              </p>

              {data.recent_alerts.length === 0 ? (
                <EmptyState
                  title="All Clear"
                  description="No drift or Byzantine anomalies reported."
                />
              ) : (
                <div className="space-y-3">
                  {data.recent_alerts.map((alert) => {
                    const tone =
                      alert.severity === 'critical' || alert.severity === 'high'
                        ? 'rose'
                        : alert.severity === 'medium'
                          ? 'amber'
                          : 'slate';
                    return (
                      <div
                        key={alert.id}
                        className="rounded-lg border border-slate-800 bg-slate-950/60 p-3"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-semibold text-slate-200">
                            {alert.source_bank}
                          </span>
                          <StatusBadge label={alert.severity} tone={tone} />
                        </div>
                        <p className="mt-1.5 text-xs text-slate-300">
                          {alert.message}
                        </p>
                        <p className="mt-1 text-[11px] text-slate-500">
                          {alert.category} · {alert.timestamp}
                        </p>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
