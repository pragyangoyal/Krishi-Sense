from fastapi.testclient import TestClient

from backend import main


def test_compiled_dashboard_preserves_api_routing(monkeypatch, tmp_path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("// test")
    (tmp_path / "index.html").write_text("<title>Farm</title>")
    monkeypatch.setattr(main, "DIST", tmp_path)
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    with TestClient(main.create_app()) as client:
        assert client.get("/").text == "<title>Farm</title>"
        assert client.get("/assets/app.js").status_code == 200
        assert (
            client.post("/api/auth/login/", json={}, follow_redirects=False).status_code
            == 307
        )
        assert client.get("/api/missing").status_code == 404
