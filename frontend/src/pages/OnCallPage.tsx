import React, { useCallback, useEffect, useState } from "react";
import { CalendarClock, Plus, UserCheck } from "lucide-react";
import { apiRequest } from "../lib/api";
import type { Member, OnCallSchedule } from "../types";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { Button, Card, Input } from "../components/ui/Primitives";
import { EmptyState, Spinner } from "../components/ui/Badges";
import { Modal } from "../components/ui/Modal";

export const OnCallPage: React.FC = () => {
  const { activeRole } = useAuth();
  const { notify } = useToast();
  const [schedules, setSchedules] = useState<OnCallSchedule[]>([]);
  const [members, setMembers] = useState<Member[]>([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [rotationHours, setRotationHours] = useState("168");
  const [selectedIds, setSelectedIds] = useState<string[]>([]);

  const load = useCallback(async () => {
    try {
      const [s, m] = await Promise.all([
        apiRequest<OnCallSchedule[]>("/oncall"),
        apiRequest<Member[]>("/organizations/members"),
      ]);
      setSchedules(s);
      setMembers(m);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const toggleMember = (id: string) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (selectedIds.length === 0) {
      notify("Select at least one rotation member.", "error");
      return;
    }
    try {
      await apiRequest("/oncall", {
        method: "POST",
        body: JSON.stringify({
          name,
          rotation_hours: Number(rotationHours),
          member_user_ids: selectedIds,
        }),
      });
      notify("On-call schedule created.", "success");
      setOpen(false);
      setName("");
      setSelectedIds([]);
      load();
    } catch (err) {
      notify(err instanceof Error ? err.message : "Failed to create schedule.", "error");
    }
  };

  if (loading) return <Spinner />;

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-slate-900 dark:text-white">
            On-Call Schedules
          </h2>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Automated round-robin rotations with live current responder lookup
          </p>
        </div>
        {activeRole !== "viewer" && (
          <Button size="sm" onClick={() => setOpen(true)}>
            <Plus className="h-3.5 w-3.5" /> New Schedule
          </Button>
        )}
      </div>

      {schedules.length === 0 ? (
        <EmptyState
          title="No on-call schedules"
          description="Create a rotation to automatically track who is currently on call."
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {schedules.map((sched) => (
            <Card key={sched.id} className="space-y-4">
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="flex items-center gap-2 font-semibold text-slate-900 dark:text-white">
                    <CalendarClock className="h-4 w-4 text-brand-500" />
                    {sched.name}
                  </h3>
                  <p className="mt-1 text-xs text-slate-500">
                    Rotates every {sched.rotation_hours}h · {sched.timezone}
                  </p>
                </div>
              </div>
              {sched.current_oncall && (
                <div className="flex items-center gap-2 rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-700 dark:text-emerald-300">
                  <UserCheck className="h-4 w-4" />
                  <span>
                    Currently On-Call: <strong>{sched.current_oncall.full_name}</strong>
                  </span>
                </div>
              )}
              <div className="flex flex-wrap gap-1.5">
                {sched.rotations.map((rot) => (
                  <span
                    key={rot.user_id}
                    className="rounded-full bg-slate-100 px-2.5 py-1 text-xs text-slate-700 dark:bg-slate-800 dark:text-slate-300"
                  >
                    {rot.position + 1}. {rot.full_name}
                  </span>
                ))}
              </div>
            </Card>
          ))}
        </div>
      )}

      <Modal open={open} onClose={() => setOpen(false)} title="Create On-Call Schedule">
        <form onSubmit={handleCreate} className="space-y-4">
          <Input label="Schedule Name" value={name} onChange={(e) => setName(e.target.value)} required />
          <Input
            label="Rotation Interval (hours)"
            type="number"
            min={1}
            max={720}
            value={rotationHours}
            onChange={(e) => setRotationHours(e.target.value)}
            required
          />
          <div className="space-y-2">
            <p className="text-xs font-medium text-slate-700 dark:text-slate-300">
              Select Rotation Members
            </p>
            <div className="space-y-1.5">
              {members.map((m) => (
                <label
                  key={m.user_id}
                  className="flex items-center gap-2 rounded-lg border border-slate-200 px-3 py-2 text-xs dark:border-slate-800"
                >
                  <input
                    type="checkbox"
                    checked={selectedIds.includes(m.user_id)}
                    onChange={() => toggleMember(m.user_id)}
                  />
                  <span className="font-medium">{m.full_name}</span>
                  <span className="text-slate-500">({m.email})</span>
                </label>
              ))}
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Create Schedule</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
