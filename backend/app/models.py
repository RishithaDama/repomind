"""Imports every model, so that Base.metadata knows about all tables.

Alembic and the app factory import this module. Business code should not.
"""

from app.core.db import Base
from app.modules.github.models import Installation
from app.modules.repos.models import Repository
from app.modules.review.models import PrReview, PullRequest

__all__ = ["Base", "Installation", "PrReview", "PullRequest", "Repository"]
