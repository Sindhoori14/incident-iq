from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.incident import IncidentSeverity, IncidentStatus, ServiceHealth


class ServiceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    tier: int = Field(default=2, ge=1, le=4)
    health_status: ServiceHealth = ServiceHealth.OPERATIONAL
    owner_team: str | None = Field(default=None, max_length=120)
    repository_url: str | None = Field(default=None, max_length=300)


class ServiceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    tier: int | None = Field(default=None, ge=1, le=4)
    health_status: ServiceHealth | None = None
    owner_team: str | None = Field(default=None, max_length=120)
    repository_url: str | None = Field(default=None, max_length=300)


class ServiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    name: str
    slug: str
    description: str | None = None
    tier: int
    health_status: ServiceHealth
    owner_team: str | None = None
    repository_url: str | None = None
    created_at: datetime
    updated_at: datetime


class PublicIncidentSummary(BaseModel):
    incident_key: str
    title: str
    severity: IncidentSeverity
    status: IncidentStatus
    service_name: str | None = None
    created_at: datetime
    resolved_at: datetime | None = None


class PublicStatusResponse(BaseModel):
    organization_name: str
    organization_slug: str
    overall_status: ServiceHealth
    services: list[ServiceResponse]
    active_incidents: list[PublicIncidentSummary]
    recent_resolved_incidents: list[PublicIncidentSummary]
