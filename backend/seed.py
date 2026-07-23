import asyncio
import os
import uuid
from datetime import datetime, date, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app import models
from app.auth import get_password_hash

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://agencydesk:agencydesk@localhost:5433/agencydesk")

engine = create_async_engine(DATABASE_URL)
async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def seed():
    async with async_session_maker() as session:
        # Create Tenants
        tenant_a = models.Tenant(name="Acme Agency")
        tenant_b = models.Tenant(name="Globex Agency")
        session.add_all([tenant_a, tenant_b])
        await session.commit()
        await session.refresh(tenant_a)
        await session.refresh(tenant_b)

        # Create Users
        admin_a = models.User(email="admin@acme.com", password_hash=get_password_hash("password"), name="Alice Admin A")
        member_a = models.User(email="member@acme.com", password_hash=get_password_hash("password"), name="Bob Member A")
        client_a = models.User(email="client@acme.com", password_hash=get_password_hash("password"), name="Charlie Client A")
        
        # Shared User (Edge Case: One person, two agencies)
        shared_user = models.User(email="shared@example.com", password_hash=get_password_hash("password"), name="Sam Shared")

        session.add_all([admin_a, member_a, client_a, shared_user])
        await session.commit()
        await session.refresh(admin_a)
        await session.refresh(member_a)
        await session.refresh(client_a)
        await session.refresh(shared_user)

        # Create Clients (Organizations)
        org_client_a = models.Client(tenant_id=tenant_a.id, name="Stark Industries")
        org_client_b = models.Client(tenant_id=tenant_b.id, name="Wayne Enterprises")
        session.add_all([org_client_a, org_client_b])
        await session.commit()
        await session.refresh(org_client_a)
        await session.refresh(org_client_b)

        # Link users to tenants
        tu_admin_a = models.TenantUser(tenant_id=tenant_a.id, user_id=admin_a.id, role="agency_admin")
        tu_member_a = models.TenantUser(tenant_id=tenant_a.id, user_id=member_a.id, role="agency_member")
        tu_client_a = models.TenantUser(tenant_id=tenant_a.id, user_id=client_a.id, role="client_user", client_id=org_client_a.id)
        
        # Shared user is client for Tenant A, but agency_member for Tenant B
        tu_shared_a = models.TenantUser(tenant_id=tenant_a.id, user_id=shared_user.id, role="client_user", client_id=org_client_a.id)
        tu_shared_b = models.TenantUser(tenant_id=tenant_b.id, user_id=shared_user.id, role="agency_member")
        
        session.add_all([tu_admin_a, tu_member_a, tu_client_a, tu_shared_a, tu_shared_b])
        await session.commit()

        # Create Projects
        project_a = models.Project(tenant_id=tenant_a.id, client_id=org_client_a.id, name="Website Redesign", description="Redesign the main site")
        session.add(project_a)
        await session.commit()
        await session.refresh(project_a)

        # Project Members (who can access it)
        pm_1 = models.ProjectMember(project_id=project_a.id, user_id=admin_a.id)
        pm_2 = models.ProjectMember(project_id=project_a.id, user_id=member_a.id)
        session.add_all([pm_1, pm_2])
        await session.commit()

        # Create Tasks
        task_1 = models.Task(
            tenant_id=tenant_a.id, project_id=project_a.id, 
            title="Design Mockups", status="IN_PROGRESS", 
            assignee_id=member_a.id, is_internal=False, due_date=date.today()
        )
        task_2 = models.Task(
            tenant_id=tenant_a.id, project_id=project_a.id, 
            title="Internal Review", status="TODO", 
            assignee_id=admin_a.id, is_internal=True, due_date=date.today() + timedelta(days=2)
        )
        session.add_all([task_1, task_2])
        await session.commit()
        await session.refresh(task_1)
        await session.refresh(task_2)

        # Create Comments
        comment_1 = models.Comment(
            tenant_id=tenant_a.id, task_id=task_1.id, author_id=member_a.id,
            content="Here are the initial mockups.", is_internal=False
        )
        comment_2 = models.Comment(
            tenant_id=tenant_a.id, task_id=task_1.id, author_id=admin_a.id,
            content="This client is very picky, let's be careful.", is_internal=True
        )
        session.add_all([comment_1, comment_2])
        await session.commit()

        print("Database seeded successfully!")

if __name__ == "__main__":
    asyncio.run(seed())
