import secrets

from ..config.redis import redis_client
from ..config.settings import setting
from ..utils.token_service import hash_token


# create token
def create_password_reset_raw_token() -> str:
    return secrets.token_urlsafe(16)


# store the token in redis
async def store_password_reset_token(
    raw_token: str, user_id: str, ttl_seconds: int = setting.PASSWORD_RESET_TTL_SECONDS
) -> None:
    token_hash = hash_token(raw_token)
    key = f"{setting.RESET_TOKEN_PREFIX}:{token_hash}"
    await redis_client.set(key, str(user_id), ex=ttl_seconds)


async def consume_password_reset_token(raw_token: str) -> str | None:
    token_hash = hash_token(raw_token)
    key = f"{setting.RESET_TOKEN_PREFIX}:{token_hash}"

    # atomic get + delete so the token cannot be reused
    pipe = redis_client.pipeline()
    pipe.get(key)  # user_id from redis
    pipe.delete(key)  # how many keys were deleted
    user_id, _ = await pipe.execute()  # we need the user_id not the key

    return str(user_id) if user_id else None
