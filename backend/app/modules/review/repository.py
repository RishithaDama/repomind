"""Database access for pull requests and reviews. The caller owns the transaction."""

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.review.models import PrReview, PullRequest, PullRequestState


class ReviewRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def upsert_pull_request(
        self,
        *,
        repository_id: int,
        number: int,
        title: str,
        author_login: str,
        state: PullRequestState,
        base_sha: str,
        head_sha: str,
        github_updated_at: datetime,
    ) -> PullRequest:
        """Insert or update a pull request, ignoring events older than what is stored."""
        statement = insert(PullRequest).values(
            repository_id=repository_id,
            number=number,
            title=title,
            author_login=author_login,
            state=state,
            base_sha=base_sha,
            head_sha=head_sha,
            github_updated_at=github_updated_at,
        )
        new = statement.excluded
        await self.session.execute(
            statement.on_conflict_do_update(
                index_elements=[PullRequest.repository_id, PullRequest.number],
                set_={
                    "title": new.title,
                    "state": new.state,
                    "base_sha": new.base_sha,
                    "head_sha": new.head_sha,
                    "github_updated_at": new.github_updated_at,
                    "updated_at": func.now(),
                },
                where=PullRequest.github_updated_at <= new.github_updated_at,
            )
        )
        result = await self.session.execute(
            select(PullRequest)
            .where(PullRequest.repository_id == repository_id, PullRequest.number == number)
            .execution_options(populate_existing=True)
        )
        return result.scalar_one()

    async def create_review(self, *, pull_request_id: int, head_sha: str) -> PrReview | None:
        """Queue a review for this commit. Returns None if one already exists."""
        result = await self.session.execute(
            insert(PrReview)
            .values(pull_request_id=pull_request_id, head_sha=head_sha)
            .on_conflict_do_nothing(index_elements=[PrReview.pull_request_id, PrReview.head_sha])
            .returning(PrReview)
        )
        return result.scalar_one_or_none()
