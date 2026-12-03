import pytest
from pydantic import ValidationError

from app.core.config import DEV_SECRET, Settings

STRONG = "0f9a1c4e7b2d8a6f3e5c9b1d7a4f2e8c6b3d9a1f"


def make(**values):
    return Settings(_env_file=None, **values)


def test_development_allows_defaults():
    assert make(environment="development").secret_key == DEV_SECRET


@pytest.mark.parametrize(
    "secret",
    [DEV_SECRET, "short", "local-docker-secret-change-me-before-any-real-use"],
)
def test_production_refuses_weak_secrets(secret):
    with pytest.raises(ValidationError):
        make(environment="production", secret_key=secret, cookie_secure=True)


def test_production_needs_secure_cookies():
    with pytest.raises(ValidationError):
        make(environment="production", secret_key=STRONG, cookie_secure=False)


def test_production_with_strong_settings():
    settings = make(environment="production", secret_key=STRONG, cookie_secure=True)
    assert settings.cookie_secure is True


def test_only_hmac_algorithms():
    with pytest.raises(ValidationError):
        make(jwt_algorithm="none")


def test_cors_origins_are_split_and_trimmed():
    assert make(cors_allowed_origins=" http://a.test , http://b.test ,").cors_origins == [
        "http://a.test",
        "http://b.test",
    ]
