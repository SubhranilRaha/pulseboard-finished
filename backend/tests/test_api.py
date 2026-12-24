from app.config import settings

EXAMPLE = {"name": "Example", "url": "https://example.com/"}


def test_health_checks_the_database(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_version_shows_a_short_commit_sha(client, monkeypatch):
    monkeypatch.setattr(settings, "app_version", "1.2.3")
    monkeypatch.setattr(settings, "app_env", "staging")
    monkeypatch.setattr(settings, "git_sha", "0123456789abcdef0123456789abcdef01234567")

    assert client.get("/api/version").json() == {
        "version": "1.2.3",
        "git_sha": "0123456",
        "environment": "staging",
    }


def test_new_monitor_is_listed_as_pending(client):
    created = client.post("/api/monitors", json=EXAMPLE)
    assert created.status_code == 201

    [monitor] = client.get("/api/monitors").json()
    assert monitor["name"] == "Example"
    assert monitor["url"] == "https://example.com/"
    assert monitor["status"] == "PENDING"
    assert monitor["uptime_24h"] is None
    assert monitor["recent_checks"] == []


def test_invalid_monitors_are_rejected(client):
    for bad in ({"url": "ftp://example.com"}, {"url": "not a url"}, {"name": "   "}):
        assert client.post("/api/monitors", json=EXAMPLE | bad).status_code == 422

    assert client.get("/api/monitors").json() == []


def test_delete_removes_the_monitor_and_its_checks(client, fake_website):
    monitor_id = client.post("/api/monitors", json=EXAMPLE).json()["id"]
    client.post(f"/api/monitors/{monitor_id}/check")

    assert client.delete(f"/api/monitors/{monitor_id}").status_code == 204

    assert client.get("/api/monitors").json() == []
    assert client.get(f"/api/monitors/{monitor_id}/checks").status_code == 404
    assert client.delete(f"/api/monitors/{monitor_id}").status_code == 404


def test_check_now_updates_the_dashboard(client, fake_website):
    monitor_id = client.post("/api/monitors", json=EXAMPLE).json()["id"]

    for status_code in (200, 503):
        fake_website.status_code = status_code
        assert client.post(f"/api/monitors/{monitor_id}/check").status_code == 200

    [monitor] = client.get("/api/monitors").json()
    assert monitor["status"] == "DOWN"
    assert monitor["uptime_24h"] == 50.0
    assert [check["is_up"] for check in monitor["recent_checks"]] == [True, False]

    history = client.get(f"/api/monitors/{monitor_id}/checks").json()
    assert [check["status_code"] for check in history] == [503, 200]  # newest first
