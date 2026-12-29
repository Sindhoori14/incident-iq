import React from "react";
import type { IncidentSeverity, IncidentStatus, ServiceHealth } from "../../types";

export const SeverityBadge: React.FC<{ severity: IncidentSeverity }> = ({ severity }) => {
  const styles: Record<IncidentSeverity, string> = {
    "SEV-1": "bg-rose-500/15 text-rose-600 border-rose-500/30 dark:text-rose-400",
    "SEV-2": "bg-amber-500/15 text-amber-600 border-amber-500/30 dark:text-amber-400",
    "SEV-3": "bg-sky-500/15 text-sky-600 border-sky-500/30 dark:text-sky-400",
    "SEV-4": "bg-slate-500/15 text-slate-600 border-slate-500/30 dark:text-slate-300",
  };
  return (
    <span className={`inline-flex items-center rounded-md border px-2 py-0.5 font-mono text-xs font-semibold ${styles[severity]}`}>
      {severity}
    </span>
  );
};

export const StatusPill: React.FC<{ status: IncidentStatus }> = ({ status }) => {
  const styles: Record<IncidentStatus, string> = {
    investigating: "bg-rose-500/15 text-rose-600 dark:text-rose-400",
    identified: "bg-amber-500/15 text-amber-600 dark:text-amber-400",
    monitoring: "bg-sky-500/15 text-sky-600 dark:text-sky-400",
    resolved: "bg-emerald-500/15 text-emerald-600 dark:text-emerald-400",
    reopened: "bg-purple-500/15 text-purple-600 dark:text-purple-400",
  };
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium capitalize ${styles[status]}`}>
      {status}
    </span>
  );
};

export const HealthBadge: React.FC<{ status: ServiceHealth }> = ({ status }) => {
  const map: Record<ServiceHealth, { label: string; cls: string; dot: string }> = {
    operational: { label: "Operational", cls: "text-emerald-600 dark:text-emerald-400", dot: "bg-emerald-500" },
    degraded: { label: "Degraded", cls: "text-amber-600 dark:text-amber-400", dot: "bg-amber-500" },
    partial_outage: { label: "Partial Outage", cls: "text-orange-600 dark:text-orange-400", dot: "bg-orange-500" },
    major_outage: { label: "Major Outage", cls: "text-rose-600 dark:text-rose-400", dot: "bg-rose-500" },
  };
  const info = map[status];
  return (
    <span className={`inline-flex items-center gap-1.5 text-xs font-medium ${info.cls}`}>
      <span className={`h-2 w-2 rounded-full ${info.dot}`} />
      {info.label}
    </span>
  );
};

export const Spinner: React.FC<{ label?: string }> = ({ label = "Loading..." }) => (
  <div className="flex items-center justify-center gap-2 py-10 text-sm text-slate-500 dark:text-slate-400">
    <span className="h-4 w-4 animate-spin rounded-full border-2 border-brand-500 border-t-transparent" />
    <span>{label}</span>
  </div>
);

export const EmptyState: React.FC<{ title: string; description: string; action?: React.ReactNode }> = ({
  title,
  description,
  action,
}) => (
  <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 px-6 py-12 text-center dark:border-slate-700">
    <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">{title}</h3>
    <p className="mt-1 max-w-sm text-xs text-slate-500 dark:text-slate-400">{description}</p>
    {action && <div className="mt-4">{action}</div>}
  </div>
);
