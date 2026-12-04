from app.core.security import create_access_token, hash_password, verify_password
from app.core.config import Settings
import pytest

def test_password_hash_verifies_without_storing_plaintext():
    hashed = hash_password("demo-password")
    assert hashed != "demo-password"
    assert verify_password("demo-password", hashed)
    assert not verify_password("wrong-password", hashed)

def test_access_token_contains_subject_and_role():
    from jose import jwt
    from app.core.config import settings

    token = create_access_token("7", "OWNER")
    payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    assert payload["sub"] == "7"
    assert payload["role"] == "OWNER"

def test_short_jwt_secret_is_rejected():
    with pytest.raises(ValueError, match="at least 32 characters"):
        Settings(_env_file=None, jwt_secret="too-short")
