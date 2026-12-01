from datetime import date, datetime, timedelta
from uuid import UUID

import jwt
import pytest
from pathlib import Path
from sqlmodel import select

from account.schemas import User, UserCreate, Group, RefreshToken, UserGroupLink
from config import settings
from conversations.schemas import Conversation, Message, MessageAttachment, MessageType
from database.bootstrap import create_admin
from documents.schemas import Document
from documents.storage import file_path
from quota.schemas import Quota, UsagePoint


def profile(username="administrator"):
    return dict(username=username, email=f"{username}@example.org", name="Test", surname="User", password="a-secure-password")


def login(client, username="administrator"):
    response = client.post("/account/login", data={"username": username, "password": "a-secure-password"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def admin_headers(client, session):
    create_admin(session, UserCreate(**profile()))
    return login(client)


def test_bootstrap_validation_and_tokens(client, session):
    response = client.post("/account/users/create", json=profile("pending"))
    assert response.status_code == 200
    user_id = response.json()["id"]
    assert response.json()["validated"] is False
    assert client.post("/account/login", data={"username": "pending", "password": "a-secure-password"}).status_code == 403
    headers = admin_headers(client, session)
    assert client.post(f"/account/users/{user_id}/validate", headers=headers).status_code == 200
    user_headers = login(client, "pending")
    assert client.get("/account/users/", headers=user_headers).status_code == 403
    assert client.get("/account/users/me", headers=user_headers).status_code == 200
    token = headers["Authorization"].split()[1]
    claims = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM], audience=settings.JWT_AUDIENCE, issuer=settings.JWT_ISSUER)
    assert claims["iss"] == "vauban-api" and claims["admin"] is True
    groups = session.exec(select(Group)).all()
    assert {group.name for group in groups} == {"user", "admin"}
    for name in ("reviewer", "editor"):
        created = client.post("/account/groups/", headers=headers, json={"name": name})
        assert created.status_code == 200, created.text
        assert created.json()["id"] > 2
    # Local provisioning also recovers an existing pending account, without duplicating it.
    create_admin(session, UserCreate(**profile("pending")))
    assert client.get("/account/users/", headers=login(client, "pending")).status_code == 200
    with pytest.raises(ValueError):
        create_admin(session, UserCreate(**{**profile("pending"), "email": "other@example.org"}))


def test_files_ownership_limits_and_delete(client, session, monkeypatch):
    headers = admin_headers(client, session)
    response = client.post("/documents/upload", headers=headers, files={"file": ("../../report.txt", b"private content", "text/plain")})
    assert response.status_code == 201, response.text
    document = response.json()
    assert document["name"] == "report.txt" and document["size"] == 15
    document_id = document["id"]
    assert client.get(f"/documents/{document_id}/download").status_code == 401
    create_admin(session, UserCreate(**profile("otheradmin")))
    other = login(client, "otheradmin")
    assert client.get(f"/documents/{document_id}/download", headers=other).status_code == 404
    assert client.delete(f"/documents/{document_id}", headers=other).status_code == 404
    downloaded = client.get(f"/documents/{document_id}/download", headers=headers)
    assert downloaded.status_code == 200 and downloaded.content == b"private content"
    assert "attachment" in downloaded.headers["content-disposition"]
    monkeypatch.setattr(settings, "MAX_UPLOAD_BYTES", 3)
    before = set(Path(settings.UPLOAD_DIR).rglob('*'))
    assert client.post("/documents/upload", headers=headers, files={"file": ("big", b"1234")}).status_code == 413
    assert set(Path(settings.UPLOAD_DIR).rglob('*')) == before
    assert client.delete(f"/documents/{document_id}", headers=headers).status_code == 200
    assert client.get(f"/documents/{document_id}/download", headers=headers).status_code == 404
    assert not session.exec(select(Document)).all()


def test_user_delete_cascades_and_removes_files(client, session):
    headers = admin_headers(client, session)
    victim = create_admin(session, UserCreate(**profile("victim")))
    victim_id = victim.id
    victim_headers = login(client, "victim")
    response = client.post("/documents/upload", headers=victim_headers, files={"file": ("file.txt", b"hello")})
    document_id = UUID(response.json()["id"])
    path = file_path(victim_id, document_id)
    conversation = Conversation(user_id=victim_id)
    session.add(conversation)
    session.commit()
    message = Message(conversation_id=conversation.id, type=MessageType.sent, content="hello")
    session.add(message)
    session.commit()
    session.add(MessageAttachment(message_id=message.id, document_id=document_id))
    session.add(Quota(user_id=victim_id, reset_date=date.today()))
    session.add(UsagePoint(user_id=victim_id, date=date.today()))
    session.commit()
    assert client.delete(f"/account/users/{victim_id}", headers=headers).status_code == 200
    session.expire_all()
    for model in (Document, Conversation, Message, MessageAttachment, Quota, UsagePoint):
        assert not session.exec(select(model)).all(), model
    assert not session.exec(select(RefreshToken).where(RefreshToken.user_id == victim_id)).all()
    assert not session.exec(select(UserGroupLink).where(UserGroupLink.user_id == victim_id)).all()
    assert not path.exists()
    assert client.get("/account/users/me", headers=victim_headers).status_code == 401


