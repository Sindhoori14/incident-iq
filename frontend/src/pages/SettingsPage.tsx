import React, { useEffect, useState } from "react";
import { KeyRound, Plus, Webhook } from "lucide-react";
import { apiRequest } from "../lib/api";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import type { Member, WebhookEndpoint } from "../types";
import { Button, Card, Input } from "../components/ui/Primitives";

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

  const isAdmin = activeRole === "owner" || activeRole === "admin";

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
          {members.map((m) => (
            <div key={m.id} className="flex items-center justify-between py-2.5 text-xs">
              <div>
                <p className="font-medium text-slate-900 dark:text-slate-100">{m.full_name}</p>
                <p className="text-slate-500">{m.email}</p>
              </div>
              <span className="rounded bg-slate-100 px-2 py-0.5 font-mono uppercase dark:bg-slate-800">
                {m.role}
              </span>
            </div>
          ))}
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
              New Webhook Ready
            </p>
            <code className="mt-1 block break-all font-mono text-[11px]">{latestHook.ingest_path}</code>
          </div>
        )}
        <div className="divide-y divide-slate-200 dark:divide-slate-800">
          {webhooks.map((w) => (
            <div key={w.id} className="flex items-center justify-between py-2 text-xs">
              <span className="font-medium">{w.name}</span>
              <span className="font-mono text-slate-500">{w.signing_secret_preview}</span>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
};
