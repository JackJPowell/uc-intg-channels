"""Exercise the HTTP client against a local Channels API with the upgraded aiohttp."""

import asyncio
from collections.abc import Callable
from typing import Any

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from api import ChannelsClient


def request_result(method: str, path: str, handler: Callable[..., Any], params: dict[str, Any] | None = None) -> Any:
    async def exercise() -> Any:
        app = web.Application()
        app.router.add_route(method, path, handler)
        async with TestServer(app) as server:
            assert server.port is not None
            client = ChannelsClient("127.0.0.1", server.port)
            return await client._request(method, path, params)

    return asyncio.run(exercise())


@pytest.mark.parametrize("method", ["GET", "POST", "PUT", "DELETE"])
def test_json_response_with_non_json_content_type(method: str) -> None:
    async def status(request: web.Request) -> web.Response:
        if method in {"POST", "PUT"}:
            assert await request.json() == {"value": 42}
        return web.Response(text='{"status": "playing"}', content_type="text/plain")

    assert request_result(method, "/api/status", status, {"value": 42}) == {"status": "playing"}


def test_library_list_response() -> None:
    async def shows(request: web.Request) -> web.Response:
        return web.json_response([{"id": "1", "name": "Test Show"}])

    async def exercise() -> None:
        app = web.Application()
        app.router.add_get("/api/v1/shows", shows)
        async with TestServer(app) as server:
            assert server.port is not None
            client = ChannelsClient("127.0.0.1", server.port)
            assert await client.get_shows() == [{"id": "1", "name": "Test Show"}]

    asyncio.run(exercise())


def test_connection_failure_returns_offline() -> None:
    from unittest.mock import patch

    import aiohttp

    with patch("aiohttp.ClientSession.get", side_effect=aiohttp.ClientConnectionError):
        assert asyncio.run(ChannelsClient("127.0.0.1").status()) == {"status": "offline"}


@pytest.mark.parametrize("status_code", [400, 404, 500, 503])
def test_http_failure_is_not_a_successful_playback_status(status_code: int) -> None:
    async def status(request: web.Request) -> web.Response:
        return web.json_response({"status": "playing"}, status=status_code)

    assert request_result("GET", "/api/status", status) == {"status": "error"}


@pytest.mark.parametrize("response", [None, [], {}, {"status": None}, {"status": 1}])
def test_status_rejects_invalid_response(response: Any) -> None:
    from unittest.mock import AsyncMock, patch

    with patch.object(ChannelsClient, "_request", new=AsyncMock(return_value=response)):
        with pytest.raises(ValueError, match="status string"):
            asyncio.run(ChannelsClient("127.0.0.1").status())
