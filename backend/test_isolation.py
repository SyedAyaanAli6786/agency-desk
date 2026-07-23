import asyncio
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app import models, auth
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import async_session_maker

@pytest.mark.asyncio
async def test_tenant_isolation():
    async with async_session_maker() as session:
        # Get users and tenants created by seed.py
        res = await session.execute(select(models.User).filter_by(email="admin@acme.com"))
        admin_a = res.scalars().first()
        
        res = await session.execute(select(models.Tenant).filter_by(name="Acme Agency"))
        tenant_a = res.scalars().first()

        res = await session.execute(select(models.Tenant).filter_by(name="Globex Agency"))
        tenant_b = res.scalars().first()

        # Login as Admin A
        token = auth.create_access_token(data={"sub": str(admin_a.id)})
        headers = {"Authorization": f"Bearer {token}", "X-Tenant-ID": str(tenant_a.id)}
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Valid request to own tenant
            response = await client.get("/projects/", headers=headers)
            assert response.status_code == 200
            projects = response.json()
            assert len(projects) > 0 # Seed script creates 1 project for Tenant A
            
            # Cross-tenant attack: Try to access Tenant B with Admin A's token
            attack_headers = {"Authorization": f"Bearer {token}", "X-Tenant-ID": str(tenant_b.id)}
            attack_response = await client.get("/projects/", headers=attack_headers)
            assert attack_response.status_code == 403
            assert attack_response.json()["detail"] == "Access to this tenant forbidden"

@pytest.mark.asyncio
async def test_client_visibility():
    async with async_session_maker() as session:
        # Get client user
        res = await session.execute(select(models.User).filter_by(email="client@acme.com"))
        client_a = res.scalars().first()
        
        res = await session.execute(select(models.Tenant).filter_by(name="Acme Agency"))
        tenant_a = res.scalars().first()
        
        res = await session.execute(select(models.Project).filter_by(tenant_id=tenant_a.id))
        project_a = res.scalars().first()

        # Login as Client A
        token = auth.create_access_token(data={"sub": str(client_a.id)})
        headers = {"Authorization": f"Bearer {token}", "X-Tenant-ID": str(tenant_a.id)}
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(f"/tasks/?project_id={project_a.id}", headers=headers)
            assert response.status_code == 200
            tasks = response.json()
            
            # Seed script creates 1 internal and 1 external task. Client should only see 1.
            assert len(tasks) == 1
            assert tasks[0]["is_internal"] == False

@pytest.mark.asyncio
async def test_one_person_two_agencies():
    async with async_session_maker() as session:
        res = await session.execute(select(models.User).filter_by(email="shared@example.com"))
        shared_user = res.scalars().first()
        
        res = await session.execute(select(models.Tenant).filter_by(name="Acme Agency"))
        tenant_a = res.scalars().first()
        
        res = await session.execute(select(models.Tenant).filter_by(name="Globex Agency"))
        tenant_b = res.scalars().first()

        token = auth.create_access_token(data={"sub": str(shared_user.id)})
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Login to Tenant A (Client Role)
            res_a = await client.get("/auth/tenants", headers={"Authorization": f"Bearer {token}"})
            tenants = res_a.json()
            assert len(tenants) == 2
            
            # Context switch to Tenant A works
            headers_a = {"Authorization": f"Bearer {token}", "X-Tenant-ID": str(tenant_a.id)}
            res_proj_a = await client.get("/projects/", headers=headers_a)
            assert res_proj_a.status_code == 200
            
            # Context switch to Tenant B works
            headers_b = {"Authorization": f"Bearer {token}", "X-Tenant-ID": str(tenant_b.id)}
            res_proj_b = await client.get("/projects/", headers=headers_b)
            assert res_proj_b.status_code == 200
