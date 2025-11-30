# app/utils/security.py
import hashlib
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

def safe_password(password: str) -> str:
    """Convert password into fixed-length SHA256 hex string."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def get_password_hash(password: str) -> str:
    """Hash SHA256(password) with argon2/bcrypt."""
    password = safe_password(password)
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    plain_password = safe_password(plain_password)
    return pwd_context.verify(plain_password, hashed_password)
