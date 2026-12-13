import { useCallback, useEffect, useState } from 'react';
import { FileSpreadsheet, FlaskConical } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiClient } from '../api/client';
import type { ExperimentsData } from '../api/types';
import {
  EmptyState,
  LoadingState,
  OfflineBanner,
  StatusBadge,
} from '../components/StateFeedback';

interface ExperimentsReportsViewProps {
  refreshSignal: number;
}

export function ExperimentsReportsView({
  refreshSignal,
}: ExperimentsReportsViewProps) {
  const [data, setData] = useState<ExperimentsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [offline, setOffline] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    const res = await apiClient.getExperiments();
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
    return <LoadingState message="Loading experiment benchmarks & compliance reports..." />;
  }

  return (
    <div className="space-y-6">
      {error && (
        <OfflineBanner error={error} offline={offline} onRetry={() => void load()} />
      )}

      {!data ? (
        <EmptyState
          title="No Experiments or Reports Recorded"
          description="Run ablation benchmarks (FedAvg vs. FedProx vs. AURA-Adaptive) on the backend to compare AUC-PR, F1, and Byzantine resilience."
          actionLabel="Refresh"
          onAction={() => void load()}
        />
      ) : (
        <>
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
            <div className="mb-4 flex items-center gap-2">
              <FlaskConical className="h-4 w-4 text-emerald-400" />
              <h2 className="text-sm font-semibold text-slate-100">
                Strategy Benchmark Comparison
              </h2>
            </div>

            {data.runs.length === 0 ? (
              <EmptyState
                title="No Benchmark Runs"
                description="Execute an experiment suite to populate strategy comparisons."
              />
            ) : (
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.runs}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="name" stroke="#64748b" fontSize={12} />
                    <YAxis domain={[0, 1]} stroke="#64748b" fontSize={12} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#0f172a',
                        borderColor: '#334155',
                        borderRadius: '8px',
                        fontSize: '12px',
                      }}
                    />
                    <Legend />
                    <Bar dataKey="auc_pr" name="AUC-PR" fill="#10b981" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="f1_score" name="F1 Score" fill="#06b6d4" radius={[4, 4, 0, 0]} />
                    <Bar
                      dataKey="byzantine_resilience"
                      name="Byzantine Resilience"
                      fill="#f59e0b"
                      radius={[4, 4, 0, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="overflow-hidden rounded-xl border border-slate-800 bg-slate-900/60">
              <div className="border-b border-slate-800 px-5 py-3">
                <h3 className="text-sm font-semibold text-slate-100">
                  Experiment Runs
                </h3>
              </div>
              {data.runs.length === 0 ? (
                <div className="p-5">
                  <EmptyState
                    title="No Runs"
                    description="No experiment runs logged."
                  />
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-slate-800 bg-slate-950/60 text-[11px] uppercase tracking-wider text-slate-400">
                      <tr>
                        <th className="px-4 py-2.5">Run</th>
                        <th className="px-4 py-2.5">Strategy</th>
                        <th className="px-4 py-2.5 text-right">ε</th>
                        <th className="px-4 py-2.5 text-right">AUC-PR</th>
                        <th className="px-4 py-2.5">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/80">
                      {data.runs.map((run) => (
                        <tr key={run.run_id} className="hover:bg-slate-800/30">
                          <td className="px-4 py-2.5 font-medium text-slate-100">
                            {run.name}
                          </td>
                          <td className="px-4 py-2.5 text-slate-300">
                            {run.strategy}
                          </td>
                          <td className="px-4 py-2.5 text-right tabular-nums text-slate-300">
                            {run.dp_epsilon.toFixed(2)}
                          </td>
                          <td className="px-4 py-2.5 text-right tabular-nums text-emerald-300">
                            {(run.auc_pr * 100).toFixed(2)}%
                          </td>
                          <td className="px-4 py-2.5">
                            <StatusBadge
                              label={run.status}
                              tone={
                                run.status === 'completed'
                                  ? 'emerald'
                                  : run.status === 'running'
                                    ? 'cyan'
                                    : 'rose'
                              }
                            />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            <div className="overflow-hidden rounded-xl border border-slate-800 bg-slate-900/60">
              <div className="flex items-center gap-2 border-b border-slate-800 px-5 py-3">
                <FileSpreadsheet className="h-4 w-4 text-cyan-400" />
                <h3 className="text-sm font-semibold text-slate-100">
                  Generated Compliance &amp; Evaluation Reports
                </h3>
              </div>
              {data.reports.length === 0 ? (
                <div className="p-5">
                  <EmptyState
                    title="No Reports Generated"
                    description="Exported evaluation and regulatory compliance reports will appear here."
                  />
                </div>
              ) : (
                <div className="divide-y divide-slate-800/80">
                  {data.reports.map((rep) => (
                    <div
                      key={rep.report_id}
                      className="flex items-center justify-between px-5 py-3 hover:bg-slate-800/30"
                    >
                      <div>
                        <p className="text-xs font-semibold text-slate-100">
                          {rep.title}
                        </p>
                        <p className="text-[11px] text-slate-400">
                          {rep.scope} · {rep.generated_at}
                        </p>
                      </div>
                      <StatusBadge label={rep.format} tone="cyan" />
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
