import type { ReactNode } from 'react';
import { AlertTriangle, Database, Loader2, RefreshCw, WifiOff } from 'lucide-react';

interface KpiCardProps {
  label: string;
  value: string;
  sublabel?: string;
  icon: ReactNode;
  trend?: string;
  accent?: 'emerald' | 'cyan' | 'amber' | 'rose' | 'slate';
}

const ACCENT_RING: Record<NonNullable<KpiCardProps['accent']>, string> = {
  emerald: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/20',
  cyan: 'text-cyan-400 bg-cyan-500/10 border-cyan-500/20',
  amber: 'text-amber-400 bg-amber-500/10 border-amber-500/20',
  rose: 'text-rose-400 bg-rose-500/10 border-rose-500/20',
  slate: 'text-slate-300 bg-slate-800 border-slate-700',
};

export function KpiCard({
  label,
  value,
  sublabel,
  icon,
  trend,
  accent = 'emerald',
}: KpiCardProps) {
  return (
    <div className="rounded-xl border border-slate-800/90 bg-slate-900/70 p-4 shadow-sm backdrop-blur-sm">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
            {label}
          </p>
          <p className="mt-2 text-2xl font-semibold tabular-nums text-slate-100">
            {value}
          </p>
          {sublabel && (
            <p className="mt-1 text-xs text-slate-400">{sublabel}</p>
          )}
        </div>
        <div className={`rounded-lg border p-2.5 ${ACCENT_RING[accent]}`}>
          {icon}
        </div>
      </div>
      {trend && (
        <div className="mt-3 border-t border-slate-800/80 pt-2 text-xs text-slate-400">
          {trend}
        </div>
      )}
    </div>
  );
}

export function LoadingState({ message = 'Loading telemetry from FEDGUARD API...' }: { message?: string }) {
  return (
    <div className="flex min-h-[260px] flex-col items-center justify-center rounded-xl border border-slate-800 bg-slate-900/50 p-8 text-center">
      <Loader2 className="h-7 w-7 animate-spin text-emerald-400" />
      <p className="mt-3 text-sm font-medium text-slate-300">{message}</p>
    </div>
  );
}

interface EmptyStateProps {
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
}

export function EmptyState({
  title,
  description,
  actionLabel,
  onAction,
}: EmptyStateProps) {
  return (
    <div className="flex min-h-[240px] flex-col items-center justify-center rounded-xl border border-dashed border-slate-800 bg-slate-900/40 p-8 text-center">
      <div className="rounded-full border border-slate-800 bg-slate-900 p-3 text-slate-400">
        <Database className="h-6 w-6" />
      </div>
      <h3 className="mt-3 text-sm font-semibold text-slate-200">{title}</h3>
      <p className="mt-1 max-w-md text-xs leading-relaxed text-slate-400">
        {description}
      </p>
      {actionLabel && onAction && (
        <button
          type="button"
          onClick={onAction}
          className="mt-4 inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-slate-600 hover:bg-slate-700"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          {actionLabel}
        </button>
      )}
    </div>
  );
}

interface OfflineBannerProps {
  error: string;
  offline: boolean;
  onRetry: () => void;
}

export function OfflineBanner({ error, offline, onRetry }: OfflineBannerProps) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-xs text-amber-200">
      <div className="flex items-center gap-2.5">
        {offline ? (
          <WifiOff className="h-4 w-4 shrink-0 text-amber-400" />
        ) : (
          <AlertTriangle className="h-4 w-4 shrink-0 text-amber-400" />
        )}
        <span>
          <strong className="font-semibold">
            {offline ? 'Backend Offline:' : 'API Notice:'}
          </strong>{' '}
          {error}. Waiting for live FastAPI service — no synthetic telemetry is fabricated.
        </span>
      </div>
      <button
        type="button"
        onClick={onRetry}
        className="inline-flex items-center gap-1.5 rounded-md border border-amber-400/30 bg-amber-500/20 px-2.5 py-1 font-medium text-amber-100 transition hover:bg-amber-500/30"
      >
        <RefreshCw className="h-3 w-3" />
        Retry
      </button>
    </div>
  );
}

export function StatusBadge({
  label,
  tone,
}: {
  label: string;
  tone: 'emerald' | 'cyan' | 'amber' | 'rose' | 'slate';
}) {
  const styles: Record<typeof tone, string> = {
    emerald: 'border-emerald-500/30 bg-emerald-500/15 text-emerald-300',
    cyan: 'border-cyan-500/30 bg-cyan-500/15 text-cyan-300',
    amber: 'border-amber-500/30 bg-amber-500/15 text-amber-300',
    rose: 'border-rose-500/30 bg-rose-500/15 text-rose-300',
    slate: 'border-slate-700 bg-slate-800 text-slate-300',
  };

  return (
    <span
      className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium capitalize ${styles[tone]}`}
    >
      {label}
    </span>
  );
}
