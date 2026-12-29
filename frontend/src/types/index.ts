export type OrgRole = "owner" | "admin" | "responder" | "viewer";
export type ServiceHealth = "operational" | "degraded" | "partial_outage" | "major_outage";
export type IncidentSeverity = "SEV-1" | "SEV-2" | "SEV-3" | "SEV-4";
export type IncidentStatus = "investigating" | "identified" | "monitoring" | "resolved" | "reopened";

export interface OrganizationSummary {
  id: string;
  name: string;
  slug: string;
  role: OrgRole;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  job_title: string | null;
  is_active: boolean;
  created_at: string;
  organizations: OrganizationSummary[];
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface Member {
  id: string;
  user_id: string;
  email: string;
  full_name: string;
  job_title: string | null;
  role: OrgRole;
  created_at: string;
}

export interface Service {
  id: string;
  organization_id: string;
  name: string;
  slug: string;
  description: string | null;
  tier: number;
  health_status: ServiceHealth;
  owner_team: string | null;
  repository_url: string | null;
  created_at: string;
  updated_at: string;
}

export interface Incident {
  id: string;
  organization_id: string;
  service_id: string | null;
  service_name: string | null;
  incident_key: string;
  title: string;
  description: string;
  severity: IncidentSeverity;
  status: IncidentStatus;
  source: string;
  assignee_id: string | null;
  assignee_name: string | null;
  sla_ack_due_at: string | null;
  sla_resolve_due_at: string | null;
  ack_breached: boolean;
  resolve_breached: boolean;
  acknowledged_at: string | null;
  resolved_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface PaginatedIncidents {
  items: Incident[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface TimelineEvent {
  id: string;
  incident_id: string;
  author_id: string | null;
  author_name: string | null;
  event_type: string;
  message: string;
  created_at: string;
}

export interface RotationMember {
  user_id: string;
  full_name: string;
  email: string;
  position: number;
}

export interface OnCallSchedule {
  id: string;
  name: string;
  description: string | null;
  timezone: string;
  rotation_hours: number;
  anchor_time: string;
  rotations: RotationMember[];
  current_oncall: RotationMember | null;
  created_at: string;
}

export interface ActionItem {
  id: string;
  postmortem_id: string;
  title: string;
  owner_id: string | null;
  completed: boolean;
  due_date: string | null;
  created_at: string;
}

export interface Postmortem {
  id: string;
  incident_id: string;
  incident_key: string | null;
  title: string;
  summary: string;
  root_cause: string;
  impact: string;
  lessons_learned: string;
  published: boolean;
  action_items: ActionItem[];
  created_at: string;
  updated_at: string;
}

export interface AnalyticsOverview {
  total_incidents: number;
  active_incidents: number;
  resolved_incidents: number;
  services_count: number;
  mtta_minutes: number;
  mttr_minutes: number;
  sla_compliance_rate: number;
  by_severity: Record<string, number>;
  by_status: Record<string, number>;
}

export interface TrendPoint {
  date: string;
  opened: number;
  resolved: number;
}

export interface AuditLogEntry {
  id: string;
  action: string;
  resource_type: string;
  resource_id: string | null;
  actor_name: string;
  details_json: string | null;
  created_at: string;
}

export interface WebhookEndpoint {
  id: string;
  name: string;
  service_id: string | null;
  ingest_token: string;
  signing_secret?: string;
  signing_secret_preview: string;
  ingest_path?: string;
  is_active: boolean;
  created_at: string;
}
