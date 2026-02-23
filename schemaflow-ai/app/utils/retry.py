import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")


async def retry_async(
    func: Callable[[], Awaitable[T]],
    attempts: int,
    delay_seconds: float = 1.0,
    allowed_exceptions: tuple[type[Exception], ...] = (Exception,),
) -> T:
    last_exception: Exception | None = None
    for attempt in range(attempts + 1):
        try:
            return await func()
        except allowed_exceptions as exc:
            last_exception = exc
            if attempt >= attempts:
                break
            await asyncio.sleep(delay_seconds * (attempt + 1))
    if last_exception:
        raise last_exception
    raise RuntimeError("retry_async failed without exception")