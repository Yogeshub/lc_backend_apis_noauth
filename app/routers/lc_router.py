# app/routers/lc_router.py
from fastapi import APIRouter, Depends, HTTPException, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from typing import List

from app.database import AsyncSessionLocal
from app.models import LC, Attachment, ValidationResult, UCPDocument
from app.schemas import LCCreate, LCRead
from app.tools.pdf_reader import read_pdf_text
from app.services.agent_services import (
    run_lc_extractor,
    run_doc_extractor,
    run_discrepancy_check,
    run_compliance_check,
)
import os, json

router = APIRouter(prefix="/lc", tags=["lc"])

async def get_session():
    async with AsyncSessionLocal() as session:
        yield session

# Create LC
@router.post("/", response_model=LCRead)
async def create_lc(payload: LCCreate, session: AsyncSession = Depends(get_session)):
    lc = LC(lc_no=payload.lc_no, status="created")
    session.add(lc)
    await session.commit()
    await session.refresh(lc)
    return lc

# List LCs
@router.get("/", response_model=List[LCRead])
async def list_lcs(session: AsyncSession = Depends(get_session)):
    q = select(LC).order_by(LC.created_at.desc())
    res = await session.execute(q)
    return res.scalars().all()

# Get LC details
@router.get("/{lc_id}")
async def get_lc_detail(lc_id: int, session: AsyncSession = Depends(get_session)):
    q = select(LC).where(LC.id == lc_id)
    res = await session.execute(q)
    lc = res.scalar_one_or_none()
    if not lc:
        raise HTTPException(404, "LC not found")
    q2 = select(Attachment).where(Attachment.lc_id == lc_id)
    attachments = (await session.execute(q2)).scalars().all()
    q3 = select(ValidationResult).where(ValidationResult.lc_id == lc_id)
    validations = (await session.execute(q3)).scalars().all()
    return {"lc": lc, "attachments": attachments, "validations": validations}

# Update LC
@router.patch("/{lc_id}", response_model=LCRead)
async def update_lc(lc_id: int, lc_update: LCCreate, session: AsyncSession = Depends(get_session)):
    q = select(LC).where(LC.id == lc_id)
    res = await session.execute(q)
    lc = res.scalar_one_or_none()
    if not lc:
        raise HTTPException(404, "LC not found")
    lc.lc_no = lc_update.lc_no
    session.add(lc)
    await session.commit()
    await session.refresh(lc)
    return lc

# Delete LC
@router.delete("/{lc_id}")
async def delete_lc(lc_id: int, session: AsyncSession = Depends(get_session)):
    q = select(LC).where(LC.id == lc_id)
    res = await session.execute(q)
    lc = res.scalar_one_or_none()
    if not lc:
        raise HTTPException(404, "LC not found")
    await session.delete(lc)
    await session.commit()
    return {"detail": f"LC {lc_id} deleted"}



# ------------------------------------------------------------------------------------------------------
# 1️⃣ Extract LC
# ------------------------------------------------------------------------------------------------------
@router.post("/{lc_id}/extract_lc")
async def extract_lc_endpoint(
    lc_id: int,
    file_path: str = Form(None),
    session: AsyncSession = Depends(get_session),
):
    res = await session.execute(select(LC).where(LC.id == lc_id))
    lc = res.scalar_one_or_none()
    if not lc:
        raise HTTPException(404, "LC not found")

    if not file_path:
        att_res = await session.execute(select(Attachment).where(Attachment.lc_id == lc_id))
        att = att_res.scalars().first()
        if not att:
            raise HTTPException(400, "No LC file attached. Upload a PDF first.")
        file_path = att.filepath

    text = read_pdf_text(file_path)

    extracted = run_lc_extractor(text)
    lc.extracted_json = json.dumps(extracted)
    lc.status = "extracted"

    session.add(lc)
    await session.commit()
    await session.refresh(lc)

    return {"lc_id": lc.id, "extracted": extracted}


