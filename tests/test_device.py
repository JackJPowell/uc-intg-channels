"""Exercise the Channels hooks through the installed framework lifecycle."""

import asyncio
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from ucapi import media_player
from ucapi_framework import DeviceEvents

from const import DeviceConfig
from device import Device


def make_device() -> Device:
    return Device(DeviceConfig("channels", "Channels", "127.0.0.1"))


def test_concurrent_connect_waits_for_readiness_and_stops_poll_request() -> None:
    async def exercise() -> None:
        device = make_device()
        initializing = asyncio.Event()
        ready = asyncio.Event()
        polling = asyncio.Event()
        closed = asyncio.Event()
        connected: list[media_player.States | str | None] = []
        device.events.on(
            DeviceEvents.CONNECTED,
            lambda _: connected.append(device.get_media_player_attributes().STATE),
        )

        async def status() -> dict[str, Any]:
            if not initializing.is_set():
                initializing.set()
                await ready.wait()
                return {"status": "playing", "playback_time": 42}
            polling.set()
            try:
                return await asyncio.Future[dict[str, Any]]()
            finally:
                closed.set()

        with patch.object(device._client, "status", side_effect=status) as request:
            first = asyncio.create_task(device.connect())
            await initializing.wait()
            second = asyncio.create_task(device.connect())
            assert not device.is_connected
            assert not connected
            ready.set()
            assert await asyncio.gather(first, second) == [True, True]
            await polling.wait()
            assert connected == [media_player.States.PLAYING]
            assert device.get_media_player_attributes().MEDIA_POSITION == 42
            assert device.is_connected
            assert await device.connect()
            assert request.call_count == 2  # One initialization and one poll.
            await device.disconnect()
            assert closed.is_set()
            assert not device.is_connected
            assert device.get_media_player_attributes().STATE == media_player.States.UNAVAILABLE
            await device.disconnect()

    asyncio.run(asyncio.wait_for(exercise(), 2))


@pytest.mark.parametrize("status", ["offline", "error"])
def test_failed_startup_does_not_publish_readiness_and_can_reconnect(status: str) -> None:
    async def exercise() -> None:
        device = make_device()
        connected = []
        errors = []
        device.events.on(DeviceEvents.CONNECTED, lambda *args: connected.append(args))
        device.events.on(DeviceEvents.ERROR, lambda *args: errors.append(args))
        with patch.object(device._client, "status", new=AsyncMock(return_value={"status": status})):
            assert not await device.connect()
        assert not connected
        assert len(errors) == 1
        assert not device.is_connected
        with patch.object(device._client, "status", new=AsyncMock(return_value={"status": "stopped"})):
            assert await device.connect()
            assert device.is_connected  # Playback OFF is still a healthy API.
            await device.shutdown()
        assert len(connected) == 1
        assert not device.is_connected

    asyncio.run(asyncio.wait_for(exercise(), 2))


@pytest.mark.parametrize("disconnect", [False, True])
def test_interrupted_startup_propagates_cancellation_and_can_reconnect(disconnect: bool) -> None:
    async def exercise() -> None:
        device = make_device()
        entered = asyncio.Event()
        closed = asyncio.Event()

        async def status() -> dict[str, Any]:
            entered.set()
            try:
                return await asyncio.Future[dict[str, Any]]()
            finally:
                closed.set()

        with patch.object(device._client, "status", side_effect=status):
            startup = asyncio.create_task(device.connect())
            await entered.wait()
            if disconnect:
                await device.disconnect()
            else:
                startup.cancel()
            with pytest.raises(asyncio.CancelledError):
                await startup
        assert closed.is_set()
        assert not device.is_connected
        with patch.object(device._client, "status", new=AsyncMock(return_value={"status": "paused"})):
            assert await device.connect()
            await device.disconnect()

    asyncio.run(asyncio.wait_for(exercise(), 2))


def test_polling_health_recovers_without_starting_another_worker() -> None:
    async def exercise() -> None:
        device = make_device()
        device._poll_interval = 0
        requests: asyncio.Queue[asyncio.Future[dict[str, Any]]] = asyncio.Queue()
        updates: asyncio.Queue[media_player.States | str | None] = asyncio.Queue()
        device.events.on(DeviceEvents.UPDATE, lambda: updates.put_nowait(device.get_media_player_attributes().STATE))

        async def status() -> dict[str, Any]:
            response: asyncio.Future[dict[str, Any]] = asyncio.get_running_loop().create_future()
            requests.put_nowait(response)
            return await response

        with patch.object(device._client, "status", side_effect=status) as request:
            startup = asyncio.create_task(device.connect())
            (await requests.get()).set_result({"status": "playing"})
            assert await startup
            assert await updates.get() == media_player.States.PLAYING
            worker = device._poll_task
            (await requests.get()).set_result({"status": "offline"})
            assert await updates.get() == media_player.States.UNAVAILABLE
            assert not device.is_connected
            (await requests.get()).set_exception(ValueError("Invalid JSON"))
            assert await updates.get() == media_player.States.UNAVAILABLE
            (await requests.get()).set_result({"status": "stopped"})
            assert await updates.get() == media_player.States.OFF
            assert device.is_connected
            assert device._poll_task is worker
            await requests.get()
            assert request.call_count == 5
            await device.disconnect()

    asyncio.run(asyncio.wait_for(exercise(), 2))
