import React, { useEffect, useState } from "react";
import { Shield } from "lucide-react";
import { apiRequest } from "../lib/api";
import { formatDateTime } from "../lib/format";
import type { AuditLogEntry } from "../types";
import { Card } from "../components/ui/Primitives";
import { EmptyState, Spinner } from "../components/ui/Badges";

export const AuditLogsPage: React.FC = () => {
  const [logs, setLogs] = useState<AuditLogEntry[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiRequest<AuditLogEntry[]>("/audit-logs")
      .then(setLogs)
      .catch((err) => setError(err instanceof Error ? err.message : "Access restricted."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Spinner />;
  if (error) {
    return (
      <Card>
        <p className="text-sm text-rose-500">{error}</p>
      </Card>
    );
  }

  return (
    <div className="space-y-4">
      <h2 className="flex items-center gap-2 text-lg font-semibold text-slate-900 dark:text-white">
        <Shield className="h-5 w-5 text-brand-500" /> Audit Logs
      </h2>
      {logs.length === 0 ? (
        <EmptyState
          title="No audit events yet"
          description="Administrative and security actions recorded by your workspace will appear here."
        />
      ) : (
        <Card className="divide-y divide-slate-200 p-0 dark:divide-slate-800">
          {logs.map((entry) => (
            <div key={entry.id} className="flex flex-wrap items-center justify-between gap-2 px-5 py-3 text-xs">
              <div>
                <span className="font-mono font-semibold text-brand-500">{entry.action}</span>
                <span className="ml-2 text-slate-600 dark:text-slate-300">
                  by {entry.actor_name} on {entry.resource_type}
                </span>
              </div>
              <span className="text-slate-500">{formatDateTime(entry.created_at)}</span>
            </div>
          ))}
        </Card>
      )}
    </div>
  );
};
