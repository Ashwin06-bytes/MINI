import { useCallback, useEffect, useState } from 'react';
import { ArrowUpCircle, FileLock2, Layers, ShieldBan } from 'lucide-react';
import { apiClient } from '../api/client';
import type { GovernanceData } from '../api/types';
import {
  EmptyState,
  LoadingState,
  OfflineBanner,
  StatusBadge,
} from '../components/StateFeedback';

interface GovernanceViewProps {
  refreshSignal: number;
}

type GovernanceTab = 'security' | 'models' | 'audit';

export function GovernanceView({ refreshSignal }: GovernanceViewProps) {
  const [activeTab, setActiveTab] = useState<GovernanceTab>('security');
  const [data, setData] = useState<GovernanceData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [offline, setOffline] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    const res = await apiClient.getGovernance();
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

  const handlePromote = async (version: string) => {
    const res = await apiClient.promoteModel(version);
    if (res.ok) {
      setData(res.data);
      setError(null);
    } else {
      setError(res.error);
      setOffline(res.offline);
    }
  };

  if (loading && !data) {
    return <LoadingState message="Loading security, model registry, and audit logs..." />;
  }

  return (
    <div className="space-y-6">
      {error && (
        <OfflineBanner error={error} offline={offline} onRetry={() => void load()} />
      )}

      {/* Tab Bar */}
      <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
        <button
          type="button"
          onClick={() => setActiveTab('security')}
          className={`inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
            activeTab === 'security'
              ? 'border border-emerald-500/30 bg-emerald-500/15 text-emerald-300'
              : 'border border-slate-800 bg-slate-900 text-slate-400 hover:text-slate-200'
          }`}
        >
          <ShieldBan className="h-4 w-4" />
          Security &amp; Poisoning Defense
        </button>

        <button
          type="button"
          onClick={() => setActiveTab('models')}
          className={`inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
            activeTab === 'models'
              ? 'border border-emerald-500/30 bg-emerald-500/15 text-emerald-300'
              : 'border border-slate-800 bg-slate-900 text-slate-400 hover:text-slate-200'
          }`}
        >
          <Layers className="h-4 w-4" />
          Model Registry
        </button>

        <button
          type="button"
          onClick={() => setActiveTab('audit')}
          className={`inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
            activeTab === 'audit'
              ? 'border border-emerald-500/30 bg-emerald-500/15 text-emerald-300'
              : 'border border-slate-800 bg-slate-900 text-slate-400 hover:text-slate-200'
          }`}
        >
          <FileLock2 className="h-4 w-4" />
          Immutable Audit Trail
        </button>
      </div>

      {!data ? (
        <EmptyState
          title="Governance Ledger Unavailable"
          description="Connect the FEDGUARD backend to inspect Byzantine anomaly detections, signed model checkpoints, and compliance audit trails."
          actionLabel="Retry Connection"
          onAction={() => void load()}
        />
      ) : (
        <div className="overflow-hidden rounded-xl border border-slate-800 bg-slate-900/60">
          {activeTab === 'security' && (
            <>
              {data.security_incidents.length === 0 ? (
                <div className="p-6">
                  <EmptyState
                    title="No Byzantine or Poisoning Incidents"
                    description="All client gradient updates passed cosine-similarity and norm checks."
                  />
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-slate-800 bg-slate-950/60 text-[11px] uppercase tracking-wider text-slate-400">
                      <tr>
                        <th className="px-4 py-3">Incident ID</th>
                        <th className="px-4 py-3">Bank Node</th>
                        <th className="px-4 py-3">Attack Vector</th>
                        <th className="px-4 py-3 text-right">Anomaly Score</th>
                        <th className="px-4 py-3">Defense Action</th>
                        <th className="px-4 py-3">Timestamp</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/80">
                      {data.security_incidents.map((inc) => (
                        <tr key={inc.id} className="hover:bg-slate-800/30">
                          <td className="px-4 py-3 font-mono text-slate-200">
                            {inc.id}
                          </td>
                          <td className="px-4 py-3 font-medium text-slate-100">
                            {inc.bank_id}
                          </td>
                          <td className="px-4 py-3 text-slate-300">
                            {inc.attack_type}
                          </td>
                          <td className="px-4 py-3 text-right tabular-nums text-rose-300">
                            {inc.cosine_anomaly_score.toFixed(3)}
                          </td>
                          <td className="px-4 py-3">
                            <StatusBadge
                              label={inc.action_taken}
                              tone={
                                inc.action_taken === 'quarantined'
                                  ? 'rose'
                                  : 'amber'
                              }
                            />
                          </td>
                          <td className="px-4 py-3 text-slate-400">
                            {inc.timestamp}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          )}

          {activeTab === 'models' && (
            <>
              {data.models.length === 0 ? (
                <div className="p-6">
                  <EmptyState
                    title="No Registered Model Artifacts"
                    description="Complete at least one federated round to register a global checkpoint."
                  />
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-slate-800 bg-slate-950/60 text-[11px] uppercase tracking-wider text-slate-400">
                      <tr>
                        <th className="px-4 py-3">Version</th>
                        <th className="px-4 py-3 text-right">Round</th>
                        <th className="px-4 py-3 text-right">AUC-PR</th>
                        <th className="px-4 py-3 text-right">F1 Score</th>
                        <th className="px-4 py-3">SHA-256</th>
                        <th className="px-4 py-3">Stage</th>
                        <th className="px-4 py-3 text-right">Action</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/80">
                      {data.models.map((m) => (
                        <tr key={m.version} className="hover:bg-slate-800/30">
                          <td className="px-4 py-3 font-mono font-semibold text-slate-100">
                            {m.version}
                          </td>
                          <td className="px-4 py-3 text-right tabular-nums text-slate-300">
                            #{m.round_number}
                          </td>
                          <td className="px-4 py-3 text-right tabular-nums text-emerald-300">
                            {(m.auc_pr * 100).toFixed(2)}%
                          </td>
                          <td className="px-4 py-3 text-right tabular-nums text-slate-200">
                            {(m.f1_score * 100).toFixed(2)}%
                          </td>
                          <td className="px-4 py-3 font-mono text-slate-400">
                            {m.sha256_prefix}
                          </td>
                          <td className="px-4 py-3">
                            <StatusBadge
                              label={m.stage}
                              tone={
                                m.stage === 'production'
                                  ? 'emerald'
                                  : m.stage === 'staging'
                                    ? 'cyan'
                                    : 'slate'
                              }
                            />
                          </td>
                          <td className="px-4 py-3 text-right">
                            {m.stage !== 'production' && (
                              <button
                                type="button"
                                onClick={() => void handlePromote(m.version)}
                                className="inline-flex items-center gap-1 rounded-md border border-emerald-500/30 bg-emerald-500/15 px-2.5 py-1 text-[11px] font-medium text-emerald-200 hover:bg-emerald-500/25"
                              >
                                <ArrowUpCircle className="h-3.5 w-3.5" />
                                Promote
                              </button>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          )}

          {activeTab === 'audit' && (
            <>
              {data.audit_logs.length === 0 ? (
                <div className="p-6">
                  <EmptyState
                    title="No Audit Events Logged"
                    description="Administrative actions, promotions, and scoring queries are recorded here."
                  />
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-slate-800 bg-slate-950/60 text-[11px] uppercase tracking-wider text-slate-400">
                      <tr>
                        <th className="px-4 py-3">Timestamp</th>
                        <th className="px-4 py-3">Actor</th>
                        <th className="px-4 py-3">Action</th>
                        <th className="px-4 py-3">Resource</th>
                        <th className="px-4 py-3">Outcome</th>
                        <th className="px-4 py-3">Source IP</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/80">
                      {data.audit_logs.map((log) => (
                        <tr key={log.id} className="hover:bg-slate-800/30">
                          <td className="px-4 py-3 text-slate-400">
                            {log.timestamp}
                          </td>
                          <td className="px-4 py-3 font-medium text-slate-100">
                            {log.actor}
                          </td>
                          <td className="px-4 py-3 font-mono text-slate-200">
                            {log.action}
                          </td>
                          <td className="px-4 py-3 text-slate-300">
                            {log.resource}
                          </td>
                          <td className="px-4 py-3">
                            <StatusBadge
                              label={log.outcome}
                              tone={
                                log.outcome === 'success' ? 'emerald' : 'rose'
                              }
                            />
                          </td>
                          <td className="px-4 py-3 font-mono text-slate-400">
                            {log.ip_address}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          )}
        </div>
      )}
    </div>
  );
}
