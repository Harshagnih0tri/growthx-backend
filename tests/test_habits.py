def test_create_update_and_delete_a_habit(client, login):
    me = login("a@example.com")
    habit = client.post("/habits/", json={"name": "Read"}, headers=me).json()

    updated = client.put(f"/habits/{habit['id']}", json={"name": "Read 20 pages"}, headers=me)
    assert updated.json()["name"] == "Read 20 pages"

    assert client.delete(f"/habits/{habit['id']}", headers=me).status_code == 204
    assert client.get("/habits/", headers=me).json() == []


def test_users_cannot_see_or_change_each_others_habits(client, login):
    owner, stranger = login("a@example.com"), login("b@example.com")
    habit = client.post("/habits/", json={"name": "Read"}, headers=owner).json()
    url = f"/habits/{habit['id']}"

    assert client.get("/habits/", headers=stranger).json() == []
    assert client.get(url, headers=stranger).status_code == 404
    assert client.put(url, json={"name": "Hacked"}, headers=stranger).status_code == 404
    assert client.delete(url, headers=stranger).status_code == 404
