import React, { useCallback, useEffect, useState } from "react";
import { CheckSquare, FileText, Square } from "lucide-react";
import { apiRequest } from "../lib/api";
import type { Postmortem } from "../types";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { Button, Card, Input } from "../components/ui/Primitives";
import { EmptyState, Spinner } from "../components/ui/Badges";

export const PostmortemsPage: React.FC = () => {
  const { activeRole } = useAuth();
  const { notify } = useToast();
  const [items, setItems] = useState<Postmortem[]>([]);
  const [loading, setLoading] = useState(true);
  const [newTask, setNewTask] = useState<Record<string, string>>({});
  const canMutate = activeRole !== "viewer";

  const load = useCallback(async () => {
    try {
      setItems(await apiRequest<Postmortem[]>("/postmortems"));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const toggleAction = async (pmId: string, itemId: string, completed: boolean) => {
    try {
      await apiRequest(`/postmortems/${pmId}/action-items/${itemId}`, {
        method: "PATCH",
        body: JSON.stringify({ completed: !completed }),
      });
      load();
    } catch {
      notify("Could not update action item.", "error");
    }
  };

  const addAction = async (pmId: string) => {
    const title = (newTask[pmId] || "").trim();
    if (!title) return;
    try {
      await apiRequest(`/postmortems/${pmId}/action-items`, {
        method: "POST",
        body: JSON.stringify({ title }),
      });
      setNewTask((prev) => ({ ...prev, [pmId]: "" }));
      notify("Action item added.", "success");
      load();
    } catch {
      notify("Failed to add action item.", "error");
    }
  };

  if (loading) return <Spinner />;

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-lg font-semibold text-slate-900 dark:text-white">Postmortems</h2>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Blameless incident reviews and follow-up remediation tracking
        </p>
      </div>

      {items.length === 0 ? (
        <EmptyState
          title="No postmortems yet"
          description="Postmortem reports created for resolved incidents will appear here."
        />
      ) : (
        <div className="space-y-4">
          {items.map((pm) => (
            <Card key={pm.id} className="space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <FileText className="h-4 w-4 text-brand-500" />
                    <h3 className="font-semibold text-slate-900 dark:text-white">{pm.title}</h3>
                    {pm.incident_key && (
                      <span className="font-mono text-xs text-slate-500">{pm.incident_key}</span>
                    )}
                  </div>
                  <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{pm.summary}</p>
                </div>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                    pm.published
                      ? "bg-emerald-500/15 text-emerald-600 dark:text-emerald-400"
                      : "bg-slate-200 text-slate-600 dark:bg-slate-800 dark:text-slate-400"
                  }`}
                >
                  {pm.published ? "Published" : "Draft"}
                </span>
              </div>

              <div className="grid gap-3 rounded-lg bg-slate-50 p-3 text-xs dark:bg-slate-950/60 sm:grid-cols-3">
                <div>
                  <strong className="text-slate-700 dark:text-slate-300">Root Cause</strong>
                  <p className="mt-1 text-slate-600 dark:text-slate-400">{pm.root_cause || "—"}</p>
                </div>
                <div>
                  <strong className="text-slate-700 dark:text-slate-300">Impact</strong>
                  <p className="mt-1 text-slate-600 dark:text-slate-400">{pm.impact || "—"}</p>
                </div>
                <div>
                  <strong className="text-slate-700 dark:text-slate-300">Lessons Learned</strong>
                  <p className="mt-1 text-slate-600 dark:text-slate-400">
                    {pm.lessons_learned || "—"}
                  </p>
                </div>
              </div>

              <div className="space-y-2">
                <h4 className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                  Action Items
                </h4>
                {pm.action_items.map((ai) => (
                  <button
                    key={ai.id}
                    disabled={!canMutate}
                    onClick={() => toggleAction(pm.id, ai.id, ai.completed)}
                    className="flex w-full items-center gap-2 rounded-lg px-2 py-1.5 text-left text-xs hover:bg-slate-100 dark:hover:bg-slate-800"
                  >
                    {ai.completed ? (
                      <CheckSquare className="h-4 w-4 text-emerald-500" />
                    ) : (
                      <Square className="h-4 w-4 text-slate-400" />
                    )}
                    <span className={ai.completed ? "line-through text-slate-400" : ""}>
                      {ai.title}
                    </span>
                  </button>
                ))}
                {canMutate && (
                  <div className="flex gap-2 pt-1">
                    <div className="flex-1">
                      <Input
                        placeholder="Add remediation task..."
                        value={newTask[pm.id] || ""}
                        onChange={(e) =>
                          setNewTask((prev) => ({ ...prev, [pm.id]: e.target.value }))
                        }
                      />
                    </div>
                    <Button size="sm" variant="secondary" onClick={() => addAction(pm.id)}>
                      Add
                    </Button>
                  </div>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};
