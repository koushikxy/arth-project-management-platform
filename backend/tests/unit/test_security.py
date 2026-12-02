import jwt
import pytest

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    hash_token,
    new_refresh_token,
    verify_password,
)


def test_password_hash_round_trip():
    hashed = hash_password("correct-horse-battery")
    assert hashed.startswith("$argon2id$")
    assert verify_password("correct-horse-battery", hashed)
    assert not verify_password("wrong-horse-battery", hashed)


def test_same_password_gets_different_hashes():
    assert hash_password("correct-horse-battery") != hash_password("correct-horse-battery")


def test_access_token_round_trip():
    assert decode_access_token(create_access_token(42)) == 42


def test_access_token_with_other_secret_rejected():
    token = jwt.encode(
        {"sub": "1", "iat": 0, "exp": 9999999999, "type": "access"},
        "a-different-secret-key-that-is-long-enough",
    )
    with pytest.raises(jwt.InvalidSignatureError):
        decode_access_token(token)


def test_refresh_tokens_are_random_and_hashed():
    a, b = new_refresh_token(), new_refresh_token()
    assert a != b
    assert len(hash_token(a)) == 64
    assert hash_token(a) == hash_token(a)
