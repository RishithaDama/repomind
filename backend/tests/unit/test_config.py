import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_missing_settings_fail_fast(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "DATABASE_URL",
        "GITHUB_APP_ID",
        "GITHUB_APP_PRIVATE_KEY_PATH",
        "GITHUB_WEBHOOK_SECRET",
    ):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None)
    assert error.value.error_count() == 4


def test_secret_is_hidden_when_printed(settings: Settings) -> None:
    assert "x" * 32 not in repr(settings)
