# app/routers/files_router.py
import os, shutil
from uuid import uuid4
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.database import AsyncSessionLocal
from app.models import LC, Attachment

router = APIRouter(prefix="/files", tags=["files"])

STORAGE_BASE = os.getenv("STORAGE_BASE", "./storage")
LC_STORAGE = os.path.join(STORAGE_BASE, "lc")
os.makedirs(LC_STORAGE, exist_ok=True)

async def get_session():
    async with AsyncSessionLocal() as session:
        yield session

# Upload LC file
@router.post("/lc/{lc_id}/upload_lc")
async def upload_lc_file(lc_id: int, file: UploadFile = File(...), session: AsyncSession = Depends(get_session)):
    q = select(LC).where(LC.id == lc_id)
    lc = (await session.execute(q)).scalar_one_or_none()
    if not lc:
        raise HTTPException(404, "LC not found")
    ext = os.path.splitext(file.filename)[1]
    fname = f"{uuid4().hex}{ext}"
    lc_dir = os.path.join(LC_STORAGE, str(lc_id))
    os.makedirs(lc_dir, exist_ok=True)
    path = os.path.join(lc_dir, fname)
    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    att = Attachment(lc_id=lc_id, filename=file.filename, filepath=path)
    session.add(att)
    await session.commit()
    await session.refresh(att)
    return {"attachment_id": att.id, "filename": att.filename}

# Upload supporting files
@router.post("/lc/{lc_id}/upload_supporting")
async def upload_supporting_files(lc_id: int, files: list[UploadFile] = File(...), session: AsyncSession = Depends(get_session)):
    q = select(LC).where(LC.id == lc_id)
    lc = (await session.execute(q)).scalar_one_or_none()
    if not lc:
        raise HTTPException(404, "LC not found")
    saved = []
    lc_dir = os.path.join(LC_STORAGE, str(lc_id), "supporting")
    os.makedirs(lc_dir, exist_ok=True)
    for file in files:
        ext = os.path.splitext(file.filename)[1]
        fname = f"{uuid4().hex}{ext}"
        path = os.path.join(lc_dir, fname)
        with open(path, "wb") as f:
            shutil.copyfileobj(file.file, f)
        att = Attachment(lc_id=lc_id, filename=file.filename, filepath=path)
        session.add(att)
        saved.append(file.filename)
    await session.commit()
    return {"saved": saved}
