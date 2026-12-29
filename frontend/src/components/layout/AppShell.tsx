import React, { useState } from "react";
import {
  Activity,
  AlertTriangle,
  CalendarClock,
  FileText,
  Globe,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Search,
  Server,
  Settings,
  Shield,
  Sun,
  X,
} from "lucide-react";
import { useAuth } from "../../contexts/AuthContext";
import { useTheme } from "../../contexts/ThemeContext";

export type NavRoute =
  | "dashboard"
  | "incidents"
  | "services"
  | "oncall"
  | "postmortems"
  | "status"
  | "audit"
  | "settings";

const NAV_ITEMS: { id: NavRoute; label: string; icon: React.FC<{ className?: string }> }[] = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { id: "incidents", label: "Incidents", icon: AlertTriangle },
  { id: "services", label: "Services", icon: Server },
  { id: "oncall", label: "On-Call", icon: CalendarClock },
  { id: "postmortems", label: "Postmortems", icon: FileText },
  { id: "status", label: "Status Page", icon: Globe },
  { id: "audit", label: "Audit Logs", icon: Shield },
  { id: "settings", label: "Settings", icon: Settings },
];

interface AppShellProps {
  route: NavRoute;
  onNavigate: (route: NavRoute) => void;
  onOpenPalette?: () => void;
  children: React.ReactNode;
}

export const AppShell: React.FC<AppShellProps> = ({
  route,
  onNavigate,
  onOpenPalette,
  children,
}) => {
  const { user, activeOrgName, activeRole, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [mobileOpen, setMobileOpen] = useState(false);

  const navContent = (
    <div className="flex h-full flex-col justify-between p-4">
      <div>
        <div className="mb-6 flex items-center gap-2.5 px-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-white shadow-sm">
            <Activity className="h-4 w-4" />
          </div>
          <div className="min-w-0">
            <div className="text-sm font-bold tracking-tight text-slate-900 dark:text-white">
              IncidentIQ
            </div>
            <div className="truncate text-[11px] text-slate-500 dark:text-slate-400">
              {activeOrgName || "Workspace"}
            </div>
          </div>
        </div>
        <nav className="space-y-1" aria-label="Main navigation">
          {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
            const active = route === id;
            return (
              <button
                key={id}
                onClick={() => {
                  onNavigate(id);
                  setMobileOpen(false);
                }}
                className={`flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition ${
                  active
                    ? "bg-brand-600/10 text-brand-600 dark:bg-brand-500/20 dark:text-brand-400"
                    : "text-slate-600 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800/70 dark:hover:text-slate-200"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                {label}
              </button>
            );
          })}
        </nav>
      </div>

      <div className="space-y-3 border-t border-slate-200 pt-4 dark:border-slate-800">
        <div className="flex items-center justify-between px-2">
          <div className="min-w-0">
            <div className="truncate text-xs font-semibold text-slate-900 dark:text-slate-100">
              {user?.full_name}
            </div>
            <div className="truncate text-[11px] capitalize text-slate-500 dark:text-slate-400">
              {activeRole || "member"}
            </div>
          </div>
          <button
            onClick={logout}
            aria-label="Sign out"
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-rose-500 dark:hover:bg-slate-800"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-slate-50 dark:bg-slate-950">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-brand-600 focus:px-4 focus:py-2 focus:text-sm focus:text-white"
      >
        Skip to main content
      </a>

      <aside className="hidden w-60 shrink-0 border-r border-slate-200 bg-white dark:border-slate-800/80 dark:bg-slate-900/50 md:block">
        {navContent}
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex md:hidden">
          <div
            className="fixed inset-0 bg-slate-950/60"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 w-64 bg-white shadow-xl dark:bg-slate-900">
            <button
              onClick={() => setMobileOpen(false)}
              aria-label="Close navigation menu"
              className="absolute right-3 top-4 rounded-lg p-1 text-slate-500"
            >
              <X className="h-4 w-4" />
            </button>
            {navContent}
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-14 items-center justify-between border-b border-slate-200 bg-white/80 px-4 backdrop-blur dark:border-slate-800/80 dark:bg-slate-950/80 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation menu"
              className="rounded-lg p-1.5 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800 md:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <h1 className="text-sm font-semibold capitalize text-slate-900 dark:text-slate-100">
              {route === "oncall" ? "On-Call Schedules" : route === "status" ? "Public Status Page" : route}
            </h1>
          </div>

          <div className="flex items-center gap-2">
            {onOpenPalette && (
              <button
                onClick={onOpenPalette}
                className="hidden items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs text-slate-500 hover:border-slate-300 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400 sm:flex"
              >
                <Search className="h-3.5 w-3.5" />
                <span>Quick jump</span>
                <kbd className="rounded bg-slate-200 px-1.5 py-0.5 font-mono text-[10px] dark:bg-slate-800">
                  Ctrl K
                </kbd>
              </button>
            )}
            <button
              onClick={toggleTheme}
              aria-label="Toggle color theme"
              className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800"
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
          </div>
        </header>

        <main id="main-content" className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6">
          {children}
        </main>
      </div>
    </div>
  );
};
