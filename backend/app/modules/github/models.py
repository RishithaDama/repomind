from enum import StrEnum

from sqlalchemy import BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, RecordMixin, text_enum


class InstallationStatus(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    DELETED = "deleted"


class Installation(RecordMixin, Base):
    """A GitHub account that installed RepoMind. This is the tenant."""

    __tablename__ = "installations"

    github_installation_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    account_login: Mapped[str] = mapped_column(String(255))
    account_type: Mapped[str] = mapped_column(String(32))
    status: Mapped[InstallationStatus] = mapped_column(
        text_enum(InstallationStatus, "status"), server_default=InstallationStatus.ACTIVE.value
    )
