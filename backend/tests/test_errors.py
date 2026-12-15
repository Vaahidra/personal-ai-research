import httpx


async def test_not_found_format(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/inconnu")
    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == "http_404"
    assert isinstance(error["message"], str)


def _app_with_test_routes():
    from fastapi import FastAPI

    from app.main import create_app

    app: FastAPI = create_app()

    @app.get("/api/_test/items/{item_id}")
    async def item(item_id: int) -> dict[str, int]:
        return {"id": item_id}

    @app.get("/api/_test/boom")
    async def boom() -> None:
        raise RuntimeError("secret-detail")

    return app


async def test_validation_error_format() -> None:
    transport = httpx.ASGITransport(app=_app_with_test_routes())
    async with httpx.AsyncClient(transport=transport, base_url="http://localhost") as c:
        response = await c.get("/api/_test/items/abc")
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert "item_id" in error["message"]


async def test_method_not_allowed_format(client: httpx.AsyncClient) -> None:
    response = await client.post("/api/health")
    assert response.status_code == 405
    assert response.json()["error"]["code"] == "http_405"


async def _get_boom() -> httpx.Response:
    transport = httpx.ASGITransport(app=_app_with_test_routes(), raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://localhost") as c:
        return await c.get("/api/_test/boom")


async def test_unhandled_error_hides_details_in_production(monkeypatch) -> None:
    from app.core.config import get_settings

    monkeypatch.setenv("APP_ENV", "production")
    get_settings.cache_clear()
    try:
        response = await _get_boom()
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()
    assert response.status_code == 500
    error = response.json()["error"]
    assert error["code"] == "internal_error"
    assert "secret-detail" not in response.text
    assert "Traceback" not in response.text


async def test_unhandled_error_format_in_development(monkeypatch) -> None:
    from app.core.config import get_settings

    monkeypatch.setenv("APP_ENV", "development")
    get_settings.cache_clear()
    try:
        response = await _get_boom()
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "Traceback" not in response.text
