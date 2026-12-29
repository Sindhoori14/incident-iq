import React, { useEffect, useState } from "react";
import { Search } from "lucide-react";
import type { NavRoute } from "../layout/AppShell";

const COMMANDS: { id: NavRoute; label: string; hint: string }[] = [
  { id: "dashboard", label: "Dashboard", hint: "Reliability KPIs & trends" },
  { id: "incidents", label: "Incidents", hint: "Active & historical queue" },
  { id: "services", label: "Service Catalog", hint: "Health & ownership tiers" },
  { id: "oncall", label: "On-Call Schedules", hint: "Current responders & rotations" },
  { id: "postmortems", label: "Postmortems", hint: "Blameless reviews & action items" },
  { id: "status", label: "Public Status Page", hint: "Customer-facing status" },
  { id: "audit", label: "Audit Logs", hint: "Compliance trail" },
  { id: "settings", label: "Settings", hint: "Profile, team & webhooks" },
];

export const CommandPalette: React.FC<{
  open: boolean;
  onClose: () => void;
  onSelect: (route: NavRoute) => void;
}> = ({ open, onClose, onSelect }) => {
  const [query, setQuery] = useState("");

  useEffect(() => {
    if (!open) setQuery("");
  }, [open]);

  if (!open) return null;
  const filtered = COMMANDS.filter((c) =>
    `${c.label} ${c.hint}`.toLowerCase().includes(query.toLowerCase())
  );

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center bg-slate-950/60 p-4 pt-24 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-label="Quick navigation"
      onClick={onClose}
    >
      <div
        className="w-full max-w-md overflow-hidden rounded-xl border border-slate-200 bg-white shadow-2xl dark:border-slate-800 dark:bg-slate-900"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-2 border-b border-slate-200 px-3 py-2.5 dark:border-slate-800">
          <Search className="h-4 w-4 text-slate-400" />
          <input
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Jump to view..."
            className="w-full bg-transparent text-sm outline-none dark:text-white"
          />
        </div>
        <div className="max-h-64 overflow-y-auto p-1.5">
          {filtered.map((cmd) => (
            <button
              key={cmd.id}
              onClick={() => {
                onSelect(cmd.id);
                onClose();
              }}
              className="flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-sm hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              <span className="font-medium text-slate-900 dark:text-slate-100">{cmd.label}</span>
              <span className="text-xs text-slate-500">{cmd.hint}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};
