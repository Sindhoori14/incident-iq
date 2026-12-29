import React, { useCallback, useEffect, useState } from "react";
import { ArrowLeft, ArrowUpRight, CheckCircle2, MessageSquare, Send } from "lucide-react";
import { apiRequest } from "../lib/api";
import { formatDateTime } from "../lib/format";
import type { Incident, IncidentStatus, TimelineEvent } from "../types";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { Button, Card, Textarea } from "../components/ui/Primitives";
import { SeverityBadge, Spinner, StatusPill } from "../components/ui/Badges";

const NEXT_STATUSES: Record<IncidentStatus, IncidentStatus[]> = {
  investigating: ["identified", "monitoring", "resolved"],
  identified: ["monitoring", "resolved"],
  monitoring: ["resolved", "investigating"],
  resolved: ["reopened"],
  reopened: ["investigating", "monitoring", "resolved"],
};

export const IncidentDetailPage: React.FC<{
  incidentId: string;
  onBack: () => void;
}> = ({ incidentId, onBack }) => {
  const { activeRole } = useAuth();
  const { notify } = useToast();
  const [incident, setIncident] = useState<Incident | null>(null);
  const [timeline, setTimeline] = useState<TimelineEvent[]>([]);
  const [comment, setComment] = useState("");
  const [loading, setLoading] = useState(true);

  const canMutate = activeRole !== "viewer";

  const load = useCallback(async () => {
    try {
      const [inc, tl] = await Promise.all([
        apiRequest<Incident>(`/incidents/${incidentId}`),
        apiRequest<TimelineEvent[]>(`/incidents/${incidentId}/timeline`),
      ]);
      setIncident(inc);
      setTimeline(tl);
    } finally {
      setLoading(false);
    }
  }, [incidentId]);

  useEffect(() => {
    load();
  }, [load]);

  const act = async (path: string, body?: object, msg?: string) => {
    try {
      await apiRequest(path, {
        method: "POST",
        body: body ? JSON.stringify(body) : undefined,
      });
      if (msg) notify(msg, "success");
      load();
    } catch (err) {
      notify(err instanceof Error ? err.message : "Action failed.", "error");
    }
  };

  const postComment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!comment.trim()) return;
    await act(`/incidents/${incidentId}/timeline`, { message: comment }, "Update posted.");
    setComment("");
  };

  if (loading) return <Spinner />;
  if (!incident) return null;

  return (
    <div className="space-y-6">
      <button
        onClick={onBack}
        className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 hover:text-slate-900 dark:hover:text-slate-100"
      >
        <ArrowLeft className="h-3.5 w-3.5" /> Back to incidents
      </button>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <Card>
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-xs text-slate-500">{incident.incident_key}</span>
              <SeverityBadge severity={incident.severity} />
              <StatusPill status={incident.status} />
            </div>
            <h2 className="mt-2 text-xl font-bold text-slate-900 dark:text-white">
              {incident.title}
            </h2>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
              {incident.description || "No description provided."}
            </p>

            {canMutate && (
              <div className="mt-5 flex flex-wrap gap-2 border-t border-slate-200 pt-4 dark:border-slate-800">
                {!incident.acknowledged_at && (
                  <Button
                    size="sm"
                    onClick={() =>
                      act(`/incidents/${incidentId}/acknowledge`, undefined, "Incident acknowledged.")
                    }
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" /> Acknowledge
                  </Button>
                )}
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() =>
                    act(`/incidents/${incidentId}/escalate`, undefined, "Incident escalated.")
                  }
                >
                  <ArrowUpRight className="h-3.5 w-3.5" /> Escalate
                </Button>
                {NEXT_STATUSES[incident.status].map((next) => (
                  <Button
                    key={next}
                    size="sm"
                    variant={next === "resolved" ? "primary" : "secondary"}
                    onClick={() =>
                      act(
                        `/incidents/${incidentId}/transition`,
                        { status: next },
                        `Status updated to ${next}.`
                      )
                    }
                  >
                    Mark {next}
                  </Button>
                ))}
              </div>
            )}
          </Card>

          <Card>
            <h3 className="mb-4 flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
              <MessageSquare className="h-4 w-4 text-brand-500" />
              Incident Timeline
            </h3>
            <ol className="space-y-4 border-l border-slate-200 pl-4 dark:border-slate-800">
              {timeline.map((ev) => (
                <li key={ev.id} className="relative">
                  <span className="absolute -left-[21px] top-1.5 h-2.5 w-2.5 rounded-full bg-brand-500 ring-4 ring-white dark:ring-slate-900" />
                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                    <span className="font-semibold text-slate-900 dark:text-slate-100">
                      {ev.author_name || "System"}
                    </span>
                    <span className="text-slate-500">{formatDateTime(ev.created_at)}</span>
                  </div>
                  <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{ev.message}</p>
                </li>
              ))}
            </ol>

            {canMutate && (
              <form onSubmit={postComment} className="mt-6 space-y-2 border-t border-slate-200 pt-4 dark:border-slate-800">
                <Textarea
                  rows={2}
                  placeholder="Post an investigation update..."
                  value={comment}
                  onChange={(e) => setComment(e.target.value)}
                />
                <div className="flex justify-end">
                  <Button type="submit" size="sm">
                    <Send className="h-3.5 w-3.5" /> Post Update
                  </Button>
                </div>
              </form>
            )}
          </Card>
        </div>

        <Card className="h-fit space-y-4 text-xs">
          <h3 className="text-sm font-semibold text-slate-900 dark:text-white">Metadata</h3>
          <dl className="space-y-3">
            <div>
              <dt className="text-slate-500">Service</dt>
              <dd className="mt-0.5 font-medium text-slate-900 dark:text-slate-100">
                {incident.service_name || "Unassigned"}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500">Assignee</dt>
              <dd className="mt-0.5 font-medium text-slate-900 dark:text-slate-100">
                {incident.assignee_name || "Unassigned"}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500">Opened</dt>
              <dd className="mt-0.5 font-medium">{formatDateTime(incident.created_at)}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Ack SLA Due</dt>
              <dd className={`mt-0.5 font-medium ${incident.ack_breached ? "text-rose-500" : ""}`}>
                {formatDateTime(incident.sla_ack_due_at)}
                {incident.ack_breached ? " (Breached)" : ""}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500">Resolve SLA Due</dt>
              <dd className={`mt-0.5 font-medium ${incident.resolve_breached ? "text-rose-500" : ""}`}>
                {formatDateTime(incident.sla_resolve_due_at)}
                {incident.resolve_breached ? " (Breached)" : ""}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500">Source</dt>
              <dd className="mt-0.5 font-mono uppercase">{incident.source}</dd>
            </div>
          </dl>
        </Card>
      </div>
    </div>
  );
};
