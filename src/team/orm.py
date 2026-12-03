import uuid
from typing import TYPE_CHECKING

from sqlalchemy import UUID, CheckConstraint, ForeignKey, String
from sqlalchemy.ext.associationproxy import AssociationProxy, association_proxy
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base, created_at, updated_at, uuidpk

if TYPE_CHECKING:
    from app.orm import App
    from auth.orm import User


class Team(Base):
    __tablename__ = "teams"

    id: Mapped[uuidpk]
    name: Mapped[str] = mapped_column(
        String(100),
        CheckConstraint("char_length(name) >= 1", name="ck_teams_name_min_length"),
        nullable=False,
    )
    created_at: Mapped[created_at]
    updated_at: Mapped[updated_at]

    app_id: Mapped[UUID] = mapped_column(ForeignKey("apps.id", ondelete="CASCADE"))
    creator_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE")
    )

    app: Mapped["App"] = relationship("App", back_populates="teams")
    members: Mapped[list["Member"]] = relationship(
        "Member",
        back_populates="team",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    users: AssociationProxy[list["User"]] = association_proxy(
        "members",
        "user",
        creator=lambda user: Member(user=user),  # type: ignore[bad-argument-type]
    )


class Member(Base):
    __tablename__ = "members"

    created_at: Mapped[created_at]

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    team_id: Mapped[uuidpk] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("teams.id", ondelete="CASCADE"),
        primary_key=True,
    )

    user: Mapped["User"] = relationship("User", back_populates="members")
    team: Mapped["Team"] = relationship("Team", back_populates="members")
