# app/routers/ucp_router.py
import os, shutil, uuid
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.database import AsyncSessionLocal
from app.models import UCPDocument
from app.tools.ucp_loader import load_ucp_db

router = APIRouter(prefix="/ucp", tags=["ucp"])
UCP_BASE = os.getenv("UCP_BASE", "./storage/ucp")
os.makedirs(UCP_BASE, exist_ok=True)

async def get_session():
    async with AsyncSessionLocal() as session:
        yield session

# Upload UCP
@router.post("/upload")
async def upload_ucp(file: UploadFile = File(...), name: str = Form(...), description: str = Form(None), session: AsyncSession = Depends(get_session)):
    ext = os.path.splitext(file.filename)[1]
    ucp_id = uuid.uuid4().hex
    ucp_dir = os.path.join(UCP_BASE, ucp_id)
    os.makedirs(ucp_dir, exist_ok=True)
    pdf_path = os.path.join(ucp_dir, f"ucp{ext}")
    with open(pdf_path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    try:
        persist_dir = os.path.join(ucp_dir, "chroma")
        load_ucp_db(pdf_path, persist_dir)
    except Exception as e:
        print("UCP vectorization error:", e)
    u = UCPDocument(name=name, description=description or "", filepath=pdf_path, active=False)
    session.add(u)
    await session.commit()
    await session.refresh(u)
    return {"ucp_id": u.id, "name": u.name}

# List UCPs
@router.get("/")
async def list_ucp(session: AsyncSession = Depends(get_session)):
    q = select(UCPDocument).order_by(UCPDocument.uploaded_at.desc())
    return (await session.execute(q)).scalars().all()

# Activate/deactivate UCP
@router.post("/{ucp_id}/activate")
async def activate_ucp(ucp_id: int, active: bool = True, session: AsyncSession = Depends(get_session)):
    q = select(UCPDocument).where(UCPDocument.id == ucp_id)
    doc = (await session.execute(q)).scalar_one_or_none()
    if not doc:
        raise HTTPException(404, "UCP not found")
    if active:
        q2 = select(UCPDocument)
        all_docs = (await session.execute(q2)).scalars().all()
        for d in all_docs:
            d.active = False
            session.add(d)
    doc.active = active
    session.add(doc)
    await session.commit()
    await session.refresh(doc)
    return {"ucp_id": doc.id, "active": doc.active}
