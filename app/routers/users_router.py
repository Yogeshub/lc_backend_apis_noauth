# app/routers/users_router.py
from fastapi import APIRouter, HTTPException, Depends, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from typing import List, Optional

from app.database import AsyncSessionLocal
from app.models import User
from app.schemas import UserCreate, UserRead
from app.utils.security import get_password_hash


router = APIRouter(prefix="/users", tags=["users"])

# Dependency to get DB session
async def get_session() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session

# -------------------------
# CREATE USER
# -------------------------
@router.post("/", response_model=UserRead)
async def create_user(payload: UserCreate, session: AsyncSession = Depends(get_session)):
    q = select(User).where(User.username == payload.username)
    res = await session.execute(q)
    existing_user = res.scalar_one_or_none()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already exists")
    
    hashed_password = get_password_hash(payload.password)
    user = User(
        username=payload.username,
        hashed_password=hashed_password,
        full_name=payload.full_name,
        role=payload.role,
        is_admin=(payload.role.lower() == "admin")
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user

# -------------------------
# LIST USERS
# -------------------------
@router.get("/", response_model=List[UserRead])
async def list_users(session: AsyncSession = Depends(get_session)):
    q = select(User)
    res = await session.execute(q)
    users = res.scalars().all()
    return users

# -------------------------
# GET USER BY ID
# -------------------------
@router.get("/{user_id}", response_model=UserRead)
async def get_user(user_id: int, session: AsyncSession = Depends(get_session)):
    q = select(User).where(User.id == user_id)
    res = await session.execute(q)
    user = res.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

# -------------------------
# UPDATE USER
# -------------------------
@router.patch("/{user_id}", response_model=UserRead)
async def update_user(
    user_id: int,
    username: Optional[str] = Form(None),
    password: Optional[str] = Form(None),
    full_name: Optional[str] = Form(None),
    role: Optional[str] = Form(None),
    session: AsyncSession = Depends(get_session),
):
    q = select(User).where(User.id == user_id)
    res = await session.execute(q)
    user = res.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if username:
        user.username = username
    if password:
        user.hashed_password = get_password_hash(password)
    if full_name is not None:
        user.full_name = full_name
    if role:
        user.role = role
        user.is_admin = role.lower() == "admin"

    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user

# -------------------------
# DELETE USER
# -------------------------
@router.delete("/{user_id}")
async def delete_user(user_id: int, session: AsyncSession = Depends(get_session)):
    q = select(User).where(User.id == user_id)
    res = await session.execute(q)
    user = res.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    await session.delete(user)
    await session.commit()
    return {"detail": "User deleted successfully"}
