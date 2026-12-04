import pytest
from httpx import ASGITransport, AsyncClient
from app.main import app
from http.cookiejar import Cookie


# get certain cookie object from cookie jar
def get_cookie_by_path(client: AsyncClient, name: str, path: str) -> list[Cookie]:
    return [
        cookie
        for cookie in client.cookies.jar
        if cookie.name == name and cookie.path == path
    ]


@pytest.mark.asyncio
async def test_1_login_and_cookie_isolation(client, verified_user):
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
