from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import BigInteger, ForeignKey, Index, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, RecordMixin, text_enum


class PullRequestState(StrEnum):
    OPEN = "open"
    CLOSED = "closed"
    MERGED = "merged"


class ReviewStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    PUBLISHED = "published"
    SKIPPED = "skipped"
    SUPERSEDED = "superseded"
    FAILED = "failed"


class PullRequest(RecordMixin, Base):
    __tablename__ = "pull_requests"
    __table_args__ = (UniqueConstraint("repository_id", "number"),)

    repository_id: Mapped[int] = mapped_column(ForeignKey("repositories.id", ondelete="CASCADE"))
    number: Mapped[int]
    title: Mapped[str] = mapped_column(Text)
    author_login: Mapped[str] = mapped_column(String(255))
    state: Mapped[PullRequestState] = mapped_column(text_enum(PullRequestState, "state"))
    base_sha: Mapped[str] = mapped_column(String(64))
    head_sha: Mapped[str] = mapped_column(String(64))
    # GitHub's own timestamp: tells a late webhook apart from a new one.
    github_updated_at: Mapped[datetime]


class PrReview(RecordMixin, Base):
    """One review of one head commit of a pull request."""

    __tablename__ = "pr_reviews"
    __table_args__ = (
        UniqueConstraint("pull_request_id", "head_sha"),
        Index(
            "ix_pr_reviews_unfinished",
            "status",
            postgresql_where="status IN ('queued', 'running')",
        ),
    )

    pull_request_id: Mapped[int] = mapped_column(ForeignKey("pull_requests.id", ondelete="CASCADE"))
    head_sha: Mapped[str] = mapped_column(String(64))
    status: Mapped[ReviewStatus] = mapped_column(
        text_enum(ReviewStatus, "status"), server_default=ReviewStatus.QUEUED.value
    )
    github_review_id: Mapped[int | None] = mapped_column(BigInteger)
    error: Mapped[str | None] = mapped_column(Text)
    latency_ms: Mapped[int | None]
    cost_usd: Mapped[Decimal | None] = mapped_column(Numeric(10, 6))
