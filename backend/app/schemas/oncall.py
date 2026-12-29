from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class OnCallScheduleCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=400)
    timezone: str = Field(default="UTC", max_length=64)
    rotation_hours: int = Field(default=168, ge=1, le=720)
    member_user_ids: list[str] = Field(min_length=1)


class OnCallScheduleUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=400)
    timezone: str | None = Field(default=None, max_length=64)
    rotation_hours: int | None = Field(default=None, ge=1, le=720)
    member_user_ids: list[str] | None = Field(default=None, min_length=1)


class RotationMemberResponse(BaseModel):
    user_id: str
    full_name: str
    email: str
    position: int


class OnCallScheduleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    name: str
    description: str | None = None
    timezone: str
    rotation_hours: int
    anchor_time: datetime
    rotations: list[RotationMemberResponse] = []
    current_oncall: RotationMemberResponse | None = None
    created_at: datetime
