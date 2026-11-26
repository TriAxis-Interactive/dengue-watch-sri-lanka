from __future__ import annotations

from redis.asyncio import Redis

from app.core.config import get_settings

_redis_client: Redis | None = None


def get_redis_client() -> Redis:
    global _redis_client
    if _redis_client is None:
        settings = get_settings()
        _redis_client = Redis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
    return _redis_client


async def close_redis() -> None:
    global _redis_client
    if _redis_client is not None:
        await _redis_client.aclose()
        _redis_client = None


async def check_redis_health() -> tuple[bool, str]:
    try:
        client = get_redis_client()
        pong = await client.ping()
        return bool(pong), "ok" if pong else "ping_failed"
    except Exception as exc:
        return False, f"unreachable:{type(exc).__name__}"
