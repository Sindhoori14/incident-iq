import React, { useCallback, useEffect, useState } from "react";
import { Download, Plus, Search } from "lucide-react";
import { API_BASE_URL, apiRequest, getAccessToken } from "../lib/api";
import { formatRelativeTime } from "../lib/format";
import type { Incident, PaginatedIncidents, Service } from "../types";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { Button, Card, Select } from "../components/ui/Primitives";
import { EmptyState, SeverityBadge, Spinner, StatusPill } from "../components/ui/Badges";
import { Pagination } from "../components/ui/Pagination";
import { CreateIncidentModal } from "../components/incidents/CreateIncidentModal";

export const IncidentsPage: React.FC<{ onSelectIncident: (id: string) => void }> = ({
  onSelectIncident,
}) => {
  const { activeRole } = useAuth();
  const { notify } = useToast();
  const [data, setData] = useState<PaginatedIncidents | null>(null);
  const [services, setServices] = useState<Service[]>([]);
  const [search, setSearch] = useState("");
  const [severity, setSeverity] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [createOpen, setCreateOpen] = useState(false);

  const canMutate = activeRole !== "viewer";

  const load = useCallback(async () => {
    setLoading(true);
    const params = new URLSearchParams({ page: String(page), page_size: "10" });
    if (search.trim()) params.set("search", search.trim());
    if (severity) params.set("severity", severity);
    if (status) params.set("status", status);
    try {
      const res = await apiRequest<PaginatedIncidents>(`/incidents?${params.toString()}`);
      setData(res);
    } finally {
      setLoading(false);
    }
  }, [page, search, severity, status]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    apiRequest<Service[]>("/services").then(setServices).catch(() => {});
  }, []);

  const handleExport = async () => {
    try {
      const token = getAccessToken();
      const resp = await fetch(`${API_BASE_URL}/incidents/export/csv`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!resp.ok) throw new Error("Export failed");
      const blob = await resp.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "incidentiq-incidents.csv";
      a.click();
      URL.revokeObjectURL(url);
      notify("Exported incidents to CSV.", "success");
    } catch {
      notify("Failed to export CSV.", "error");
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-900 dark:text-white">Incidents</h2>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Track, acknowledge, escalate, and resolve production incidents
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="secondary" size="sm" onClick={handleExport}>
            <Download className="h-3.5 w-3.5" />
            Export CSV
          </Button>
          {canMutate && (
            <Button size="sm" onClick={() => setCreateOpen(true)}>
              <Plus className="h-3.5 w-3.5" />
              New Incident
            </Button>
          )}
        </div>
      </div>

      <Card className="p-4">
        <div className="grid gap-3 sm:grid-cols-3">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              value={search}
              onChange={(e) => { setSearch(e.target.value); setPage(1); }}
              placeholder="Search key, title, description..."
              className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
            />
          </div>
          <Select value={severity} onChange={(e) => { setSeverity(e.target.value); setPage(1); }}>
            <option value="">All severities</option>
            <option value="SEV-1">SEV-1 Critical</option>
            <option value="SEV-2">SEV-2 High</option>
            <option value="SEV-3">SEV-3 Medium</option>
            <option value="SEV-4">SEV-4 Low</option>
          </Select>
          <Select value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
            <option value="">All statuses</option>
            <option value="investigating">Investigating</option>
            <option value="identified">Identified</option>
            <option value="monitoring">Monitoring</option>
            <option value="resolved">Resolved</option>
            <option value="reopened">Reopened</option>
          </Select>
        </div>
      </Card>

      <Card className="overflow-hidden p-0">
        {loading ? (
          <Spinner />
        ) : !data || data.items.length === 0 ? (
          <div className="p-6">
            <EmptyState
              title="No matching incidents"
              description="Adjust your filters or declare a new incident to get started."
            />
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-200 bg-slate-50 text-xs font-medium text-slate-500 dark:border-slate-800 dark:bg-slate-900/80 dark:text-slate-400">
                  <tr>
                    <th className="px-4 py-3">Key</th>
                    <th className="px-4 py-3">Title</th>
                    <th className="px-4 py-3">Severity</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Service</th>
                    <th className="px-4 py-3">Opened</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                  {data.items.map((inc: Incident) => (
                    <tr
                      key={inc.id}
                      onClick={() => onSelectIncident(inc.id)}
                      className="cursor-pointer transition hover:bg-slate-50 dark:hover:bg-slate-800/40"
                    >
                      <td className="px-4 py-3 font-mono text-xs text-slate-500">
                        {inc.incident_key}
                      </td>
                      <td className="px-4 py-3 font-medium text-slate-900 dark:text-slate-100">
                        <div>{inc.title}</div>
                        {(inc.ack_breached || inc.resolve_breached) && (
                          <span className="mt-0.5 inline-block text-[11px] font-medium text-rose-500">
                            SLA Breached
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        <SeverityBadge severity={inc.severity} />
                      </td>
                      <td className="px-4 py-3">
                        <StatusPill status={inc.status} />
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-500 dark:text-slate-400">
                        {inc.service_name || "—"}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-500 dark:text-slate-400">
                        {formatRelativeTime(inc.created_at)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination
              page={data.page}
              totalPages={data.total_pages}
              total={data.total}
              onPageChange={setPage}
            />
          </>
        )}
      </Card>

      <CreateIncidentModal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        services={services}
        onCreated={() => {
          setCreateOpen(false);
          load();
        }}
      />
    </div>
  );
};
