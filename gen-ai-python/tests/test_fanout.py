
import asyncio

import httpx
import pytest

from fanout import fetch_quotes


@pytest.mark.asyncio
async def test_max_concurrency():
    in_flight = 0
    peak = 0

    async def handler(request):
        nonlocal in_flight, peak

        in_flight += 1
        peak = max(peak, in_flight)

        try:
            await asyncio.sleep(0.02)
            return httpx.Response(200, json={"ok": True})
        finally:
            in_flight -= 1

    requests = [(f"SYM{i}", "NSE") for i in range(50)]

    async with httpx.AsyncClient(
        base_url="http://test",
        transport=httpx.MockTransport(handler),
    ) as client:
        results = await fetch_quotes(client, requests)

    assert len(results) == 50
    assert peak <= 10
    assert in_flight == 0


@pytest.mark.asyncio
async def test_timeout():
    async def handler(request):
        if request.url.path.endswith("/SLOW"):
            await asyncio.sleep(0.2)

        return httpx.Response(200, json={"ok": True})

    requests = [("SLOW", "NSE"), ("FAST", "NSE")]

    async with httpx.AsyncClient(
        base_url="http://test",
        transport=httpx.MockTransport(handler),
    ) as client:
        results = await fetch_quotes(
            client,
            requests,
            max_in_flight=2,
            timeout=0.03,
            retries=0,
        )

    assert isinstance(results[("SLOW", "NSE")], TimeoutError)
    assert results[("FAST", "NSE")] == {"ok": True}


@pytest.mark.asyncio
async def test_cancellation():
    started = 0
    cancelled = 0

    async def handler(request):
        nonlocal started, cancelled
        started += 1

        try:
            await asyncio.sleep(10)
            return httpx.Response(200, json={"ok": True})
        except asyncio.CancelledError:
            cancelled += 1
            raise

    async with httpx.AsyncClient(
        base_url="http://test",
        transport=httpx.MockTransport(handler),
    ) as client:
        batch = asyncio.create_task(
            fetch_quotes(
                client,
                [(f"SYM{i}", "NSE") for i in range(30)],
            )
        )

        while started < 10:
            await asyncio.sleep(0)

        batch.cancel()

        with pytest.raises(asyncio.CancelledError):
            await batch

    assert cancelled == 10
