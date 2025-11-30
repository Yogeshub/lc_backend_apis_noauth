# app/database.py
import os
from sqlmodel import SQLModel
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

# ---------------------
# Database URL
# ---------------------
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./lc_app_async.db")

# ---------------------
# Async engine and session
# ---------------------
engine = create_async_engine(DATABASE_URL, echo=False, future=True)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

# ---------------------
# Initialize database
# ---------------------
async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)

# ---------------------
# Dependency for routers
# ---------------------
async def get_session() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session
