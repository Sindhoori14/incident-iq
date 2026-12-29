import React from "react";
import type { TrendPoint } from "../../types";

export const IncidentTrendChart: React.FC<{ data: TrendPoint[] }> = ({ data }) => {
  const maxVal = Math.max(1, ...data.flatMap((d) => [d.opened, d.resolved]));
  return (
    <div className="space-y-3">
      <div className="flex h-44 items-end gap-1.5 sm:gap-2">
        {data.map((pt) => {
          const openedH = (pt.opened / maxVal) * 100;
          const resolvedH = (pt.resolved / maxVal) * 100;
          return (
            <div
              key={pt.date}
              className="group flex flex-1 flex-col items-center justify-end gap-1 h-full"
              title={`${pt.date}: ${pt.opened} opened, ${pt.resolved} resolved`}
            >
              <div className="flex w-full items-end justify-center gap-0.5 h-36">
                <div
                  className="w-2 rounded-t bg-rose-500/80 transition group-hover:bg-rose-400 sm:w-2.5"
                  style={{ height: `${Math.max(pt.opened > 0 ? 8 : 2, openedH)}%` }}
                />
                <div
                  className="w-2 rounded-t bg-emerald-500/80 transition group-hover:bg-emerald-400 sm:w-2.5"
                  style={{ height: `${Math.max(pt.resolved > 0 ? 8 : 2, resolvedH)}%` }}
                />
              </div>
              <span className="hidden text-[10px] text-slate-500 sm:block">
                {pt.date.slice(5)}
              </span>
            </div>
          );
        })}
      </div>
      <div className="flex items-center gap-4 text-xs text-slate-500 dark:text-slate-400">
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-sm bg-rose-500" /> Opened
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-sm bg-emerald-500" /> Resolved
        </span>
      </div>
    </div>
  );
};

export const SeverityBreakdownChart: React.FC<{ counts: Record<string, number> }> = ({
  counts,
}) => {
  const rows = [
    { key: "SEV-1", color: "bg-rose-500", label: "Critical" },
    { key: "SEV-2", color: "bg-amber-500", label: "High" },
    { key: "SEV-3", color: "bg-sky-500", label: "Medium" },
    { key: "SEV-4", color: "bg-slate-400", label: "Low" },
  ];
  const total = Math.max(1, Object.values(counts).reduce((a, b) => a + b, 0));

  return (
    <div className="space-y-3.5">
      {rows.map(({ key, color, label }) => {
        const value = counts[key] ?? 0;
        const pct = Math.round((value / total) * 100);
        return (
          <div key={key} className="space-y-1">
            <div className="flex items-center justify-between text-xs">
              <span className="font-medium text-slate-700 dark:text-slate-300">
                <span className="font-mono font-semibold">{key}</span> · {label}
              </span>
              <span className="font-mono text-slate-500">
                {value} ({pct}%)
              </span>
            </div>
            <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
              <div
                className={`h-full rounded-full transition-all ${color}`}
                style={{ width: `${pct}%` }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
};
