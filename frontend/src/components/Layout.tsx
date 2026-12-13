import type { ReactNode } from 'react';
import {
  Activity,
  Building2,
  Cpu,
  FlaskConical,
  LayoutDashboard,
  RefreshCw,
  Scale,
  ShieldCheck,
  ShieldAlert,
} from 'lucide-react';
import { API_BASE_URL } from '../api/client';
import type { HealthStatus, ViewId } from '../api/types';

export interface NavItem {
  id: ViewId;
  label: string;
  shortDesc: string;
  icon: ReactNode;
}

export const NAV_ITEMS: NavItem[] = [
  {
    id: 'overview',
    label: 'Command Overview',
    shortDesc: 'Global FL & Fraud KPIs',
    icon: <LayoutDashboard className="h-4 w-4" />,
  },
  {
    id: 'network',
    label: 'Bank Network & Privacy',
    shortDesc: 'Nodes & DP Epsilon',
    icon: <Building2 className="h-4 w-4" />,
  },
  {
    id: 'training',
    label: 'Training & AURA Console',
    shortDesc: 'Adaptive FL & Drift',
    icon: <Cpu className="h-4 w-4" />,
  },
  {
    id: 'scoring',
    label: 'Fraud Scoring & XAI',
    shortDesc: 'Real-time Risk & SHAP',
    icon: <ShieldAlert className="h-4 w-4" />,
  },
  {
    id: 'governance',
    label: 'Security, Models & Audit',
    shortDesc: 'Byzantine & Governance',
    icon: <Scale className="h-4 w-4" />,
  },
  {
    id: 'experiments',
    label: 'Experiments & Reports',
    shortDesc: 'Benchmarks & Artifacts',
    icon: <FlaskConical className="h-4 w-4" />,
  },
];

interface LayoutProps {
  activeView: ViewId;
  onSelectView: (view: ViewId) => void;
  health: HealthStatus | null;
  backendOnline: boolean;
  onRefresh: () => void;
  children: ReactNode;
}

export function Layout({
  activeView,
  onSelectView,
  health,
  backendOnline,
  onRefresh,
  children,
}: LayoutProps) {
  const currentNav = NAV_ITEMS.find((item) => item.id === activeView);

  return (
    <div className="flex min-h-screen bg-slate-950 text-slate-100">
      {/* Sidebar */}
      <aside className="hidden w-68 shrink-0 flex-col border-r border-slate-800/90 bg-slate-900/60 lg:flex">
        <div className="flex items-center gap-3 border-b border-slate-800/90 px-5 py-4">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-emerald-500/30 bg-emerald-500/15 text-emerald-400">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-bold tracking-wide text-slate-100">
              FEDGUARD AI
            </p>
            <p className="text-[11px] text-slate-400">
              Federated Fraud Intelligence
            </p>
          </div>
        </div>

        <nav className="flex-1 space-y-1 px-3 py-4" aria-label="Primary">
          {NAV_ITEMS.map((item) => {
            const active = item.id === activeView;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onSelectView(item.id)}
                className={`flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left transition ${
                  active
                    ? 'border border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
                    : 'border border-transparent text-slate-400 hover:bg-slate-800/70 hover:text-slate-200'
                }`}
              >
                <span className={active ? 'text-emerald-400' : 'text-slate-400'}>
                  {item.icon}
                </span>
                <div className="min-w-0">
                  <p className="truncate text-xs font-semibold">{item.label}</p>
                  <p className="truncate text-[11px] text-slate-500">
                    {item.shortDesc}
                  </p>
                </div>
              </button>
            );
          })}
        </nav>

        <div className="border-t border-slate-800/90 p-4 text-[11px] text-slate-400">
          <div className="flex items-center justify-between">
            <span>API Endpoint</span>
            <span
              className={`inline-flex items-center gap-1.5 font-medium ${
                backendOnline ? 'text-emerald-400' : 'text-amber-400'
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  backendOnline ? 'bg-emerald-400' : 'bg-amber-400'
                }`}
              />
              {backendOnline ? 'Connected' : 'Standby'}
            </span>
          </div>
          <p className="mt-1 truncate font-mono text-[10px] text-slate-500" title={API_BASE_URL}>
            {API_BASE_URL}
          </p>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Topbar */}
        <header className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-3 border-b border-slate-800/90 bg-slate-950/90 px-4 py-3 backdrop-blur-md sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-emerald-500/30 bg-emerald-500/15 text-emerald-400 lg:hidden">
              <ShieldCheck className="h-4 w-4" />
            </div>
            <div>
              <h1 className="text-base font-semibold text-slate-100 sm:text-lg">
                {currentNav?.label}
              </h1>
              <p className="text-xs text-slate-400">{currentNav?.shortDesc}</p>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <div className="hidden items-center gap-2 rounded-lg border border-slate-800 bg-slate-900 px-3 py-1.5 text-xs text-slate-300 sm:flex">
              <Activity className="h-3.5 w-3.5 text-cyan-400" />
              <span>
                Round:{' '}
                <strong className="tabular-nums text-slate-100">
                  {health ? `#${health.active_round}` : '—'}
                </strong>
              </span>
              <span className="text-slate-700">|</span>
              <span>
                Banks:{' '}
                <strong className="tabular-nums text-slate-100">
                  {health ? health.connected_banks : '—'}
                </strong>
              </span>
            </div>

            <button
              type="button"
              onClick={onRefresh}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-slate-600 hover:bg-slate-800"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Sync
            </button>
          </div>
        </header>

        {/* Mobile Nav */}
        <div className="flex gap-1.5 overflow-x-auto border-b border-slate-800 bg-slate-900/50 px-4 py-2 lg:hidden">
          {NAV_ITEMS.map((item) => {
            const active = item.id === activeView;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onSelectView(item.id)}
                className={`inline-flex shrink-0 items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs font-medium ${
                  active
                    ? 'bg-emerald-500/15 text-emerald-300'
                    : 'text-slate-400 hover:bg-slate-800 hover:text-slate-200'
                }`}
              >
                {item.icon}
                {item.label}
              </button>
            );
          })}
        </div>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6">
          {children}
        </main>
      </div>
    </div>
  );
}
