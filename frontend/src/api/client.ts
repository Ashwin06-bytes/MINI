import type {
  ApiResult,
  AuraParameters,
  BankNetworkData,
  CommandOverviewData,
  ExperimentsData,
  FraudScoreRequest,
  FraudScoreResponse,
  GovernanceData,
  HealthStatus,
  TrainingConsoleData,
} from './types';

export * from './types';

export const API_BASE_URL =
  import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

async function request<T>(
  endpoint: string,
  options: RequestInit = {},
  timeoutMs = 5000,
): Promise<ApiResult<T>> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      ...options,
      signal: controller.signal,
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
    });

    if (!response.ok) {
      let detail = `HTTP ${response.status} ${response.statusText}`;
      try {
        const body = (await response.json()) as { detail?: string };
        if (body?.detail) {
          detail = body.detail;
        }
      } catch {
        // Ignore non-JSON error bodies
      }
      return { ok: false, error: detail, offline: false };
    }

    const data = (await response.json()) as T;
    return { ok: true, data };
  } catch (err) {
    const isAbort = err instanceof DOMException && err.name === 'AbortError';
    const message = isAbort
      ? 'Request timed out waiting for FEDGUARD backend'
      : 'FEDGUARD backend is unreachable (offline mode)';
    return { ok: false, error: message, offline: true };
  } finally {
    window.clearTimeout(timer);
  }
}

export const apiClient = {
  getHealth: () => request<HealthStatus>('/health'),

  getOverview: () => request<CommandOverviewData>('/overview'),

  getBankNetwork: () => request<BankNetworkData>('/network/banks'),

  getTrainingConsole: () => request<TrainingConsoleData>('/training/status'),

  updateAuraConfig: (params: AuraParameters) =>
    request<TrainingConsoleData>('/training/aura', {
      method: 'PUT',
      body: JSON.stringify(params),
    }),

  triggerTrainingAction: (action: 'start' | 'pause' | 'resume' | 'step') =>
    request<TrainingConsoleData>(`/training/${action}`, {
      method: 'POST',
    }),

  scoreTransaction: (payload: FraudScoreRequest) =>
    request<FraudScoreResponse>('/scoring/evaluate', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getRecentScores: () => request<FraudScoreResponse[]>('/scoring/recent'),

  getGovernance: () => request<GovernanceData>('/governance'),

  promoteModel: (version: string) =>
    request<GovernanceData>(`/governance/models/${encodeURIComponent(version)}/promote`, {
      method: 'POST',
    }),

  getExperiments: () => request<ExperimentsData>('/experiments'),
};
