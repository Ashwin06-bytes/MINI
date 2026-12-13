import { useCallback, useEffect, useState } from 'react';
import { Pause, Play, Save, SkipForward } from 'lucide-react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiClient } from '../api/client';
import type { AuraParameters, TrainingConsoleData } from '../api/types';
import {
  EmptyState,
  LoadingState,
  OfflineBanner,
  StatusBadge,
} from '../components/StateFeedback';

interface TrainingAuraViewProps {
  refreshSignal: number;
}

const DEFAULT_AURA: AuraParameters = {
  strategy: 'AURA-Adaptive',
  drift_threshold: 0.15,
  reputation_decay: 0.85,
  local_epochs: 3,
  learning_rate: 0.001,
  min_clients_per_round: 3,
};

export function TrainingAuraView({ refreshSignal }: TrainingAuraViewProps) {
  const [data, setData] = useState<TrainingConsoleData | null>(null);
  const [form, setForm] = useState<AuraParameters>(DEFAULT_AURA);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [offline, setOffline] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    const res = await apiClient.getTrainingConsole();
    if (res.ok) {
      setData(res.data);
      setForm(res.data.aura_params);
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

  const handleAction = async (action: 'start' | 'pause' | 'resume' | 'step') => {
    setSaving(true);
    setNotice(null);
    const res = await apiClient.triggerTrainingAction(action);
    if (res.ok) {
      setData(res.data);
      setNotice(`Training action "${action}" applied.`);
      setError(null);
    } else {
      setError(res.error);
      setOffline(res.offline);
    }
    setSaving(false);
  };

  const handleSaveConfig = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setNotice(null);
    const res = await apiClient.updateAuraConfig(form);
    if (res.ok) {
      setData(res.data);
      setNotice('AURA aggregation parameters updated.');
      setError(null);
    } else {
      setError(res.error);
      setOffline(res.offline);
    }
    setSaving(false);
  };

  if (loading && !data) {
    return <LoadingState message="Connecting to AURA FL orchestrator..." />;
  }

  const statusTone =
    data?.status === 'running'
      ? 'emerald'
      : data?.status === 'paused'
        ? 'amber'
        : data?.status === 'completed'
          ? 'cyan'
          : 'slate';

  return (
    <div className="space-y-6">
      {error && (
        <OfflineBanner error={error} offline={offline} onRetry={() => void load()} />
      )}
      {notice && (
        <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-200">
          {notice}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Controls & AURA Config */}
        <div className="space-y-4 rounded-xl border border-slate-800 bg-slate-900/60 p-5">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-slate-100">
                FL Round Orchestration
              </h2>
              <p className="text-xs text-slate-400">
                {data
                  ? `Round ${data.current_round} of ${data.total_rounds}`
                  : 'Orchestrator awaiting backend'}
              </p>
            </div>
            <StatusBadge label={data?.status ?? 'standby'} tone={statusTone} />
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={saving}
              onClick={() => void handleAction('start')}
              className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-emerald-500 disabled:opacity-50"
            >
              <Play className="h-3.5 w-3.5" />
              Start
            </button>
            <button
              type="button"
              disabled={saving}
              onClick={() => void handleAction('pause')}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-semibold text-slate-200 transition hover:bg-slate-700 disabled:opacity-50"
            >
              <Pause className="h-3.5 w-3.5" />
              Pause
            </button>
            <button
              type="button"
              disabled={saving}
              onClick={() => void handleAction('step')}
              className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/30 bg-cyan-500/15 px-3 py-1.5 text-xs font-semibold text-cyan-200 transition hover:bg-cyan-500/25 disabled:opacity-50"
            >
              <SkipForward className="h-3.5 w-3.5" />
              Step 1 Round
            </button>
          </div>

          <form onSubmit={(e) => void handleSaveConfig(e)} className="space-y-3 border-t border-slate-800 pt-4">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              AURA Hyperparameters
            </h3>

            <label className="block text-xs">
              <span className="text-slate-300">Aggregation Strategy</span>
              <select
                value={form.strategy}
                onChange={(e) =>
                  setForm({
                    ...form,
                    strategy: e.target.value as AuraParameters['strategy'],
                  })
                }
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-100 focus:border-emerald-500 focus:outline-none"
              >
                <option value="AURA-Adaptive">AURA-Adaptive (Reputation + Drift)</option>
                <option value="FedProx">FedProx (Proximal Term)</option>
                <option value="FedAvg">FedAvg (Baseline)</option>
              </select>
            </label>

            <div className="grid grid-cols-2 gap-3">
              <label className="block text-xs">
                <span className="text-slate-300">Drift Threshold</span>
                <input
                  type="number"
                  step="0.01"
                  value={form.drift_threshold}
                  onChange={(e) =>
                    setForm({ ...form, drift_threshold: Number(e.target.value) })
                  }
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100 focus:border-emerald-500 focus:outline-none"
                />
              </label>

              <label className="block text-xs">
                <span className="text-slate-300">Reputation Decay</span>
                <input
                  type="number"
                  step="0.01"
                  value={form.reputation_decay}
                  onChange={(e) =>
                    setForm({ ...form, reputation_decay: Number(e.target.value) })
                  }
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100 focus:border-emerald-500 focus:outline-none"
                />
              </label>

              <label className="block text-xs">
                <span className="text-slate-300">Local Epochs</span>
                <input
                  type="number"
                  min={1}
                  value={form.local_epochs}
                  onChange={(e) =>
                    setForm({ ...form, local_epochs: Number(e.target.value) })
                  }
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100 focus:border-emerald-500 focus:outline-none"
                />
              </label>

              <label className="block text-xs">
                <span className="text-slate-300">Min Clients</span>
                <input
                  type="number"
                  min={1}
                  value={form.min_clients_per_round}
                  onChange={(e) =>
                    setForm({
                      ...form,
                      min_clients_per_round: Number(e.target.value),
                    })
                  }
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100 focus:border-emerald-500 focus:outline-none"
                />
              </label>
            </div>

            <button
              type="submit"
              disabled={saving}
              className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg border border-emerald-500/40 bg-emerald-500/15 px-3 py-2 text-xs font-semibold text-emerald-200 transition hover:bg-emerald-500/25 disabled:opacity-50"
            >
              <Save className="h-3.5 w-3.5" />
              Apply AURA Config
            </button>
          </form>
        </div>

        {/* Loss & Weight Variance Chart */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5 lg:col-span-2">
          <div className="mb-4">
            <h2 className="text-sm font-semibold text-slate-100">
              Training Loss &amp; AURA Weight Variance
            </h2>
            <p className="text-xs text-slate-400">
              Tracks global focal loss alongside adaptive client weighting spread
            </p>
          </div>

          {!data || data.round_history.length === 0 ? (
            <EmptyState
              title="No Training Rounds Recorded"
              description="Trigger a federated training run from the left panel once the backend is connected."
              actionLabel="Reload"
              onAction={() => void load()}
            />
          ) : (
            <div className="h-80 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={data.round_history}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="round" stroke="#64748b" fontSize={12} />
                  <YAxis stroke="#64748b" fontSize={12} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0f172a',
                      borderColor: '#334155',
                      borderRadius: '8px',
                      fontSize: '12px',
                    }}
                  />
                  <Line
                    type="monotone"
                    dataKey="loss"
                    name="Global Loss"
                    stroke="#f43f5e"
                    strokeWidth={2}
                    dot={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="aura_weight_variance"
                    name="AURA Weight Variance"
                    stroke="#06b6d4"
                    strokeWidth={2}
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
