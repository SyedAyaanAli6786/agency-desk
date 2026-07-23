import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

# The docker container is running on 5433 locally
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://agencydesk:agencydesk@localhost:5433/agencydesk")

engine = create_async_engine(DATABASE_URL, echo=True)
async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

Base = declarative_base()

async def get_db():
    async with async_session_maker() as session:
        yield session
