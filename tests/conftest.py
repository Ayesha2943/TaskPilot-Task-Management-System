import pytest

from taskpilot import create_app


@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "DATABASE": str(tmp_path / "test.db")})


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def user(client):
    """A client that is already logged in."""
    client.post("/api/register", json={"username": "asha", "password": "password123"})
    return client
