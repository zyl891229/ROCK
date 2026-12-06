import sys

import httpx
import pytest

from rock.rocklet import server


@pytest.mark.asyncio
async def test_execute_returns_command_result_after_default_http_deadline(monkeypatch):
    monkeypatch.setattr(server, "REQUEST_TIMEOUT_SECONDS", 0.05)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=server.app, raise_app_exceptions=False),
        base_url="http://rocklet",
    ) as client:
        response = await client.post(
            "/execute",
            json={
                "sandbox_id": "test-sandbox",
                "command": [
                    sys.executable,
                    "-c",
                    "import time; time.sleep(0.2); print('finished'); raise SystemExit(7)",
                ],
                "timeout": 3,
            },
        )

    assert response.status_code == 200
    assert response.json()["exit_code"] == 7
    assert response.json()["stdout"] == "finished\n"


@pytest.mark.asyncio
async def test_execute_still_enforces_the_command_timeout(monkeypatch):
    monkeypatch.setattr(server, "REQUEST_TIMEOUT_SECONDS", 0.05)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=server.app, raise_app_exceptions=False),
        base_url="http://rocklet",
    ) as client:
        response = await client.post(
            "/execute",
            json={
                "sandbox_id": "test-sandbox",
                "command": [sys.executable, "-c", "import time; time.sleep(1)"],
                "timeout": 0.15,
            },
        )

    assert response.status_code == 511
    assert response.json()["rockletexception"]["class_path"].endswith(".CommandTimeoutError")


@pytest.mark.asyncio
async def test_other_routes_keep_default_http_deadline(monkeypatch):
    monkeypatch.setattr(server, "REQUEST_TIMEOUT_SECONDS", 0)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://rocklet") as client:
        response = await client.get("/")

    assert response.status_code == 504
