import json
import uuid
from collections.abc import Awaitable, Callable
from typing import Any, TypeVar

from ..config.redis import redis_client

T = TypeVar("T")

"""
fetcher -> is a function it doesn't accept any argument -- Callable[] -- inside this funtion, it returns an awaitable obejct with any type
"""


async def get_or_set_cache(
    key: str, ttl_seconds: int, fetcher: Callable[[], Awaitable[Any]]
) -> T:
    cached = await redis_client.get(key)

    if cached is not None:
        return json.loads(cached)

    fresh_data = await fetcher()
    await redis_client.set(key, json.dumps(fresh_data), ex=ttl_seconds)
    return fresh_data


async def delete_cache_keys(*keys: str) -> None:
    if keys:
        await redis_client.delete(*keys)


"""
example of pattern:
cache:todos:user:1:page:1:size:10
cache:todos:user:1:page:2:size:10

you don't have to pass each key separately rather you can write --> await delete_cache_by_pattern("cache:*:user:1*")
"""


async def delete_cache_by_pattern(pattern: str) -> None:
    keys = [key async for key in redis_client.scan_iter(match=pattern)]
    if keys:
        await redis_client.delete(*keys)


# 3 endpoints key builders
def user_me_cache_key(user_id: uuid.UUID | str) -> str:
    return f"cache:user:{user_id}"


def single_todo_cache_key(todo_id: uuid.UUID | str, user_id: uuid.UUID | str) -> str:
    return f"cache:todo:{todo_id}:user:{user_id}"


def my_todos_cache_key(user_id: uuid.UUID | str, page: str, size: str) -> str:
    return f"cache:todos:user:{user_id}:page:{page}:size:{size}"
