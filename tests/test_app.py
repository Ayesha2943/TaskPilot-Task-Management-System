def add(client, **data):
    return client.post("/api/tasks", json={"title": "Write report", **data})


def test_api_needs_login(client):
    assert client.get("/api/tasks").status_code == 401


def test_crud(user):
    task_id = add(user).get_json()["id"]
    updated = user.patch(f"/api/tasks/{task_id}", json={"done": True}).get_json()
    assert updated["done"] is True
    assert user.get("/api/stats").get_json()["completion"] == 100
    assert user.delete(f"/api/tasks/{task_id}").status_code == 204
    assert user.get("/api/tasks").get_json() == []


def test_search_filter_and_order(user):
    add(user, title="Read book", priority="Low")
    add(user, title="Fix bug", priority="High")
    titles = [t["title"] for t in user.get("/api/tasks").get_json()]
    assert titles == ["Fix bug", "Read book"]
    assert len(user.get("/api/tasks?search=BOOK").get_json()) == 1
    assert len(user.get("/api/tasks?priority=High").get_json()) == 1


def test_users_cannot_touch_each_others_tasks(app, user):
    task_id = add(user).get_json()["id"]
    other = app.test_client()
    other.post("/api/register", json={"username": "ravi", "password": "password123"})
    assert other.get("/api/tasks").get_json() == []
    assert other.patch(f"/api/tasks/{task_id}", json={"done": True}).status_code == 404
    assert other.delete(f"/api/tasks/{task_id}").status_code == 404


def test_invalid_requests_return_400(user):
    assert add(user, priority=["High"]).status_code == 400
    assert add(user, deadline=5).status_code == 400
    assert user.post("/api/tasks", data="title=x").status_code == 400
    assert user.post("/api/register", json={"username": "asha", "password": "password123"}).status_code == 400


def test_web_pages(client):
    assert client.get("/").status_code == 302
    client.post("/register", data={"username": "meena", "password": "password123"})
    client.post("/tasks", data={"title": "Study DSA", "priority": "High", "deadline": ""})
    assert b"Study DSA" in client.get("/").data
    assert client.get("/tasks/1/edit").status_code == 200
    client.post("/tasks/1/toggle")
    assert b"Reopen" in client.get("/").data
    client.post("/tasks/1/delete")
    assert b"No tasks to show" in client.get("/").data


def test_form_without_token_is_blocked(app):
    app.config["TESTING"] = False
    response = app.test_client().post("/register", data={"username": "abc", "password": "password123"})
    assert response.status_code == 400
