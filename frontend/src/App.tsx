import React, { useEffect, useState } from "react";
import { AuthProvider, useAuth } from "./contexts/AuthContext";
import { ThemeProvider } from "./contexts/ThemeContext";
import { ToastProvider } from "./contexts/ToastContext";
import { AppShell, type NavRoute } from "./components/layout/AppShell";
import { Spinner } from "./components/ui/Badges";
import { CommandPalette } from "./components/ui/CommandPalette";
import { AuthPage } from "./pages/AuthPage";
import { DashboardPage } from "./pages/DashboardPage";
import { IncidentsPage } from "./pages/IncidentsPage";
import { IncidentDetailPage } from "./pages/IncidentDetailPage";
import { ServicesPage } from "./pages/ServicesPage";
import { OnCallPage } from "./pages/OnCallPage";
import { PostmortemsPage } from "./pages/PostmortemsPage";
import { StatusPage } from "./pages/StatusPage";
import { AuditLogsPage } from "./pages/AuditLogsPage";
import { SettingsPage } from "./pages/SettingsPage";

const WorkspaceApp: React.FC = () => {
  const { user, loading } = useAuth();
  const [route, setRoute] = useState<NavRoute>("dashboard");
  const [selectedIncidentId, setSelectedIncidentId] = useState<string | null>(null);
  const [paletteOpen, setPaletteOpen] = useState(false);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPaletteOpen((prev) => !prev);
      } else if (e.key === "Escape") {
        setPaletteOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 dark:bg-slate-950">
        <Spinner label="Starting IncidentIQ..." />
      </div>
    );
  }

  if (!user) return <AuthPage />;

  const navigate = (next: NavRoute) => {
    setSelectedIncidentId(null);
    setRoute(next);
  };

  return (
    <AppShell
      route={route}
      onNavigate={navigate}
      onOpenPalette={() => setPaletteOpen(true)}
    >
      {selectedIncidentId ? (
        <IncidentDetailPage
          incidentId={selectedIncidentId}
          onBack={() => setSelectedIncidentId(null)}
        />
      ) : route === "dashboard" ? (
        <DashboardPage
          onSelectIncident={(id) => setSelectedIncidentId(id)}
          onViewAllIncidents={() => navigate("incidents")}
        />
      ) : route === "incidents" ? (
        <IncidentsPage onSelectIncident={(id) => setSelectedIncidentId(id)} />
      ) : route === "services" ? (
        <ServicesPage />
      ) : route === "oncall" ? (
        <OnCallPage />
      ) : route === "postmortems" ? (
        <PostmortemsPage />
      ) : route === "status" ? (
        <StatusPage />
      ) : route === "audit" ? (
        <AuditLogsPage />
      ) : (
        <SettingsPage />
      )}

      <CommandPalette
        open={paletteOpen}
        onClose={() => setPaletteOpen(false)}
        onSelect={navigate}
      />
    </AppShell>
  );
};

export const App: React.FC = () => (
  <ThemeProvider>
    <ToastProvider>
      <AuthProvider>
        <WorkspaceApp />
      </AuthProvider>
    </ToastProvider>
  </ThemeProvider>
);

export default App;
