from pathlib import Path

from app.auth import create_access_token, decode_access_token, hash_password, verify_password
from app.db import Database


def test_password_hashing_and_token_roundtrip():
    hashed = hash_password("SecretClient#2026")
    assert verify_password("SecretClient#2026", hashed) is True
    assert verify_password("wrong", hashed) is False

    token = create_access_token("user_abc", "client@company.com")
    decoded = decode_access_token(token)
    assert decoded is not None
    assert decoded["sub"] == "user_abc"
    assert decoded["email"] == "client@company.com"


def test_tenant_campaign_isolation(tmp_path: Path):
    db = Database(db_path=tmp_path / "tenant_test.db")
    u1 = db.create_user("u1", "a@one.com", "Alice", "One Tiles", hash_password("pass123"))
    u2 = db.create_user("u2", "b@two.com", "Bob", "Two Woods", hash_password("pass123"))

    db.create_campaign("c1", u1.id, "Alice Run", "demo", ["tiles"], ["Bengaluru"], [], 20)
    db.create_campaign("c2", u2.id, "Bob Run", "demo", ["wood"], ["Mysuru"], [], 20)

    assert [c.id for c in db.list_campaigns(user_id=u1.id)] == ["c1"]
    assert [c.id for c in db.list_campaigns(user_id=u2.id)] == ["c2"]
    assert db.get_campaign_detail("c2", user_id=u1.id) is None
    assert db.delete_campaign("c2", user_id=u1.id) is False
    assert db.delete_campaign("c2", user_id=u2.id) is True