def test_foreign_keys_enforced(client, session):
    from sqlalchemy.exc import IntegrityError
    from uuid import uuid4
    session.add(RefreshToken(user_id=uuid4(), token_hash="invalid-owner", expires_at=datetime.now() + timedelta(days=1)))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_refresh_rotation_logout_and_password_change(client, session):
    create_admin(session, UserCreate(**profile()))
    result = client.post("/account/login", data={"username": "administrator", "password": "a-secure-password"}).json()
    rotated = client.post("/account/token/refresh", json={"refresh_token": result["refresh_token"]})
    assert rotated.status_code == 200
    assert client.post("/account/token/refresh", json={"refresh_token": result["refresh_token"]}).status_code == 401
    pair = rotated.json()
    headers = {"Authorization": f"Bearer {pair['access_token']}"}
    assert client.post("/account/logout", headers=headers, json={"refresh_token": pair["refresh_token"]}).status_code == 200
    assert client.post("/account/token/refresh", json={"refresh_token": pair["refresh_token"]}).status_code == 401
    assert client.post("/account/change-password", headers=headers, json={"current_password": "a-secure-password", "new_password": "a-different-password"}).status_code == 200
    assert client.post("/account/login", data={"username": "administrator", "password": "a-secure-password"}).status_code == 401
    assert client.post("/account/login", data={"username": "administrator", "password": "a-different-password"}).status_code == 200


def test_conversation_stream_attachments_and_quota(client, session):
    headers = admin_headers(client, session)
    uploaded = client.post("/documents/upload", headers=headers, files={"file": ("question.txt", b"hello")}).json()
    conversation = client.post("/conversations/", headers=headers, json={}).json()
    conversation_id = conversation["id"]
    assert client.patch("/admin/quotas", headers=headers, json={"limit": 1}).status_code == 200
    result = client.post(f"/conversations/{conversation_id}/messages/stream", headers=headers, json={"content": "Une recherche", "attachments_ids": [uploaded["id"]]})
    assert result.status_code == 200
    assert "event: rapport" in result.text and "event: erreur" not in result.text
    messages = client.get(f"/conversations/{conversation_id}", headers=headers).json()["messages"]
    assert len(messages) == 2 and messages[0]["attachments"][0]["id"] == uploaded["id"]
    assert client.get("/account/quota", headers=headers).json()["utilisation"] == 1
    assert client.post(f"/conversations/{conversation_id}/messages", headers=headers, json={"content": "Encore"}).status_code == 429
    assert client.delete(f"/conversations/{conversation_id}", headers=headers).status_code == 200
    session.expire_all()
    assert not session.exec(select(Message)).all()
    assert not session.exec(select(MessageAttachment)).all()


def test_existing_metadata_contract(client, session):
    headers = admin_headers(client, session)
    response = client.post("/documents/", headers=headers, json={"name": "Existing report", "size": 123, "icon": "report"})
    assert response.status_code == 201, response.text
    document = response.json()
    assert document["name"] == "Existing report"
    assert document["size"] == 123 and document["icon"] == "report"
    document_id = document["id"]
    assert client.get(f"/documents/{document_id}", headers=headers).status_code == 200
    assert any(item["id"] == document_id for item in client.get("/documents/", headers=headers).json())
    assert client.get(f"/documents/{document_id}/download", headers=headers).status_code == 404
    assert client.delete(f"/documents/{document_id}", headers=headers).status_code == 200


def test_disabled_user_login_and_self_disable(client, session):
    admin = create_admin(session, UserCreate(**profile("admin_one")))
    headers = login(client, "admin_one")
    target = create_admin(session, UserCreate(**profile("target_user")))
    target_tokens = client.post(
        "/account/login",
        data={"username": "target_user", "password": "a-secure-password"},
    ).json()

    # An admin cannot disable their own account
    assert client.patch(f"/account/users/{admin.id}", headers=headers, json={"disabled": True}).status_code == 400

    # Disabling another user revokes their refresh tokens and blocks login
    assert client.patch(f"/account/users/{target.id}", headers=headers, json={"disabled": True}).status_code == 200
    assert client.post(
        "/account/login",
        data={"username": "target_user", "password": "a-secure-password"},
    ).status_code == 403
    assert client.post(
        "/account/token/refresh",
        json={"refresh_token": target_tokens["refresh_token"]},
    ).status_code == 401
