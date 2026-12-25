from fastapi.testclient import TestClient


class TestHealth:
    def test_returns_ok(self, client: TestClient) -> None:
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok", "service": "ai-login"}
