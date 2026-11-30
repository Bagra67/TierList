import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.oauth_account import OAuthAccount
from app.models.user import User


def get_user_by_oauth_account(
    session: Session, provider: str, provider_subject: str
) -> User | None:
    statement = (
        select(User)
        .join(OAuthAccount, OAuthAccount.user_id == User.id)
        .where(OAuthAccount.provider == provider, OAuthAccount.provider_subject == provider_subject)
    )
    return session.scalars(statement).one_or_none()


def list_oauth_account_emails(session: Session, user_id: uuid.UUID, provider: str) -> list[str]:
    statement = (
        select(OAuthAccount.email)
        .where(OAuthAccount.user_id == user_id, OAuthAccount.provider == provider)
        .order_by(OAuthAccount.created_at, OAuthAccount.id)
    )
    return list(session.scalars(statement).all())


def add_oauth_account(session: Session, oauth_account: OAuthAccount) -> None:
    session.add(oauth_account)
    session.flush()
