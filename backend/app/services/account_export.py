import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.constants.auth import GOOGLE_PROVIDER
from app.core.config import Settings
from app.exceptions.auth import AccountExportTooSoonError
from app.models.account_ban import AccountBan
from app.models.game import Game
from app.models.image import Image
from app.models.participant import Participant
from app.models.report import Report
from app.models.template import Template
from app.models.template_favorite import TemplateFavorite
from app.models.template_like import TemplateLike
from app.models.user import User
from app.repositories import account_bans as account_ban_repository
from app.repositories import games as game_repository
from app.repositories import images as image_repository
from app.repositories import oauth_accounts as oauth_account_repository
from app.repositories import reports as report_repository
from app.repositories import rooms as room_repository
from app.repositories import template_favorites as template_favorite_repository
from app.repositories import template_likes as template_like_repository
from app.repositories import templates as template_repository

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AccountExport:
    exported_at: datetime
    user: User
    google_emails: list[str]
    templates: list[Template]
    seats: list[Participant]
    games: list[Game]
    images: list[Image]
    likes: list[tuple[TemplateLike, str]]
    favorites: list[tuple[TemplateFavorite, str]]
    reports: list[Report]
    bans: list[AccountBan]


class AccountExportService:
    def __init__(self, session: Session, settings: Settings) -> None:
        self._session = session
        self._settings = settings

    def export(self, user: User) -> AccountExport:
        exported_at: datetime = self._record_export(user)
        return AccountExport(
            exported_at=exported_at,
            user=user,
            google_emails=oauth_account_repository.list_oauth_account_emails(
                self._session, user.id, GOOGLE_PROVIDER
            ),
            templates=template_repository.list_all_owned_templates_with_content(
                self._session, user.id
            ),
            seats=room_repository.list_seats_of_user_with_room(self._session, user.id),
            games=game_repository.list_closed_games_of_user_with_own_placements(
                self._session, user.id
            ),
            images=image_repository.list_images_of_owner(self._session, user.id),
            likes=template_like_repository.list_likes_of_user_with_template_name(
                self._session, user.id
            ),
            favorites=template_favorite_repository.list_favorites_of_user_with_template_name(
                self._session, user.id
            ),
            reports=report_repository.list_reports_of_reporter(self._session, user.id),
            bans=account_ban_repository.list_bans_of_user(self._session, user.id),
        )

    def _record_export(self, user: User) -> datetime:
        self._session.refresh(user, with_for_update=True)
        now: datetime = datetime.now(UTC)
        exported_at: datetime | None = user.data_exported_at
        if exported_at is not None:
            retry_at: datetime = exported_at + timedelta(
                seconds=self._settings.account_export_cooldown_seconds
            )
            if now < retry_at:
                raise AccountExportTooSoonError(retry_at)
        user.data_exported_at = now
        self._session.commit()
        logger.info("Données du compte exportées : user_id=%s", user.id)
        return now
