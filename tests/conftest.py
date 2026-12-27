import os

# Set these before importing the app, so tests can never touch the real database in .env.
os.environ["DATABASE_URL"] = os.getenv(
    "TEST_DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/growthx_test"
)
os.environ["SECRET_KEY"] = "test-secret"

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app


@pytest.fixture
def client():
    """A client with empty tables, so each test starts clean."""
    assert engine.url.database.endswith("_test"), "Refusing to wipe a database that is not a test one"
    Base.metadata.drop_all(engine)
    with TestClient(app) as test_client:  # startup creates the tables
        yield test_client


@pytest.fixture
def login(client):
    """Register a user and return the auth headers for their requests."""

    def _login(email):
        user = {"name": "Test", "email": email, "password": "secret-pass-1"}
        assert client.post("/auth/register", json=user).status_code == 201
        response = client.post("/auth/login", json={"email": email, "password": user["password"]})
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _login
