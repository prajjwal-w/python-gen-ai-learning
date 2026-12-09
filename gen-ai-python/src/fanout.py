import asyncio
from typing import Any

import httpx

async def fetch_quotes(
        client: httpx.AsyncClient,
        requests: list[tuple[str, str]],
        max_in_flight: int = 10,
        timeout: float = 1.5,
        retries: int = 2,
        backoff: float = 0.1,
) -> dict[tuple[str, str], Any | Exception]:

    if max_in_flight < 1:
        raise ValueError("max_in_flight must be at least 1")
    if timeout <= 0:
        raise ValueError("timeout must be positive")
    if retries < 0 or backoff < 0:
        raise ValueError("retries and backoff cannot be negative")

    semaphore = asyncio.Semaphore(max_in_flight)

    async def fetch_one(symbol:str, exchange: str):
        last_error = None

        for attempt in range(retries + 1):
            try:
                async with semaphore:
                    async with asyncio.timeout(timeout):
                        response = await client.get(f"/market/quotes/{symbol}", params={"exchange": exchange},)
                        response.raise_for_status()
                        return response.json()

            except asyncio.CancelledError:
                raise

            except (TimeoutError, httpx.TimeoutException, httpx.TransportError) as exc:
                last_error = exc

            except httpx.HTTPStatusError as exc:
                if exc.response.status_code < 500:
                    return exc
                last_error = exc

            except Exception as exc:
                return exc

            if attempt < retries:
                await asyncio.sleep(backoff * (2 ** attempt))

        return last_error

    tasks = [
        asyncio.create_task(fetch_one(symbol, exchange))
        for symbol, exchange in requests
    ]

    try:
        results = await asyncio.gather(*tasks)
    except BaseException:
        for task in tasks:
            if not task.done():
                task.cancel()

        await asyncio.gather(*tasks, return_exceptions=True)
        raise

    return dict(zip(requests, results))