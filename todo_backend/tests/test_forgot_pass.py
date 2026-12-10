import pytest


@pytest.mark.asyncio
async def test_forgot_and_reset_password_flow(
    client, verified_user, fake_redis, monkeypatch
):
    sent_tokens: list[str] = []

    async def fake_send_reset(recipient_email: str, **kwargs) -> None:
        assert recipient_email == verified_user.email
        token = kwargs.get("reset_token") or kwargs.get("raw_token")
        assert token is not None
        sent_tokens.append(token)

    monkeypatch.setattr(
        "app.services.user_service.send_password_reset_email",
        fake_send_reset,
    )

    # req password reset
    res = await client.post(
        "/api/auth/users/forgot-password", json={"email": verified_user.email}
    )
    assert res.status_code == 200
    assert len(sent_tokens) == 1

    # req password reset for non-existing email
    unknown_res = await client.post(
        "/api/auth/users/forgot-password",
        json={"email": "unknown@example.com"},
    )
    assert unknown_res.status_code == 200
    assert len(sent_tokens) == 1

    # reset password with valid token
    reset_res = await client.post(
        "/api/auth/users/reset-password",
        json={"token": sent_tokens[0], "new_password": "NewStrongPassword123!"},
    )
    assert reset_res.status_code == 200

    # reuse of same reset token must fail
    reuse_res = await client.post(
        "/api/auth/users/reset-password",
        json={"token": sent_tokens[0], "new_password": "AnotherPassword123!"},
    )
    assert reuse_res.status_code == 400

    # old password must fail, new password must succeed
    old_login = await client.post(
        "/api/auth/users/login",
        data={"username": verified_user.email, "password": "StrongPass123!"},
    )
    assert old_login.status_code in (400, 404)

    new_login = await client.post(
        "/api/auth/users/login",
        data={"username": verified_user.email, "password": "NewStrongPassword123!"},
    )
    assert new_login.status_code == 200
