from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from typing import List

from app.database import AsyncSessionLocal
from app.models import ValidationResult, LC


router = APIRouter(prefix="/validation", tags=["validation"])


# Dependency to get DB session
async def get_session():
    async with AsyncSessionLocal() as session:
        yield session


# ----------------------
# Create a validation result
# ----------------------
@router.post("/", response_model=dict)
async def create_validation(
    lc_id: int,
    valid: bool,
    summary: str,
    raw: str = "",
    session: AsyncSession = Depends(get_session),
):
    # check LC exists
    q = select(LC).where(LC.id == lc_id)
    res = await session.execute(q)
    lc = res.scalar_one_or_none()
    if not lc:
        raise HTTPException(status_code=404, detail="LC not found")

    vr = ValidationResult(
        lc_id=lc_id,
        valid=valid,
        summary=summary,
        raw=raw,
    )
    session.add(vr)
    await session.commit()
    await session.refresh(vr)
    return {"id": vr.id, "lc_id": vr.lc_id, "valid": vr.valid, "summary": vr.summary}


# ----------------------
# Get all validation results
# ----------------------
@router.get("/", response_model=List[ValidationResult])
async def list_validations(session: AsyncSession = Depends(get_session)):
    q = select(ValidationResult).order_by(ValidationResult.created_at.desc())
    res = await session.execute(q)
    validations = res.scalars().all()
    return validations


# ----------------------
# Get a single validation result
# ----------------------
@router.get("/{validation_id}", response_model=ValidationResult)
async def get_validation(
    validation_id: int = Path(...),
    session: AsyncSession = Depends(get_session),
):
    q = select(ValidationResult).where(ValidationResult.id == validation_id)
    res = await session.execute(q)
    vr = res.scalar_one_or_none()
    if not vr:
        raise HTTPException(status_code=404, detail="Validation not found")
    return vr


# ----------------------
# Update a validation result (PATCH)
# ----------------------
@router.patch("/{validation_id}", response_model=dict)
async def update_validation(
    validation_id: int,
    valid: bool | None = None,
    summary: str | None = None,
    raw: str | None = None,
    session: AsyncSession = Depends(get_session),
):
    q = select(ValidationResult).where(ValidationResult.id == validation_id)
    res = await session.execute(q)
    vr = res.scalar_one_or_none()
    if not vr:
        raise HTTPException(status_code=404, detail="Validation not found")

    if valid is not None:
        vr.valid = valid
    if summary is not None:
        vr.summary = summary
    if raw is not None:
        vr.raw = raw

    session.add(vr)
    await session.commit()
    await session.refresh(vr)
    return {"id": vr.id, "valid": vr.valid, "summary": vr.summary}


# ----------------------
# Delete a validation result
# ----------------------
@router.delete("/{validation_id}", response_model=dict)
async def delete_validation(
    validation_id: int,
    session: AsyncSession = Depends(get_session),
):
    q = select(ValidationResult).where(ValidationResult.id == validation_id)
    res = await session.execute(q)
    vr = res.scalar_one_or_none()
    if not vr:
        raise HTTPException(status_code=404, detail="Validation not found")
    await session.delete(vr)
    await session.commit()
    return {"deleted_id": validation_id, "message": "Validation deleted"}
