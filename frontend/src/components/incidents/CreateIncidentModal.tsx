import React, { useState } from "react";
import { apiRequest } from "../../lib/api";
import { SLA_WINDOWS } from "../../lib/format";
import type { IncidentSeverity, Service } from "../../types";
import { useToast } from "../../contexts/ToastContext";
import { Modal } from "../ui/Modal";
import { Button, Input, Select, Textarea } from "../ui/Primitives";

interface Props {
  open: boolean;
  onClose: () => void;
  services: Service[];
  onCreated: () => void;
}

export const CreateIncidentModal: React.FC<Props> = ({ open, onClose, services, onCreated }) => {
  const { notify } = useToast();
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [severity, setSeverity] = useState<IncidentSeverity>("SEV-2");
  const [serviceId, setServiceId] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const sla = SLA_WINDOWS[severity];

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await apiRequest("/incidents", {
        method: "POST",
        body: JSON.stringify({
          title,
          description,
          severity,
          service_id: serviceId || null,
        }),
      });
      notify("Incident declared successfully.", "success");
      setTitle("");
      setDescription("");
      onCreated();
    } catch (err) {
      notify(err instanceof Error ? err.message : "Failed to declare incident.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title="Declare New Incident">
      <form onSubmit={handleSubmit} className="space-y-4">
        <Input
          label="Incident Title"
          placeholder="e.g. Elevated 5xx errors on checkout API"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          minLength={4}
          required
        />
        <div className="grid gap-3 sm:grid-cols-2">
          <Select
            label="Severity"
            value={severity}
            onChange={(e) => setSeverity(e.target.value as IncidentSeverity)}
          >
            <option value="SEV-1">SEV-1 Critical</option>
            <option value="SEV-2">SEV-2 High</option>
            <option value="SEV-3">SEV-3 Medium</option>
            <option value="SEV-4">SEV-4 Low</option>
          </Select>
          <Select
            label="Affected Service"
            value={serviceId}
            onChange={(e) => setServiceId(e.target.value)}
          >
            <option value="">None / Unassigned</option>
            {services.map((svc) => (
              <option key={svc.id} value={svc.id}>
                {svc.name}
              </option>
            ))}
          </Select>
        </div>

        <div className="rounded-lg border border-brand-500/20 bg-brand-500/5 px-3 py-2 text-xs text-slate-600 dark:text-slate-300">
          SLA Targets for <strong className="font-mono">{severity}</strong>: Acknowledge within{" "}
          <strong>{sla.ack}</strong> · Resolve within <strong>{sla.resolve}</strong>
        </div>

        <Textarea
          label="Description / Initial Findings"
          rows={3}
          placeholder="Share symptoms, affected regions, or dashboard links..."
          value={description}
          onChange={(e) => setDescription(e.target.value)}
        />

        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={submitting}>
            {submitting ? "Creating..." : "Declare Incident"}
          </Button>
        </div>
      </form>
    </Modal>
  );
};
