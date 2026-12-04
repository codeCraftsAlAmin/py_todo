from http.cookiejar import Cookie

import pytest
from app.main import app
from httpx import ASGITransport, AsyncClient


# get certain cookie object from cookie jar
def get_cookie_by_path(client: AsyncClient, name: str, path: str) -> list[Cookie]:
    return [
        cookie
        for cookie in client.cookies.jar
        if cookie.name == name and cookie.path == path
    ]


@pytest.mark.asyncio
async def test_1_login_and_cookie_isolation(client, verified_user):
    # login user
    res = await client.post(
        "/api/auth/users/login",
        data={"username": verified_user.email, "password": "StrongPass123!"},
    )
    assert res.status_code == 200

    # check access_token
    access_cookies = get_cookie_by_path(client, name="access_token", path="/")
    assert len(access_cookies) == 1
    assert access_cookies[0].path == "/"
    assert access_cookies[0].has_nonstandard_attr("HttpOnly")
    # check refresh_token
    refrsh_cookie = get_cookie_by_path(
        client, name="refresh_token", path="/api/auth/users"
    )
    assert len(refrsh_cookie) == 1
    assert refrsh_cookie[0].path == "/api/auth/users"
    assert refrsh_cookie[0].has_nonstandard_attr("HttpOnly")
    # ensure that wrong refresh_token hasn't set in the path
    assert len(get_cookie_by_path(client, name="refresh_token", path="/")) == 0


@pytest.mark.asyncio
async def test_2_refresh_token_reuse_detection_isolated(client, verified_user):
    # login a valid user
    res = await client.post(
        "/api/auth/users/login",
        data={"username": verified_user.email, "password": "StrongPass123!"},
    )

    assert res.status_code == 200
    get_first_token = get_cookie_by_path(
        client, name="refresh_token", path="/api/auth/users"
    )[0].value

    # create second refresh_token
    sec_refresh_token = await client.post("/api/auth/users/refresh-token")
    assert sec_refresh_token.status_code == 200

    valid_second_token = get_cookie_by_path(
        client, name="refresh_token", path="/api/auth/users"
    )[0].value
    assert valid_second_token != get_first_token

    # if hacker tries to re-create access_token with the old refresh_token on a different browser
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test"
    ) as attacker_client:
        attacker_client.cookies.set(
            "refresh_token",
            get_first_token,
            domain="test",
            path="/api/auth/users",
        )
        # attack_res = await attacker_client.post("/api/auth/users/refresh-token")
        async with AsyncClient(
            transport=transport, base_url="http://test"
        ) as attacker_client:
            attack_res = await attacker_client.post(
                "/api/auth/users/refresh-token",
                headers={"Cookie": f"refresh_token={get_first_token}"},
            )
        assert attack_res.status_code == 401

    # now user's (victim's) second token also must be blocked on the original client
    victim_res = await client.post("/api/auth/users/refresh-token")
    assert victim_res.status_code == 401


@pytest.mark.asyncio
async def test_3_change_password_cleanup_and_invalidation(client, verified_user):
    res = await client.post(
        "/api/auth/users/login",
        data={"username": verified_user.email, "password": "StrongPass123!"},
    )
    assert res.status_code == 200
    old_refresh = get_cookie_by_path(
        client, name="refresh_token", path="/api/auth/users"
    )

    # change password
    change_pass = await client.patch(
        "/api/auth/users/me/change-password",
        json={
            "old_password": "StrongPass123!",
            "new_password": "NewStrongPass456!",
        },
    )
    assert change_pass.status_code == 200

    # check whether user's is logged out or not
    assert len(get_cookie_by_path(client, name="access_token", path="/")) == 0
    assert (
        len(get_cookie_by_path(client, name="refresh_token", path="/api/auth/users"))
        == 0
    )

    # must be failed to refresh with the old token
    client.cookies.set(
        "refresh_token", old_refresh, domain="test", path="/api/auth/users"
    )
    retry_res = await client.post("/api/auth/users/refresh-token")
    assert retry_res.status_code == 401
