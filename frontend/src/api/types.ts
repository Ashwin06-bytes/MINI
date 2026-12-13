export type ViewId =
  | 'overview'
  | 'network'
  | 'training'
  | 'scoring'
  | 'governance'
  | 'experiments';

export interface HealthStatus {
  status: 'healthy' | 'degraded' | 'offline';
  version: string;
  active_round: number;
  connected_banks: number;
  privacy_budget_epsilon: number;
  uptime_seconds: number;
}

export interface RoundMetricPoint {
  round: number;
  global_auc_pr: number;
  global_f1: number;
  loss: number;
  aura_weight_variance: number;
  epsilon_cumulative: number;
}

export interface AlertSummary {
  id: string;
  timestamp: string;
  severity: 'critical' | 'high' | 'medium' | 'low';
  source_bank: string;
  category: string;
  message: string;
}

export interface CommandOverviewData {
  global_auc_pr: number;
  fraud_catch_rate: number;
  false_positive_rate: number;
  active_banks: number;
  total_banks: number;
  current_round: number;
  epsilon_spent: number;
  epsilon_limit: number;
  round_metrics: RoundMetricPoint[];
  recent_alerts: AlertSummary[];
}

export type BankStatus = 'online' | 'training' | 'quarantined' | 'offline';

export interface BankNode {
  bank_id: string;
  name: string;
  region: string;
  status: BankStatus;
  samples_count: number;
  local_auc_pr: number;
  epsilon_spent: number;
  epsilon_budget: number;
  delta: number;
  drift_score: number;
  last_sync: string;
}

export interface BankNetworkData {
  banks: BankNode[];
  dp_mechanism: string;
  noise_multiplier: number;
  clipping_norm: number;
  secure_aggregation: boolean;
}

export interface AuraParameters {
  strategy: 'FedAvg' | 'FedProx' | 'AURA-Adaptive';
  drift_threshold: number;
  reputation_decay: number;
  local_epochs: number;
  learning_rate: number;
  min_clients_per_round: number;
}

export interface TrainingConsoleData {
  status: 'idle' | 'running' | 'paused' | 'completed';
  current_round: number;
  total_rounds: number;
  elapsed_seconds: number;
  aura_params: AuraParameters;
  round_history: RoundMetricPoint[];
  last_updated: string;
}

export interface FraudScoreRequest {
  transaction_id: string;
  amount: number;
  merchant_category: string;
  channel: 'card_present' | 'online' | 'wire' | 'ach';
  country_mismatch: boolean;
  velocity_1h: number;
  device_trust_score: number;
}

export interface ShapAttribution {
  feature: string;
  contribution: number;
  value: string;
}

export interface FraudScoreResponse {
  transaction_id: string;
  fraud_probability: number;
  risk_tier: 'low' | 'medium' | 'high' | 'critical';
  decision: 'approve' | 'step_up_auth' | 'block';
  model_version: string;
  latency_ms: number;
  attributions: ShapAttribution[];
  timestamp: string;
}

export interface SecurityIncident {
  id: string;
  timestamp: string;
  bank_id: string;
  attack_type: string;
  cosine_anomaly_score: number;
  action_taken: 'quarantined' | 'downweighted' | 'flagged';
  resolved: boolean;
}

export interface ModelArtifact {
  version: string;
  created_at: string;
  round_number: number;
  auc_pr: number;
  f1_score: number;
  stage: 'production' | 'staging' | 'archived';
  sha256_prefix: string;
}

export interface AuditLogEntry {
  id: string;
  timestamp: string;
  actor: string;
  action: string;
  resource: string;
  outcome: 'success' | 'denied';
  ip_address: string;
}

export interface GovernanceData {
  security_incidents: SecurityIncident[];
  models: ModelArtifact[];
  audit_logs: AuditLogEntry[];
}

export interface ExperimentRun {
  run_id: string;
  name: string;
  strategy: string;
  dp_epsilon: number;
  auc_pr: number;
  f1_score: number;
  byzantine_resilience: number;
  created_at: string;
  status: 'completed' | 'running' | 'failed';
}

export interface ReportArtifact {
  report_id: string;
  title: string;
  format: 'PDF' | 'JSON' | 'CSV';
  generated_at: string;
  scope: string;
}

export interface ExperimentsData {
  runs: ExperimentRun[];
  reports: ReportArtifact[];
}

export type ApiResult<T> =
  | { ok: true; data: T }
  | { ok: false; error: string; offline: boolean };
