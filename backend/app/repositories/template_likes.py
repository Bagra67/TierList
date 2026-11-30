import uuid

from sqlalchemy import Select, delete, exists, func, select
from sqlalchemy.dialects.postgresql import Insert, insert
from sqlalchemy.orm import Session

from app.models.template import Template
from app.models.template_like import TemplateLike


def add_like(session: Session, template_id: uuid.UUID, user_id: uuid.UUID) -> None:
    statement: Insert = (
        insert(TemplateLike)
        .values(template_id=template_id, user_id=user_id)
        .on_conflict_do_nothing(index_elements=[TemplateLike.template_id, TemplateLike.user_id])
    )
    session.execute(statement)


def remove_like(session: Session, template_id: uuid.UUID, user_id: uuid.UUID) -> None:
    session.execute(
        delete(TemplateLike).where(
            TemplateLike.template_id == template_id, TemplateLike.user_id == user_id
        )
    )


def count_likes(session: Session, template_id: uuid.UUID) -> int:
    statement: Select[int] = select(func.count()).where(TemplateLike.template_id == template_id)
    return session.scalar(statement) or 0


def has_liked(session: Session, template_id: uuid.UUID, user_id: uuid.UUID) -> bool:
    statement: Select[bool] = select(
        exists().where(TemplateLike.template_id == template_id, TemplateLike.user_id == user_id)
    )
    return bool(session.scalar(statement))


def count_likes_of_templates(
    session: Session, template_ids: list[uuid.UUID]
) -> dict[uuid.UUID, int]:
    statement: Select[uuid.UUID, int] = (
        select(TemplateLike.template_id, func.count())
        .where(TemplateLike.template_id.in_(template_ids))
        .group_by(TemplateLike.template_id)
    )
    return {template_id: count for template_id, count in session.execute(statement)}


def list_liked_template_ids(
    session: Session, user_id: uuid.UUID, template_ids: list[uuid.UUID]
) -> set[uuid.UUID]:
    statement: Select[uuid.UUID] = select(TemplateLike.template_id).where(
        TemplateLike.user_id == user_id, TemplateLike.template_id.in_(template_ids)
    )
    return set(session.scalars(statement))


def list_likes_of_user_with_template_name(
    session: Session, user_id: uuid.UUID
) -> list[tuple[TemplateLike, str]]:
    statement: Select[TemplateLike, str] = (
        select(TemplateLike, Template.name)
        .join(Template, Template.id == TemplateLike.template_id)
        .where(TemplateLike.user_id == user_id)
        .order_by(TemplateLike.created_at, TemplateLike.template_id)
    )
    return [(like, template_name) for like, template_name in session.execute(statement)]
