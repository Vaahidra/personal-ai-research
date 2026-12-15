import httpx


async def test_health(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["app"] == "Personal AI Research"
    assert body["version"] == "0.1.0"
    assert body["environment"]
