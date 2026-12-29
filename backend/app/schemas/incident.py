from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.incident import IncidentSeverity, IncidentStatus, TimelineEventType


class IncidentCreate(BaseModel):
    title: str = Field(min_length=4, max_length=200)
    description: str = Field(default="", max_length=5000)
    severity: IncidentSeverity = IncidentSeverity.SEV3
    service_id: str | None = None
    assignee_id: str | None = None
    source: str = Field(default="manual", max_length=40)


class IncidentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=4, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    severity: IncidentSeverity | None = None
    service_id: str | None = None


class IncidentTransitionRequest(BaseModel):
    status: IncidentStatus
    message: str | None = Field(default=None, max_length=2000)


class IncidentAssignRequest(BaseModel):
    assignee_id: str | None = None
    message: str | None = Field(default=None, max_length=1000)


class TimelineCommentCreate(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class TimelineEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    incident_id: str
    author_id: str | None = None
    author_name: str | None = None
    event_type: TimelineEventType
    message: str
    created_at: datetime


class IncidentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    service_id: str | None = None
    service_name: str | None = None
    incident_key: str
    title: str
    description: str
    severity: IncidentSeverity
    status: IncidentStatus
    source: str
    created_by_id: str | None = None
    assignee_id: str | None = None
    assignee_name: str | None = None
    sla_ack_due_at: datetime | None = None
    sla_resolve_due_at: datetime | None = None
    ack_breached: bool = False
    resolve_breached: bool = False
    acknowledged_at: datetime | None = None
    resolved_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class PaginatedIncidentsResponse(BaseModel):
    items: list[IncidentResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
