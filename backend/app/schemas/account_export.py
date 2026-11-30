import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.enums import RoomStatus, TemplateModeration, TemplateVisibility, UserRole


class ExportedAccount(BaseModel):
    """The account itself; `google_email` is the email of the linked Google account, if any."""

    id: uuid.UUID
    email: str
    display_name: str
    role: UserRole
    has_password: bool
    email_verified_at: datetime | None
    google_email: str | None
    created_at: datetime


class ExportedTier(BaseModel):
    """A tier of a template."""

    name: str
    color: str


class ExportedTile(BaseModel):
    """A tile of a template; `image_url` is null without an image or when moderation removed it."""

    text: str | None
    image_url: str | None


class ExportedTemplate(BaseModel):
    """A template of the account, deleted ones included until they are purged (`deleted_at`)."""

    id: uuid.UUID
    name: str
    visibility: TemplateVisibility
    moderation: TemplateModeration
    moderation_reason: str | None
    forks_allowed: bool
    tags: list[str]
    tiers: list[ExportedTier]
    tiles: list[ExportedTile]
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None
    deletion_reason: str | None


class ExportedRoom(BaseModel):
    """A room where the account has a seat; `is_host` is true when the account is its host."""

    code: str
    url: str
    status: RoomStatus
    is_host: bool
    template_name: str | None
    joined_at: datetime


class ExportedPlacement(BaseModel):
    """Where the account placed an item at the end of a game; `tier_name` is null when the item
    was left out."""

    item_text: str | None
    item_image_url: str | None
    tier_name: str | None


class ExportedGame(BaseModel):
    """A closed game the account played or hosted; `results_url` is null when moderation hid the
    results, `placements` is empty when the host did not play."""

    template_name: str
    started_at: datetime
    closed_at: datetime | None
    results_url: str | None
    placements: list[ExportedPlacement]


class AccountExportResponse(BaseModel):
    """A copy of the personal data of the account (right of access and portability). It never
    contains a password, a token, nor the email of another account."""

    exported_at: datetime
    account: ExportedAccount
    templates: list[ExportedTemplate]
    rooms: list[ExportedRoom]
    games: list[ExportedGame]
