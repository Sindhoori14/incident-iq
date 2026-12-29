import React, { useEffect, useState } from "react";
import { Globe } from "lucide-react";
import { apiRequest } from "../lib/api";
import { useAuth } from "../contexts/AuthContext";
import type { Service, ServiceHealth } from "../types";
import { Card } from "../components/ui/Primitives";
import { HealthBadge, Spinner } from "../components/ui/Badges";

interface PublicStatusPayload {
  organization_name: string;
  organization_slug: string;
  overall_status: ServiceHealth;
  services: Service[];
  active_incidents: { incident_key: string; title: string; severity: string; status: string }[];
}

export const StatusPage: React.FC = () => {
  const { activeOrgSlug } = useAuth();
  const [data, setData] = useState<PublicStatusPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!activeOrgSlug) return;
    apiRequest<PublicStatusPayload>(`/status/${activeOrgSlug}`)
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load status page."))
      .finally(() => setLoading(false));
  }, [activeOrgSlug]);

  if (loading) return <Spinner />;
  if (error) {
    return (
      <Card>
        <p role="alert" className="text-sm text-rose-500">{error}</p>
      </Card>
    );
  }
  if (!data) return null;

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <Card className="flex items-center justify-between">
        <div>
          <h2 className="flex items-center gap-2 text-lg font-bold text-slate-900 dark:text-white">
            <Globe className="h-5 w-5 text-brand-500" />
            {data.organization_name} Status
          </h2>
          <p className="mt-0.5 text-xs text-slate-500">
            Public endpoint: <code className="font-mono">/api/v1/status/{data.organization_slug}</code>
          </p>
        </div>
        <HealthBadge status={data.overall_status} />
      </Card>

      <Card className="divide-y divide-slate-200 p-0 dark:divide-slate-800">
        {data.services.map((svc) => (
          <div key={svc.id} className="flex items-center justify-between px-5 py-3.5">
            <div>
              <p className="text-sm font-medium text-slate-900 dark:text-white">{svc.name}</p>
              <p className="text-xs text-slate-500">{svc.owner_team || `Tier ${svc.tier}`}</p>
            </div>
            <HealthBadge status={svc.health_status} />
          </div>
        ))}
      </Card>

      {data.active_incidents.length > 0 && (
        <Card className="space-y-3">
          <h3 className="text-sm font-semibold text-slate-900 dark:text-white">Active Incidents</h3>
          {data.active_incidents.map((inc) => (
            <div key={inc.incident_key} className="rounded-lg border border-rose-500/20 bg-rose-500/5 p-3 text-xs">
              <strong className="font-mono">{inc.incident_key}</strong> · {inc.title} ({inc.status})
            </div>
          ))}
        </Card>
      )}
    </div>
  );
};
