from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Installation, PrReview, PullRequest, Repository
from app.modules.review.models import PullRequestState, ReviewStatus
from app.modules.review.repository import ReviewRepository

NOON = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)


@pytest.fixture
async def repository_id(session: AsyncSession) -> int:
    installation = Installation(
        github_installation_id=1, account_login="octocat", account_type="User"
    )
    session.add(installation)
    await session.flush()
    repository = Repository(
        github_repo_id=1,
        installation_id=installation.id,
        full_name="octocat/playground",
        default_branch="main",
    )
    session.add(repository)
    await session.flush()
    return repository.id


async def save_pr(
    session: AsyncSession, repository_id: int, head_sha: str, at: datetime = NOON
) -> PullRequest:
    return await ReviewRepository(session).upsert_pull_request(
        repository_id=repository_id,
        number=1,
        title="Refactor average",
        author_login="octocat",
        state=PullRequestState.OPEN,
        base_sha="base",
        head_sha=head_sha,
        github_updated_at=at,
    )


async def test_newer_event_updates_the_same_row(session: AsyncSession, repository_id: int) -> None:
    first = await save_pr(session, repository_id, "aaa")
    second = await save_pr(session, repository_id, "bbb", NOON + timedelta(minutes=1))
    assert second.id == first.id
    assert second.head_sha == "bbb"


async def test_late_event_does_not_overwrite(session: AsyncSession, repository_id: int) -> None:
    await save_pr(session, repository_id, "new")
    after = await save_pr(session, repository_id, "old", NOON - timedelta(minutes=1))
    assert after.head_sha == "new"


async def test_one_review_per_commit(session: AsyncSession, repository_id: int) -> None:
    pull_request = await save_pr(session, repository_id, "aaa")
    reviews = ReviewRepository(session)

    first = await reviews.create_review(pull_request_id=pull_request.id, head_sha="aaa")
    duplicate = await reviews.create_review(pull_request_id=pull_request.id, head_sha="aaa")
    next_commit = await reviews.create_review(pull_request_id=pull_request.id, head_sha="bbb")

    assert first is not None
    assert first.status is ReviewStatus.QUEUED
    assert duplicate is None
    assert next_commit is not None


async def test_unknown_status_is_rejected(session: AsyncSession, repository_id: int) -> None:
    pull_request = await save_pr(session, repository_id, "aaa")
    with pytest.raises(IntegrityError, match="ck_pr_reviews_status"):
        await session.execute(
            text(
                "INSERT INTO pr_reviews (pull_request_id, head_sha, status) VALUES (:id, 'x', 'y')"
            ),
            {"id": pull_request.id},
        )


async def test_deleting_an_installation_removes_its_data(
    session: AsyncSession, repository_id: int
) -> None:
    pull_request = await save_pr(session, repository_id, "aaa")
    await ReviewRepository(session).create_review(pull_request_id=pull_request.id, head_sha="aaa")

    await session.execute(text("DELETE FROM installations"))

    assert await session.scalar(select(func.count()).select_from(PrReview)) == 0
