"""Authentication, RBAC, session revocation, and audit logging tests."""

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.auth import User
from app.main import app


@pytest.mark.asyncio
async def test_bootstrap_login_logout_and_rbac_flow(db_session: AsyncSession) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Fresh DB requires bootstrap
        status_resp = await client.get("/api/v1/auth/bootstrap-status")
        assert status_resp.status_code == 200
        assert status_resp.json()["needs_bootstrap"] is True

        # 2. Bootstrap initial admin
        boot_resp = await client.post(
            "/api/v1/auth/bootstrap",
            json={
                "email": "admin@shadowtrace.local",
                "username": "soc_admin",
                "full_name": "SOC Administrator",
                "password": "StrongAdminPassword!123",
            },
        )
        assert boot_resp.status_code == 201
        admin_data = boot_resp.json()
        assert admin_data["role"] == "admin"
        assert "password" not in admin_data

        # Verify password is stored as Argon2id hash in PostgreSQL
        db_user = (
            await db_session.execute(select(User).where(User.username == "soc_admin"))
        ).scalar_one()
        assert db_user.password_hash.startswith("$argon2id$")

        # 3. Second bootstrap is blocked with 409 Conflict
        dup_boot = await client.post(
            "/api/v1/auth/bootstrap",
            json={
                "email": "hacker@shadowtrace.local",
                "username": "rogue_admin",
                "full_name": "Rogue",
                "password": "StrongAdminPassword!123",
            },
        )
        assert dup_boot.status_code == 409

        # 4. Failed login returns 401
        bad_login = await client.post(
            "/api/v1/auth/login",
            json={"username_or_email": "soc_admin", "password": "wrong-password"},
        )
        assert bad_login.status_code == 401

        # 5. Valid admin login returns JWT
        login_resp = await client.post(
            "/api/v1/auth/login",
            json={
                "username_or_email": "soc_admin",
                "password": "StrongAdminPassword!123",
            },
        )
        assert login_resp.status_code == 200
        admin_token = login_resp.json()["access_token"]
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        # 6. Protected /me works with token, fails without
        unauth_me = await client.get("/api/v1/auth/me")
        assert unauth_me.status_code == 401

        me_resp = await client.get("/api/v1/auth/me", headers=admin_headers)
        assert me_resp.status_code == 200
        assert me_resp.json()["username"] == "soc_admin"

        # 7. Admin creates an analyst account
        create_analyst = await client.post(
            "/api/v1/users",
            headers=admin_headers,
            json={
                "email": "analyst1@shadowtrace.local",
                "username": "analyst_one",
                "full_name": "Tier 1 Analyst",
                "password": "AnalystPassword!456",
                "role": "analyst",
            },
        )
        assert create_analyst.status_code == 201
        analyst_id = create_analyst.json()["id"]

        # 8. Analyst logs in and is blocked from admin-only endpoints (403)
        analyst_login = await client.post(
            "/api/v1/auth/login",
            json={
                "username_or_email": "analyst_one",
                "password": "AnalystPassword!456",
            },
        )
        assert analyst_login.status_code == 200
        analyst_headers = {"Authorization": f"Bearer {analyst_login.json()['access_token']}"}

        forbidden_users = await client.get("/api/v1/users", headers=analyst_headers)
        assert forbidden_users.status_code == 403

        forbidden_audit = await client.get("/api/v1/audit-logs", headers=analyst_headers)
        assert forbidden_audit.status_code == 403

        # 9. Admin can update analyst and read audit logs
        patch_resp = await client.patch(
            f"/api/v1/users/{analyst_id}",
            headers=admin_headers,
            json={"full_name": "Senior Tier 2 Analyst"},
        )
        assert patch_resp.status_code == 200
        assert patch_resp.json()["full_name"] == "Senior Tier 2 Analyst"

        audit_resp = await client.get("/api/v1/audit-logs", headers=admin_headers)
        assert audit_resp.status_code == 200
        actions = {item["action"] for item in audit_resp.json()["items"]}
        assert "auth.bootstrap_admin" in actions
        assert "auth.login_failed" in actions
        assert "auth.login_success" in actions
        assert "users.create" in actions
        assert "users.update" in actions

        # 10. Logout revokes the token session immediately
        logout_resp = await client.post("/api/v1/auth/logout", headers=analyst_headers)
        assert logout_resp.status_code == 204

        revoked_me = await client.get("/api/v1/auth/me", headers=analyst_headers)
        assert revoked_me.status_code == 401
