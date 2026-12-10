import pytest_asyncio
from app.config import redis as redis_module
from app.config.db import Base, get_db
from app.config.security import hash_password
from app.config.settings import setting
from app.main import app
from app.models.users_model import User
from app.utils import rate_limiter, reset_pass_service, token_service
from fakeredis import FakeAsyncRedis
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool


@pytest_asyncio.fixture(scope="session")
async def pg_engine():
    engine = create_async_engine(setting.TEST_TODO_DB, poolclass=NullPool)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(pg_engine):
    TestingSessionLocal = async_sessionmaker(
        bind=pg_engine, class_=AsyncSession, expire_on_commit=False
    )

    async with TestingSessionLocal() as session:
        yield session
    # clean all the tables after the opration
    async with pg_engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            await conn.execute(
                text(f'TRUNCATE TABLE "{table.name}" RESTART IDENTITY CASCADE;')
            )


# setattr -> cahnge/update attribute of an object
# setattr -> check if there's an attribute of an object
@pytest_asyncio.fixture
async def fake_redis(monkeypatch):
    redis = FakeAsyncRedis(decode_responses=True)
    # inject fakeredis in token_service & rate_limiter
    monkeypatch.setattr(redis_module, "redis_client", redis)
    monkeypatch.setattr(token_service, "redis_client", redis)
    if hasattr(rate_limiter, "redis_client"):
        monkeypatch.setattr(rate_limiter, "redis_client", redis)
    if hasattr(reset_pass_service, "redis_client"):
        monkeypatch.setattr(reset_pass_service, "redis_client", redis)

    try:
        yield redis
    finally:
        await redis.flushall()  # remove all the keys from redis
        await redis.aclose()  # close the connection


@pytest_asyncio.fixture
async def client(db_session, fake_redis):
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)  # don't need to run `uvicorn` in test mode
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    # clear the app dependecy after finishing the task
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def verified_user(db_session):
    user = User(
        user_name="testuser",
        email="test@example.com",
        hashed_password=hash_password("StrongPass123!"),
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user
