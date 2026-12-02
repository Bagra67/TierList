import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.enums import (
    ModerationTargetType,
    ReportReason,
    ReportStatus,
    RoomStatus,
    TemplateModeration,
    TemplateVisibility,
    UserRole,
)
from app.models.image import ImageStatus


class ExportedAccount(BaseModel):
    """The account itself; `google_emails` are the emails of the linked Google identities."""

    id: uuid.UUID
    email: str
    display_name: str
    role: UserRole
    has_password: bool
    email_verified_at: datetime | None
    google_emails: list[str]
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


class ExportedRoundPlacement(BaseModel):
    """Where the account placed an item during its round, in round order: `tier_name` is null when
    the account was absent, `decision_seconds` is the time from the start of the round to the first
    drop, `move_count` how many times the item was moved again during the round (null for games
    played before it was recorded)."""

    item_text: str | None
    item_image_url: str | None
    tier_name: str | None
    decision_seconds: float | None
    move_count: int | None


class ExportedGame(BaseModel):
    """A closed game the account played or hosted; `results_url` is null when moderation hid the
    results, `placements` (the final ones) and `round_placements` are empty when the host did not
    play."""

    template_name: str
    started_at: datetime
    closed_at: datetime | None
    results_url: str | None
    placements: list[ExportedPlacement]
    round_placements: list[ExportedRoundPlacement]


class ExportedImage(BaseModel):
    """An image uploaded by the account; `url` is null when moderation hid or deleted it, and
    `moderation_reason` says why."""

    url: str | None
    status: ImageStatus
    moderation_reason: str | None
    created_at: datetime


class ExportedTemplateReference(BaseModel):
    """A template of another account that the account liked or added to its favorites."""

    template_id: uuid.UUID
    template_name: str
    created_at: datetime


class ExportedReport(BaseModel):
    """A report sent by the account; `target_id` is the id of the reported content."""

    target_type: ModerationTargetType
    target_id: uuid.UUID
    reason: ReportReason
    details: str | None
    status: ReportStatus
    created_at: datetime
    closed_at: datetime | None


class ExportedBan(BaseModel):
    """A ban of the account; `ends_at` is null for a permanent ban, `lifted_at` is set when a super
    admin lifted it."""

    reason: str
    created_at: datetime
    ends_at: datetime | None
    lifted_at: datetime | None


class AccountExportResponse(BaseModel):
    """A copy of the personal data of the account (right of access and portability). It never
    contains a password, a token, nor the email of another account."""

    exported_at: datetime
    account: ExportedAccount
    templates: list[ExportedTemplate]
    rooms: list[ExportedRoom]
    games: list[ExportedGame]
    images: list[ExportedImage]
    likes: list[ExportedTemplateReference]
    favorites: list[ExportedTemplateReference]
    reports: list[ExportedReport]
    bans: list[ExportedBan]