# ------------------------------------------------------------------------------------------------------
# 2️⃣ Extract Supporting Documents
# ------------------------------------------------------------------------------------------------------
@router.post("/{lc_id}/extract_supporting")
async def extract_supporting_docs(
    lc_id: int,
    session: AsyncSession = Depends(get_session)
):
    res = await session.execute(select(Attachment).where(Attachment.lc_id == lc_id))
    attachments = res.scalars().all()
    results = []

    for att in attachments:
        if "lc" in att.filename.lower() and att.filename.endswith(".pdf"):
            continue

        text = read_pdf_text(att.filepath)
        parsed = run_doc_extractor(text)
        results.append({"file_name": att.filename, "data": parsed})

    return {"results": results}


# ------------------------------------------------------------------------------------------------------
# 3️⃣ Discrepancy Check
# ------------------------------------------------------------------------------------------------------
@router.post("/{lc_id}/discrepancy")
async def run_discrepancy(
    lc_id: int,
    session: AsyncSession = Depends(get_session),
):
    res = await session.execute(select(LC).where(LC.id == lc_id))
    lc = res.scalar_one_or_none()

    if not lc or not lc.extracted_json:
        raise HTTPException(400, "LC not extracted")

    lc_data = json.loads(lc.extracted_json)

    att_res = await session.execute(select(Attachment).where(Attachment.lc_id == lc_id))
    attachments = att_res.scalars().all()

    doc_results = []
    for att in attachments:
        if "lc" in att.filename.lower() and att.filename.endswith(".pdf"):
            continue

        text = read_pdf_text(att.filepath)
        parsed = run_doc_extractor(text)
        doc_results.append({"file_name": att.filename, "data": parsed})

    tables = run_discrepancy_check(lc_data, doc_results)
    return {"discrepancy_tables": tables}


# ------------------------------------------------------------------------------------------------------
# 4️⃣ Compliance Check
# ------------------------------------------------------------------------------------------------------
@router.post("/{lc_id}/compliance")
async def run_compliance(
    lc_id: int,
    ucp_id: int | None = None,
    session: AsyncSession = Depends(get_session),
):
    res = await session.execute(select(LC).where(LC.id == lc_id))
    lc = res.scalar_one_or_none()

    if not lc or not lc.extracted_json:
        raise HTTPException(400, "LC not extracted")

    lc_data = json.loads(lc.extracted_json)

    # Load supporting docs
    att_res = await session.execute(select(Attachment).where(Attachment.lc_id == lc_id))
    attachments = att_res.scalars().all()
    supporting_paths = [a.filepath for a in attachments]

    # Find UCP persist dir
    ucp_dir = None

    if ucp_id:
        u = await session.execute(select(UCPDocument).where(UCPDocument.id == ucp_id))
        ucp = u.scalar_one_or_none()
        if ucp:
            ucp_dir = os.path.join("storage", "ucp", str(ucp.id))
    else:
        # pick active UCP
        u = await session.execute(select(UCPDocument).where(UCPDocument.active == True))
        ucp = u.scalars().first()
        if ucp:
            ucp_dir = os.path.join("storage", "ucp", str(ucp.id))

    # Run doc extraction again
    doc_results = []
    for a in attachments:
        if "lc" in a.filename.lower():
            continue
        text = read_pdf_text(a.filepath)
        parsed = run_doc_extractor(text)
        doc_results.append({"file_name": a.filename, "data": parsed})

    tables = run_discrepancy_check(lc_data, doc_results)

    compliance_result = run_compliance_check(
        lc_data,
        tables,
        ucp_dir,
        None,
        supporting_paths
    )

    vr = ValidationResult(
        lc_id=lc.id,
        valid=(compliance_result.get("overall_status", "").lower() == "accepted"),
        summary=str(compliance_result),
        raw=str(compliance_result),
    )

    session.add(vr)

    lc.status = compliance_result.get("overall_status", lc.status)
    session.add(lc)

    await session.commit()
    await session.refresh(vr)

    return {"compliance_result": compliance_result}