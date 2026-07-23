import asyncio
from httpx import AsyncClient, ASGITransport
from app.main import app
from app import models, auth
from sqlalchemy import select
from app.database import async_session_maker

async def verify():
    # Fetch test data
    async with async_session_maker() as session:
        res = await session.execute(select(models.User).filter_by(email="admin@acme.com"))
        admin_a = res.scalars().first()
        
        res = await session.execute(select(models.Tenant).filter_by(name="Acme Agency"))
        tenant_a = res.scalars().first()

        res = await session.execute(select(models.Tenant).filter_by(name="Globex Agency"))
        tenant_b = res.scalars().first()
        
        res = await session.execute(select(models.User).filter_by(email="client@acme.com"))
        client_a = res.scalars().first()
        
        res = await session.execute(select(models.Project).filter_by(tenant_id=tenant_a.id))
        project_a = res.scalars().first()
        
        res = await session.execute(select(models.User).filter_by(email="shared@example.com"))
        shared_user = res.scalars().first()
        
    print("Test 1: Tenant Isolation (RLS)")
    token_admin_a = auth.create_access_token(data={"sub": str(admin_a.id)})
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Valid access
        res1 = await client.get("/projects/", headers={"Authorization": f"Bearer {token_admin_a}", "X-Tenant-ID": str(tenant_a.id)})
        assert res1.status_code == 200, f"Expected 200, got {res1.status_code} - {res1.text}"
        print("✓ Admin A can access Tenant A projects.")
        
        # Cross-tenant attack
        res2 = await client.get("/projects/", headers={"Authorization": f"Bearer {token_admin_a}", "X-Tenant-ID": str(tenant_b.id)})
        assert res2.status_code == 403
        print("✓ Admin A is blocked from accessing Tenant B projects (Isolation works).")

    print("\nTest 2: Client Visibility")
    token_client_a = auth.create_access_token(data={"sub": str(client_a.id)})
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res3 = await client.get(f"/tasks/?project_id={project_a.id}", headers={"Authorization": f"Bearer {token_client_a}", "X-Tenant-ID": str(tenant_a.id)})
        assert res3.status_code == 200
        tasks = res3.json()
        assert len(tasks) == 1
        assert tasks[0]["is_internal"] == False
        print("✓ Client A can only see external tasks (Visibility works).")

    print("\nTest 3: One Person, Two Agencies")
    token_shared = auth.create_access_token(data={"sub": str(shared_user.id)})
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res4 = await client.get("/auth/tenants", headers={"Authorization": f"Bearer {token_shared}"})
        tenants = res4.json()
        assert len(tenants) == 2
        print("✓ Shared user belongs to 2 tenants.")
        
        # Can access both contexts
        res5 = await client.get("/projects/", headers={"Authorization": f"Bearer {token_shared}", "X-Tenant-ID": str(tenant_a.id)})
        assert res5.status_code == 200
        print("✓ Shared user can access Tenant A (Client Role).")
        
        res6 = await client.get("/projects/", headers={"Authorization": f"Bearer {token_shared}", "X-Tenant-ID": str(tenant_b.id)})
        assert res6.status_code == 200
        print("✓ Shared user can access Tenant B (Member Role).")
        
    print("\nAll verifications passed!")

if __name__ == "__main__":
    asyncio.run(verify())
