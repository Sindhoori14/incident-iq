import React, { useEffect, useState } from "react";
import { KeyRound, Plus, Trash2, Webhook } from "lucide-react";
import { apiRequest } from "../lib/api";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import type { Member, OrgRole, WebhookEndpoint } from "../types";
import { Button, Card, Input } from "../components/ui/Primitives";
import { ConfirmDialog } from "../components/ui/ConfirmDialog";

export const SettingsPage: React.FC = () => {
  const { user, activeRole, refreshUser } = useAuth();
  const { notify } = useToast();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [jobTitle, setJobTitle] = useState(user?.job_title || "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [members, setMembers] = useState<Member[]>([]);
  const [webhooks, setWebhooks] = useState<WebhookEndpoint[]>([]);
  const [hookName, setHookName] = useState("");
  const [latestHook, setLatestHook] = useState<WebhookEndpoint | null>(null);
  const [confirmMember, setConfirmMember] = useState<Member | null>(null);
  const [confirmHook, setConfirmHook] = useState<WebhookEndpoint | null>(null);
  const [busy, setBusy] = useState(false);

  const isAdmin = activeRole === "owner" || activeRole === "admin";
  const isOwner = activeRole === "owner";

  useEffect(() => {
    apiRequest<Member[]>("/organizations/members").then(setMembers).catch(() => {});
    apiRequest<WebhookEndpoint[]>("/webhooks").then(setWebhooks).catch(() => {});
  }, []);

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest("/users/me", {
        method: "PATCH",
        body: JSON.stringify({ full_name: fullName, job_title: jobTitle }),
      });
      await refreshUser();
      notify("Profile updated.", "success");
    } catch {
      notify("Failed to update profile.", "error");
    }
  };

  const changePwd = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest("/users/me/change-password", {
        method: "POST",
        body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
      });
      setCurrentPassword("");
      setNewPassword("");
      notify("Password updated.", "success");
    } catch (err) {
      notify(err instanceof Error ? err.message : "Password change failed.", "error");
    }
  };

  const updateMemberRole = async (member: Member, nextRole: OrgRole) => {
    try {
      const updated = await apiRequest<Member>(`/organizations/members/${member.id}`, {
        method: "PATCH",
        body: JSON.stringify({ role: nextRole }),
      });
      setMembers((prev) => prev.map((m) => (m.id === member.id ? updated : m)));
      notify(`Updated ${member.full_name} to ${nextRole}.`, "success");
    } catch (err) {
      notify(err instanceof Error ? err.message : "Failed to update role.", "error");
    }
  };

  const removeMember = async () => {
    if (!confirmMember) return;
    setBusy(true);
    try {
      await apiRequest(`/organizations/members/${confirmMember.id}`, { method: "DELETE" });
      setMembers((prev) => prev.filter((m) => m.id !== confirmMember.id));
      notify(`Removed ${confirmMember.full_name}.`, "success");
      setConfirmMember(null);
    } catch (err) {
      notify(err instanceof Error ? err.message : "Failed to remove member.", "error");
    } finally {
      setBusy(false);
    }
  };

  const createHook = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const created = await apiRequest<WebhookEndpoint>("/webhooks", {
        method: "POST",
        body: JSON.stringify({ name: hookName }),
      });
      setLatestHook(created);
      setWebhooks((prev) => [created, ...prev]);
      setHookName("");
      notify("Webhook created.", "success");
    } catch (err) {
      notify(err instanceof Error ? err.message : "Webhook creation failed.", "error");
    }
  };

  const deleteHook = async () => {
    if (!confirmHook) return;
    setBusy(true);
    try {
      await apiRequest(`/webhooks/${confirmHook.id}`, { method: "DELETE" });
      setWebhooks((prev) => prev.filter((w) => w.id !== confirmHook.id));
      notify(`Deleted webhook ${confirmHook.name}.`, "success");
      setConfirmHook(null);
    } catch (err) {
      notify(err instanceof Error ? err.message : "Failed to delete webhook.", "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card>
        <h3 className="mb-4 text-sm font-semibold text-slate-900 dark:text-white">Profile</h3>
        <form onSubmit={saveProfile} className="space-y-3">
          <Input label="Full Name" value={fullName} onChange={(e) => setFullName(e.target.value)} />
          <Input label="Job Title" value={jobTitle} onChange={(e) => setJobTitle(e.target.value)} />
          <Button type="submit" size="sm">Save Profile</Button>
        </form>
      </Card>

      <Card>
        <h3 className="mb-4 flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
          <KeyRound className="h-4 w-4 text-brand-500" /> Security
        </h3>
        <form onSubmit={changePwd} className="space-y-3">
          <Input
            label="Current Password"
            type="password"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            required
          />
          <Input
            label="New Password"
            type="password"
            minLength={8}
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            required
          />
          <Button type="submit" size="sm">Update Password</Button>
        </form>
      </Card>

      <Card>
        <h3 className="mb-3 text-sm font-semibold text-slate-900 dark:text-white">Team Members</h3>
        <div className="divide-y divide-slate-200 dark:divide-slate-800">
          {members.map((m) => {
            const canEdit = isAdmin && (m.role !== "owner" || isOwner);
            const canRemove = canEdit && m.user_id !== user?.id;
            return (
              <div key={m.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5 text-xs">
                <div className="min-w-0">
                  <p className="truncate font-medium text-slate-900 dark:text-slate-100">{m.full_name}</p>
                  <p className="truncate text-slate-500">{m.email}</p>
                </div>
                <div className="flex items-center gap-2">
                  {canEdit ? (
                    <select
                      aria-label={`Role for ${m.full_name}`}
                      value={m.role}
                      onChange={(e) => updateMemberRole(m, e.target.value as OrgRole)}
                      className="rounded border border-slate-300 bg-transparent px-2 py-1 font-mono text-[11px] uppercase dark:border-slate-700"
                    >
                      {isOwner && <option value="owner">owner</option>}
                      <option value="admin">admin</option>
                      <option value="responder">responder</option>
                      <option value="viewer">viewer</option>
                    </select>
                  ) : (
                    <span className="rounded bg-slate-100 px-2 py-0.5 font-mono uppercase dark:bg-slate-800">
                      {m.role}
                    </span>
                  )}
                  {canRemove && (
                    <button
                      type="button"
                      aria-label={`Remove ${m.full_name}`}
                      onClick={() => setConfirmMember(m)}
                      className="rounded p-1 text-slate-400 hover:bg-rose-500/10 hover:text-rose-500"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </Card>

      <Card className="space-y-3">
        <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
          <Webhook className="h-4 w-4 text-brand-500" /> Alert Webhooks
        </h3>
        {isAdmin && (
          <form onSubmit={createHook} className="flex gap-2">
            <div className="flex-1">
              <Input
                placeholder="e.g. Prometheus Production"
                value={hookName}
                onChange={(e) => setHookName(e.target.value)}
                required
              />
            </div>
            <Button type="submit" size="sm">
              <Plus className="h-3.5 w-3.5" /> Add
            </Button>
          </form>
        )}
        {latestHook?.ingest_path && (
          <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs">
            <p className="font-semibold text-emerald-600 dark:text-emerald-400">
              New Webhook Ready (Save Signing Secret Now)
            </p>
            <code className="mt-1 block break-all font-mono text-[11px]">{latestHook.ingest_path}</code>
            {latestHook.signing_secret && (
              <code className="mt-1 block break-all font-mono text-[11px] text-amber-700 dark:text-amber-300">
                Secret: {latestHook.signing_secret}
              </code>
            )}
          </div>
        )}
        <div className="divide-y divide-slate-200 dark:divide-slate-800">
          {webhooks.map((w) => (
            <div key={w.id} className="flex items-center justify-between py-2 text-xs">
              <span className="font-medium">{w.name}</span>
              <div className="flex items-center gap-2">
                <span className="font-mono text-slate-500">{w.signing_secret_preview}</span>
                {isAdmin && (
                  <button
                    type="button"
                    aria-label={`Delete webhook ${w.name}`}
                    onClick={() => setConfirmHook(w)}
                    className="rounded p-1 text-slate-400 hover:bg-rose-500/10 hover:text-rose-500"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      </Card>

      <ConfirmDialog
        open={Boolean(confirmMember)}
        title="Remove Team Member"
        description={`Remove ${confirmMember?.full_name || "this member"} from your workspace? They will lose access immediately.`}
        confirmLabel="Remove"
        busy={busy}
        onCancel={() => setConfirmMember(null)}
        onConfirm={removeMember}
      />
      <ConfirmDialog
        open={Boolean(confirmHook)}
        title="Delete Webhook Endpoint"
        description={`Delete webhook "${confirmHook?.name || ""}"? Inbound alerts using its token will stop working immediately.`}
        confirmLabel="Delete"
        busy={busy}
        onCancel={() => setConfirmHook(null)}
        onConfirm={deleteHook}
      />
    </div>
  );
};
