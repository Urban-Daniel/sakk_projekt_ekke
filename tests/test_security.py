from app import security
from app.logging_setup import RedactFilter
import logging


def test_password_hash_roundtrip():
    h = security.hash_password("titkos-jelszo-123")
    assert "titkos" not in h
    assert security.verify_password(h, "titkos-jelszo-123")
    assert not security.verify_password(h, "rossz")
    assert not security.verify_password("nem-hash", "x")


def test_access_token_roundtrip_and_tamper():
    token = security.create_access_token(42)
    assert security.decode_access_token(token) == 42
    assert security.decode_access_token(token + "x") is None
    assert security.decode_access_token("szemét") is None


def test_refresh_token_only_hash_stored():
    raw, hashed = security.new_refresh_token()
    assert raw != hashed and security.hash_refresh_token(raw) == hashed


def test_log_redaction():
    rec = logging.LogRecord("t", logging.INFO, "", 0, "login password=hunter2 Bearer abc.def.ghi token: xyz", (), None)
    RedactFilter().filter(rec)
    msg = rec.getMessage()
    assert "hunter2" not in msg and "abc.def.ghi" not in msg and "xyz" not in msg
