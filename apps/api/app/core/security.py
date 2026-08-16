from datetime import datetime, timedelta
from typing import Any, Union
from jose import jwt
from passlib.context import CryptContext
import os

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-for-local-dev-only")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7 # 7 days

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(subject: Union[str, Any], expires_delta: timedelta = None) -> str:
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode = {"exp": expire, "sub": str(subject)}
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

from cryptography.fernet import Fernet
import logging

logger = logging.getLogger(__name__)

# Master key for DB encryption
_ENCRYPTION_KEY = os.environ.get("MASTER_ENCRYPTION_KEY", Fernet.generate_key().decode('utf-8'))
_fernet = Fernet(_ENCRYPTION_KEY.encode('utf-8'))

def encrypt_api_key(api_key: str) -> str:
    if not api_key:
        return ""
    try:
        return _fernet.encrypt(api_key.encode('utf-8')).decode('utf-8')
    except Exception as e:
        logger.error(f"Failed to encrypt API key: {e}")
        return ""

def decrypt_api_key(encrypted_key: str) -> str:
    if not encrypted_key:
        return ""
    try:
        return _fernet.decrypt(encrypted_key.encode('utf-8')).decode('utf-8')
    except Exception as e:
        logger.error(f"Failed to decrypt API key: {e}")
        return ""
