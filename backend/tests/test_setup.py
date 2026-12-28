import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from unittest.mock import MagicMock

from app import main
from app.database import database_url

client = TestClient(main.app)


def test_health():
    assert client.get("/api/health").json()["status"] == "ok"


def test_missing_credentials(monkeypatch):
    monkeypatch.setattr(main, "engine", None)
    assert client.get("/api/ready").status_code == 503
    with pytest.raises(ValueError):
        database_url({})


def test_no_leak(monkeypatch):
    engine = MagicMock()
    engine.connect.side_effect = OperationalError("private", {}, Exception())
    monkeypatch.setattr(main, "engine", engine)
    result = client.get("/api/ready")
    assert result.status_code == 503
    assert "private" not in result.text


@pytest.mark.parametrize("revision,code", [("0004", 200), ("old", 503)])
def test_revision(monkeypatch, revision, code):
    engine = MagicMock()
    engine.connect.return_value.__enter__.return_value.scalar.return_value = revision
    monkeypatch.setattr(main, "engine", engine)
    assert client.get("/api/ready").status_code == code
