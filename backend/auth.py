# auth.py — JWT + password hashing + LinkedIn OAuth helpers
from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from database import get_db, User

# ── Config ──────────────────────────────────────────────────
SECRET_KEY  = "linkedin-optimizer-super-secret-2024-change-in-prod"
ALGORITHM   = "HS256"
TOKEN_HOURS = 24 * 7   # 7-day sessions

# ── LinkedIn OAuth App credentials ──────────────────────────
# HOW TO GET THESE (free):
#  1. Go to https://www.linkedin.com/developers/apps
#  2. Click "Create app"
#  3. Fill in app name, LinkedIn page, logo
#  4. Products → Request "Sign In with LinkedIn using OpenID Connect"
#  5. Auth tab → copy Client ID & Client Secret
#  6. Add redirect URL: http://localhost:8000/auth/linkedin/callback
LINKEDIN_CLIENT_ID     = "YOUR_LINKEDIN_CLIENT_ID"      # ← paste here
LINKEDIN_CLIENT_SECRET = "YOUR_LINKEDIN_CLIENT_SECRET"  # ← paste here
LINKEDIN_REDIRECT_URI  = "http://localhost:8000/auth/linkedin/callback"

LINKEDIN_AUTH_URL  = "https://www.linkedin.com/oauth/v2/authorization"
LINKEDIN_TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"
LINKEDIN_USERINFO  = "https://api.linkedin.com/v2/userinfo"   # OpenID Connect

# ── Password ─────────────────────────────────────────────────
pwd_ctx  = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer(auto_error=False)


def hash_password(pw: str) -> str:
    return pwd_ctx.hash(pw)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_ctx.verify(plain, hashed)


def create_token(user_id: int) -> str:
    payload = {
        "user_id": user_id,
        "exp": datetime.utcnow() + timedelta(hours=TOKEN_HOURS)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str):
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None


# ── FastAPI dependencies ──────────────────────────────────────
def get_current_user(
    creds: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    if not creds:
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = decode_token(creds.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = db.query(User).filter(User.id == payload["user_id"]).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


def get_optional_user(
    creds: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    if not creds:
        return None
    payload = decode_token(creds.credentials)
    if not payload:
        return None
    return db.query(User).filter(User.id == payload["user_id"]).first()
