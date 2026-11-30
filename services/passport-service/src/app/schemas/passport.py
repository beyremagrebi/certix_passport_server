from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class ItemSource(str, Enum):
    ACHIEVEMENT = "achievement"
    MANUAL = "manual"


class ItemStatus(str, Enum):
    EARNED = "earned"
    IN_PROGRESS = "in_progress"
    CLAIMED = "claimed"


class Visibility(str, Enum):
    PUBLIC = "public"
    PRIVATE = "private"


class PassportItem(BaseModel):
    id: str
    category: str
    date: datetime
    title: str
    status: ItemStatus
    visibility: Visibility
    source: ItemSource
    description: str | None = None


class PassportProfile(BaseModel):
    id: str
    email: str
    first_name: str
    last_name: str
    role: str
    study_program: str | None = None
    level: str | None = None
    linkedin_url: str | None = None
    github_url: str | None = None
    profile_photo_ref: str | None = None
    public_slug: str
    public_link_active: bool

    model_config = ConfigDict(from_attributes=True)


class PassportResponse(BaseModel):
    profile: PassportProfile | None
    items: list[PassportItem]
    partial: bool = False
    errors: dict[str, str] = Field(default_factory=dict)