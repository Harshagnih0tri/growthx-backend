def test_wrong_password_is_rejected(client, login):
    login("a@example.com")
    response = client.post("/auth/login", json={"email": "a@example.com", "password": "wrong"})
    assert response.status_code == 401


def test_register_never_returns_the_password(client):
    response = client.post(
        "/auth/register", json={"name": "A", "email": "a@example.com", "password": "secret-pass-1"}
    )
    assert "password" not in response.text


def test_same_email_cannot_register_twice(client, login):
    login("a@example.com")
    response = client.post(
        "/auth/register", json={"name": "B", "email": "a@example.com", "password": "other-pass-1"}
    )
    assert response.status_code in (400, 409)


def test_fake_token_is_rejected(client):
    response = client.get("/users/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert response.status_code == 401
