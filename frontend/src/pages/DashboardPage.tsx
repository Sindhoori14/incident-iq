import React, { useEffect, useState } from "react";
import { Activity, AlertTriangle, CheckCircle2, Clock, ShieldCheck } from "lucide-react";
import { apiRequest } from "../lib/api";
import { formatMinutes, formatRelativeTime } from "../lib/format";
import type { AnalyticsOverview, Incident, PaginatedIncidents, TrendPoint } from "../types";
import { Card } from "../components/ui/Primitives";
import { SeverityBadge, Spinner, StatusPill } from "../components/ui/Badges";
import { IncidentTrendChart, SeverityBreakdownChart } from "../components/charts/AnalyticsCharts";

interface DashboardPageProps {
  onSelectIncident: (incidentId: string) => void;
  onViewAllIncidents: () => void;
}

export const DashboardPage: React.FC<DashboardPageProps> = ({
  onSelectIncident,
  onViewAllIncidents,
}) => {
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [trends, setTrends] = useState<TrendPoint[]>([]);
  const [recent, setRecent] = useState<Incident[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      apiRequest<AnalyticsOverview>("/analytics/overview"),
      apiRequest<TrendPoint[]>("/analytics/trends?days=14"),
      apiRequest<PaginatedIncidents>("/incidents?page=1&page_size=6"),
    ])
      .then(([ov, tr, inc]) => {
        setOverview(ov);
        setTrends(tr);
        setRecent(inc.items);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load dashboard metrics."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Spinner label="Loading reliability metrics..." />;
  if (error) {
    return (
      <Card>
        <p role="alert" className="text-sm text-rose-500">{error}</p>
      </Card>
    );
  }
  if (!overview) return null;

  const kpis = [
    {
      label: "Active Incidents",
      value: overview.active_incidents,
      sub: `${overview.total_incidents} total recorded`,
      icon: AlertTriangle,
      accent: "text-rose-500",
    },
    {
      label: "MTTA (Acknowledge)",
      value: formatMinutes(overview.mtta_minutes),
      sub: "Mean time to acknowledge",
      icon: Clock,
      accent: "text-amber-500",
    },
    {
      label: "MTTR (Resolve)",
      value: formatMinutes(overview.mttr_minutes),
      sub: "Mean time to resolution",
      icon: Activity,
      accent: "text-sky-500",
    },
    {
      label: "SLA Compliance",
      value: `${overview.sla_compliance_rate}%`,
      sub: `${overview.resolved_incidents} resolved`,
      icon: ShieldCheck,
      accent: "text-emerald-500",
    },
  ];

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {kpis.map(({ label, value, sub, icon: Icon, accent }) => (
          <Card key={label} className="flex items-start justify-between">
            <div>
              <p className="text-xs font-medium text-slate-500 dark:text-slate-400">{label}</p>
              <p className="mt-1.5 text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
                {value}
              </p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{sub}</p>
            </div>
            <div className={`rounded-lg bg-slate-100 p-2 dark:bg-slate-800 ${accent}`}>
              <Icon className="h-4 w-4" />
            </div>
          </Card>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-slate-900 dark:text-white">
                Incident Volume (14 Days)
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Daily opened vs. resolved incidents
              </p>
            </div>
          </div>
          <IncidentTrendChart data={trends} />
        </Card>

        <Card>
          <h2 className="mb-4 text-sm font-semibold text-slate-900 dark:text-white">
            Severity Breakdown
          </h2>
          <SeverityBreakdownChart counts={overview.by_severity} />
        </Card>
      </div>

      <Card className="overflow-hidden p-0">
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4 dark:border-slate-800">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4 text-brand-500" />
            <h2 className="text-sm font-semibold text-slate-900 dark:text-white">
              Recent Incidents
            </h2>
          </div>
          <button
            onClick={onViewAllIncidents}
            className="text-xs font-medium text-brand-600 hover:underline dark:text-brand-400"
          >
            View all →
          </button>
        </div>
        <div className="divide-y divide-slate-200 dark:divide-slate-800">
          {recent.length === 0 ? (
            <p className="px-5 py-8 text-center text-xs text-slate-500">
              No incidents recorded yet.
            </p>
          ) : (
            recent.map((inc) => (
              <button
                key={inc.id}
                onClick={() => onSelectIncident(inc.id)}
                className="flex w-full flex-wrap items-center justify-between gap-3 px-5 py-3.5 text-left transition hover:bg-slate-50 dark:hover:bg-slate-800/40"
              >
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs text-slate-500">{inc.incident_key}</span>
                    <SeverityBadge severity={inc.severity} />
                    <StatusPill status={inc.status} />
                  </div>
                  <p className="mt-1 truncate text-sm font-medium text-slate-900 dark:text-slate-100">
                    {inc.title}
                  </p>
                </div>
                <span className="text-xs text-slate-500 dark:text-slate-400">
                  {formatRelativeTime(inc.created_at)}
                </span>
              </button>
            ))
          )}
        </div>
      </Card>
    </div>
  );
};
