import React, { useCallback, useEffect, useState } from "react";
import { Plus, Server } from "lucide-react";
import { apiRequest } from "../lib/api";
import type { Service, ServiceHealth } from "../types";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { Button, Card, Input, Select, Textarea } from "../components/ui/Primitives";
import { EmptyState, HealthBadge, Spinner } from "../components/ui/Badges";
import { Modal } from "../components/ui/Modal";

export const ServicesPage: React.FC = () => {
  const { activeRole } = useAuth();
  const { notify } = useToast();
  const [services, setServices] = useState<Service[]>([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [tier, setTier] = useState("1");
  const [ownerTeam, setOwnerTeam] = useState("");
  const [description, setDescription] = useState("");
  const canMutate = activeRole !== "viewer";

  const load = useCallback(async () => {
    try {
      setServices(await apiRequest<Service[]>("/services"));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest("/services", {
        method: "POST",
        body: JSON.stringify({
          name,
          tier: Number(tier),
          owner_team: ownerTeam || null,
          description: description || null,
        }),
      });
      notify("Service registered.", "success");
      setOpen(false);
      setName("");
      setOwnerTeam("");
      setDescription("");
      load();
    } catch (err) {
      notify(err instanceof Error ? err.message : "Failed to create service.", "error");
    }
  };

  const changeHealth = async (id: string, health_status: ServiceHealth) => {
    try {
      await apiRequest(`/services/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ health_status }),
      });
      notify("Service health updated.", "success");
      load();
    } catch (err) {
      notify(err instanceof Error ? err.message : "Update failed.", "error");
    }
  };

  if (loading) return <Spinner />;

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-slate-900 dark:text-white">Service Catalog</h2>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Manage microservices, ownership tiers, and live status indicators
          </p>
        </div>
        {canMutate && (
          <Button size="sm" onClick={() => setOpen(true)}>
            <Plus className="h-3.5 w-3.5" /> Add Service
          </Button>
        )}
      </div>

      {services.length === 0 ? (
        <EmptyState
          title="No services registered"
          description="Add your core APIs and services to link incidents and power your public status page."
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {services.map((svc) => (
            <Card key={svc.id} className="flex flex-col justify-between gap-4">
              <div>
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Server className="h-4 w-4 text-brand-500" />
                    <h3 className="font-semibold text-slate-900 dark:text-white">{svc.name}</h3>
                  </div>
                  <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-[10px] font-semibold text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                    Tier {svc.tier}
                  </span>
                </div>
                <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">
                  {svc.description || "No description provided."}
                </p>
              </div>
              <div className="flex items-center justify-between border-t border-slate-200 pt-3 dark:border-slate-800">
                <HealthBadge status={svc.health_status} />
                {canMutate && (
                  <select
                    aria-label={`Health status for ${svc.name}`}
                    value={svc.health_status}
                    onChange={(e) => changeHealth(svc.id, e.target.value as ServiceHealth)}
                    className="rounded border border-slate-300 bg-transparent px-2 py-1 text-xs dark:border-slate-700"
                  >
                    <option value="operational">Operational</option>
                    <option value="degraded">Degraded</option>
                    <option value="partial_outage">Partial Outage</option>
                    <option value="major_outage">Major Outage</option>
                  </select>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}

      <Modal open={open} onClose={() => setOpen(false)} title="Add Service">
        <form onSubmit={handleCreate} className="space-y-4">
          <Input label="Service Name" value={name} onChange={(e) => setName(e.target.value)} required />
          <div className="grid grid-cols-2 gap-3">
            <Select label="Tier" value={tier} onChange={(e) => setTier(e.target.value)}>
              <option value="1">Tier 1 (Critical)</option>
              <option value="2">Tier 2 (Standard)</option>
              <option value="3">Tier 3 (Internal)</option>
            </Select>
            <Input
              label="Owner Team"
              value={ownerTeam}
              onChange={(e) => setOwnerTeam(e.target.value)}
              placeholder="Platform Core"
            />
          </div>
          <Textarea
            label="Description"
            rows={2}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Create Service</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
