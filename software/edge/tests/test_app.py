import anyio
import httpx

from sentinel_x.app import app


async def request(method: str, path: str, json: dict[str, object] | None = None) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.request(method, path, json=json)


def get(path: str) -> httpx.Response:
    return anyio.run(request, "GET", path)


def post(path: str, json: dict[str, object] | None = None) -> httpx.Response:
    return anyio.run(request, "POST", path, json)


def test_health_endpoint() -> None:
    response = get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["version"] == "0.2.0"


def test_system_endpoint_has_virtual_can_default() -> None:
    response = get("/v1/system")
    assert response.status_code == 200
    assert response.json()["can_interface"] == "virtual"


def test_real_fire_simulation_reaches_alarm() -> None:
    response = post("/v1/simulation/real_fire")
    assert response.status_code == 200
    states = {item["state"] for item in response.json()["timeline"]}
    assert "ALARM" in states


def test_evaluate_rejects_out_of_range_evidence() -> None:
    response = post(
        "/v1/risk/evaluate",
        {"evidence": {"vision_flame": 1.2}, "controls": {}},
    )
    assert response.status_code == 422
