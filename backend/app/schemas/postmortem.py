from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ActionItemCreate(BaseModel):
    title: str = Field(min_length=3, max_length=240)
    owner_id: str | None = None
    due_date: datetime | None = None


class ActionItemUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=240)
    completed: bool | None = None
    owner_id: str | None = None


class ActionItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    postmortem_id: str
    title: str
    owner_id: str | None = None
    completed: bool
    due_date: datetime | None = None
    created_at: datetime


class PostmortemCreate(BaseModel):
    incident_id: str
    title: str = Field(min_length=4, max_length=200)
    summary: str = ""
    root_cause: str = ""
    impact: str = ""
    lessons_learned: str = ""
    published: bool = False


class PostmortemUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=4, max_length=200)
    summary: str | None = None
    root_cause: str | None = None
    impact: str | None = None
    lessons_learned: str | None = None
    published: bool | None = None


class PostmortemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    incident_id: str
    incident_key: str | None = None
    author_id: str | None = None
    title: str
    summary: str
    root_cause: str
    impact: str
    lessons_learned: str
    published: bool
    action_items: list[ActionItemResponse] = []
    created_at: datetime
    updated_at: datetime
