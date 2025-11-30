# app/routers/agents_router.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
import json

from app.database import AsyncSessionLocal
from app.models import LC, Attachment, ValidationResult, UCPDocument
from app.services.agent_services import run_lc_extractor, run_doc_extractor, run_discrepancy_check, run_compliance_check
from app.tools.pdf_reader import read_pdf_text
import os

router = APIRouter(prefix="/agents", tags=["agents"])

async def get_session():
    async with AsyncSessionLocal() as session:
        yield session

# Extract LC
@router.post("/lc/{lc_id}/extract")
async def extract_lc(lc_id: int, session: AsyncSession = Depends(get_session)):
    q = select(LC).where(LC.id == lc_id)
    lc = (await session.execute(q)).scalar_one_or_none()
    if not lc:
        raise HTTPException(404, "LC not found")
    q2 = select(Attachment).where(Attachment.lc_id == lc_id)
    att = (await session.execute(q2)).scalars().first()
    if not att:
        raise HTTPException(400, "No LC file attached")
    text = read_pdf_text(att.filepath)
    extracted = run_lc_extractor(text)
    lc.extracted_json = json.dumps(extracted)
    lc.status = "extracted"
    session.add(lc)
    await session.commit()
    await session.refresh(lc)
    return {"lc_id": lc.id, "extracted": extracted}
