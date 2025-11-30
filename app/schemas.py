# app/schemas.py
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

# ---------------------
# User Schemas
# ---------------------
class UserCreate(BaseModel):
    username: str
    password: str
    role: str
    full_name: Optional[str] = None

class UserRead(BaseModel):
    id: int
    username: str
    full_name: Optional[str]
    is_admin: bool
    role: Optional[str]

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[str] = None
    is_admin: Optional[bool] = None


# ---------------------
# LC Schemas
# ---------------------
class LCCreate(BaseModel):
    lc_no: str

class LCRead(BaseModel):
    id: int
    lc_no: str
    status: Optional[str]
    extracted_json: Optional[str]
    created_at: datetime

class LCUpdate(BaseModel):
    lc_no: Optional[str] = None
    status: Optional[str] = None
    extracted_json: Optional[str] = None


# ---------------------
# Attachment Schemas
# ---------------------
class AttachmentCreate(BaseModel):
    lc_id: int
    filename: str
    filepath: str

class AttachmentRead(BaseModel):
    id: int
    lc_id: int
    filename: str
    filepath: str
    uploaded_at: datetime


# ---------------------
# UCP Document Schemas
# ---------------------
class UCPDocumentCreate(BaseModel):
    name: str
    description: Optional[str] = None
    filepath: str
    active: Optional[bool] = False

class UCPDocumentRead(BaseModel):
    id: int
    name: str
    description: Optional[str]
    filepath: str
    active: bool
    uploaded_at: datetime

class UCPDocumentUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    active: Optional[bool] = None


# ---------------------
# Validation Result Schemas
# ---------------------
class ValidationResultCreate(BaseModel):
    lc_id: int
    valid: bool
    summary: str
    raw: Optional[str] = None

class ValidationResultRead(BaseModel):
    id: int
    lc_id: int
    valid: bool
    summary: str
    raw: Optional[str]
    created_at: datetime
