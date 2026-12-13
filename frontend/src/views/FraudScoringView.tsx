import { useCallback, useEffect, useState } from 'react';
import { Send, ShieldAlert } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiClient } from '../api/client';
import type { FraudScoreRequest, FraudScoreResponse } from '../api/types';
import {
  EmptyState,
  LoadingState,
  OfflineBanner,
  StatusBadge,
} from '../components/StateFeedback';

interface FraudScoringViewProps {
  refreshSignal: number;
}

const INITIAL_REQUEST: FraudScoreRequest = {
  transaction_id: 'TXN-904821',
  amount: 2450.0,
  merchant_category: 'cross_border_wire',
  channel: 'online',
  country_mismatch: true,
  velocity_1h: 5,
  device_trust_score: 0.32,
};

export function FraudScoringView({ refreshSignal }: FraudScoringViewProps) {
  const [form, setForm] = useState<FraudScoreRequest>(INITIAL_REQUEST);
  const [activeResult, setActiveResult] = useState<FraudScoreResponse | null>(null);
  const [recent, setRecent] = useState<FraudScoreResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [offline, setOffline] = useState(false);

  const loadRecent = useCallback(async () => {
    setLoading(true);
    const res = await apiClient.getRecentScores();
    if (res.ok) {
      setRecent(res.data);
      if (res.data.length > 0 && !activeResult) {
        setActiveResult(res.data[0]);
      }
      setError(null);
      setOffline(false);
    } else {
      setError(res.error);
      setOffline(res.offline);
    }
    setLoading(false);
  }, [activeResult]);

  useEffect(() => {
    void loadRecent();
  }, [loadRecent, refreshSignal]);

  const handleEvaluate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    const res = await apiClient.scoreTransaction(form);
    if (res.ok) {
      setActiveResult(res.data);
      setRecent((prev) => [res.data, ...prev.slice(0, 9)]);
      setError(null);
      setOffline(false);
    } else {
      setError(res.error);
      setOffline(res.offline);
    }
    setSubmitting(false);
  };

  if (loading && recent.length === 0 && !activeResult && !error) {
    return <LoadingState message="Loading fraud scoring engine..." />;
  }

  return (
    <div className="space-y-6">
      {error && (
        <OfflineBanner
          error={error}
          offline={offline}
          onRetry={() => void loadRecent()}
        />
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Transaction Evaluator Form */}
        <form
          onSubmit={(e) => void handleEvaluate(e)}
          className="space-y-3 rounded-xl border border-slate-800 bg-slate-900/60 p-5"
        >
          <div className="flex items-center gap-2">
            <ShieldAlert className="h-4 w-4 text-cyan-400" />
            <h2 className="text-sm font-semibold text-slate-100">
              Real-Time Transaction Scorer
            </h2>
          </div>
          <p className="text-xs text-slate-400">
            Submit transaction features to the global federated model
          </p>

          <label className="block text-xs">
            <span className="text-slate-300">Transaction ID</span>
            <input
              type="text"
              value={form.transaction_id}
              onChange={(e) =>
                setForm({ ...form, transaction_id: e.target.value })
              }
              className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 font-mono text-xs text-slate-100 focus:border-emerald-500 focus:outline-none"
              required
            />
          </label>

          <div className="grid grid-cols-2 gap-3">
            <label className="block text-xs">
              <span className="text-slate-300">Amount (USD)</span>
              <input
                type="number"
                step="0.01"
                value={form.amount}
                onChange={(e) =>
                  setForm({ ...form, amount: Number(e.target.value) })
                }
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100 focus:border-emerald-500 focus:outline-none"
                required
              />
            </label>

            <label className="block text-xs">
              <span className="text-slate-300">Channel</span>
              <select
                value={form.channel}
                onChange={(e) =>
                  setForm({
                    ...form,
                    channel: e.target.value as FraudScoreRequest['channel'],
                  })
                }
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100 focus:border-emerald-500 focus:outline-none"
              >
                <option value="online">Online</option>
                <option value="card_present">Card Present</option>
                <option value="wire">Wire</option>
                <option value="ach">ACH</option>
              </select>
            </label>
          </div>

          <label className="block text-xs">
            <span className="text-slate-300">Merchant Category</span>
            <input
              type="text"
              value={form.merchant_category}
              onChange={(e) =>
                setForm({ ...form, merchant_category: e.target.value })
              }
              className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100 focus:border-emerald-500 focus:outline-none"
            />
          </label>

          <div className="grid grid-cols-2 gap-3">
            <label className="block text-xs">
              <span className="text-slate-300">1h Velocity</span>
              <input
                type="number"
                min={0}
                value={form.velocity_1h}
                onChange={(e) =>
                  setForm({ ...form, velocity_1h: Number(e.target.value) })
                }
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100 focus:border-emerald-500 focus:outline-none"
              />
            </label>

            <label className="block text-xs">
              <span className="text-slate-300">Device Trust (0-1)</span>
              <input
                type="number"
                min={0}
                max={1}
                step="0.01"
                value={form.device_trust_score}
                onChange={(e) =>
                  setForm({
                    ...form,
                    device_trust_score: Number(e.target.value),
                  })
                }
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100 focus:border-emerald-500 focus:outline-none"
              />
            </label>
          </div>

          <label className="flex items-center gap-2 pt-1 text-xs text-slate-300">
            <input
              type="checkbox"
              checked={form.country_mismatch}
              onChange={(e) =>
                setForm({ ...form, country_mismatch: e.target.checked })
              }
              className="rounded border-slate-700 bg-slate-950 text-emerald-500"
            />
            Geo / Billing Country Mismatch
          </label>

          <button
            type="submit"
            disabled={submitting}
            className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-emerald-600 px-3 py-2 text-xs font-semibold text-white transition hover:bg-emerald-500 disabled:opacity-50"
          >
            <Send className="h-3.5 w-3.5" />
            {submitting ? 'Scoring...' : 'Evaluate Risk & SHAP'}
          </button>
        </form>

        {/* SHAP Explainability Panel */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5 lg:col-span-2">
          {!activeResult ? (
            <EmptyState
              title="No Transaction Scored Yet"
              description="Submit a transaction on the left or connect the backend to inspect real-time fraud probabilities and SHAP feature attributions."
            />
          ) : (
            <div className="space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-4">
                <div>
                  <p className="font-mono text-xs text-slate-400">
                    {activeResult.transaction_id} · Model {activeResult.model_version}
                  </p>
                  <div className="mt-1 flex items-baseline gap-3">
                    <span className="text-3xl font-bold tabular-nums text-slate-100">
                      {(activeResult.fraud_probability * 100).toFixed(1)}%
                    </span>
                    <span className="text-xs text-slate-400">
                      Fraud Probability ({activeResult.latency_ms.toFixed(1)} ms)
                    </span>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge
                    label={`Tier: ${activeResult.risk_tier}`}
                    tone={
                      activeResult.risk_tier === 'critical' ||
                      activeResult.risk_tier === 'high'
                        ? 'rose'
                        : activeResult.risk_tier === 'medium'
                          ? 'amber'
                          : 'emerald'
                    }
                  />
                  <StatusBadge
                    label={activeResult.decision.replace('_', ' ')}
                    tone={
                      activeResult.decision === 'block'
                        ? 'rose'
                        : activeResult.decision === 'step_up_auth'
                          ? 'amber'
                          : 'emerald'
                    }
                  />
                </div>
              </div>

              <div>
                <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Local SHAP Feature Attributions
                </h3>
                <div className="h-60 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={activeResult.attributions}
                      layout="vertical"
                      margin={{ left: 20, right: 20 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis type="number" stroke="#64748b" fontSize={12} />
                      <YAxis
                        type="category"
                        dataKey="feature"
                        stroke="#94a3b8"
                        fontSize={12}
                        width={130}
                      />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#0f172a',
                          borderColor: '#334155',
                          borderRadius: '8px',
                          fontSize: '12px',
                        }}
                      />
                      <Bar dataKey="contribution" name="SHAP Impact">
                        {activeResult.attributions.map((entry) => (
                          <Cell
                            key={entry.feature}
                            fill={entry.contribution >= 0 ? '#f43f5e' : '#10b981'}
                          />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Recent Scored Transactions */}
      {recent.length > 0 && (
        <div className="overflow-hidden rounded-xl border border-slate-800 bg-slate-900/60">
          <div className="border-b border-slate-800 px-5 py-3">
            <h2 className="text-sm font-semibold text-slate-100">
              Recent Scored Transactions
            </h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 bg-slate-950/60 text-[11px] uppercase tracking-wider text-slate-400">
                <tr>
                  <th className="px-4 py-2.5">Transaction ID</th>
                  <th className="px-4 py-2.5 text-right">Probability</th>
                  <th className="px-4 py-2.5">Risk Tier</th>
                  <th className="px-4 py-2.5">Decision</th>
                  <th className="px-4 py-2.5">Model</th>
                  <th className="px-4 py-2.5">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/80">
                {recent.map((item) => (
                  <tr
                    key={`${item.transaction_id}-${item.timestamp}`}
                    onClick={() => setActiveResult(item)}
                    className="cursor-pointer hover:bg-slate-800/40"
                  >
                    <td className="px-4 py-2.5 font-mono text-slate-200">
                      {item.transaction_id}
                    </td>
                    <td className="px-4 py-2.5 text-right tabular-nums text-slate-200">
                      {(item.fraud_probability * 100).toFixed(1)}%
                    </td>
                    <td className="px-4 py-2.5">
                      <StatusBadge
                        label={item.risk_tier}
                        tone={
                          item.risk_tier === 'critical' || item.risk_tier === 'high'
                            ? 'rose'
                            : item.risk_tier === 'medium'
                              ? 'amber'
                              : 'emerald'
                        }
                      />
                    </td>
                    <td className="px-4 py-2.5 capitalize text-slate-300">
                      {item.decision.replace('_', ' ')}
                    </td>
                    <td className="px-4 py-2.5 font-mono text-slate-400">
                      {item.model_version}
                    </td>
                    <td className="px-4 py-2.5 text-slate-400">{item.timestamp}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
