# ============================================================
# main.py — LinkedIn Profile Optimizer API (v2)
# Features: Email auth, LinkedIn OAuth, Daily suggestions,
#           Profile analysis, History, Apply timing
# ============================================================

from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
import httpx, json

from database import create_tables, get_db, User, AnalysisHistory
from auth import (hash_password, verify_password, create_token,
                  get_current_user, get_optional_user,
                  LINKEDIN_CLIENT_ID, LINKEDIN_CLIENT_SECRET,
                  LINKEDIN_REDIRECT_URI, LINKEDIN_AUTH_URL,
                  LINKEDIN_TOKEN_URL, LINKEDIN_USERINFO)
from analyzer import LinkedInAnalyzer
from daily_engine import DailyEngine

# ── App setup ───────────────────────────────────────────────
app = FastAPI(title="LinkedIn Optimizer API v2", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create DB tables on startup
@app.on_event("startup")
def startup():
    create_tables()


# ── Pydantic schemas ─────────────────────────────────────────

class RegisterInput(BaseModel):
    name: str
    email: EmailStr
    password: str

class LoginInput(BaseModel):
    email: EmailStr
    password: str

class ProfileInput(BaseModel):
    name: str
    headline: str
    summary: str
    skills: str
    experience: Optional[str] = ""
    resume_text: Optional[str] = ""
    target_role: Optional[str] = ""

class ProfileUpdateInput(BaseModel):
    headline:    Optional[str] = None
    summary:     Optional[str] = None
    skills:      Optional[str] = None
    target_role: Optional[str] = None
    industry:    Optional[str] = None


# ════════════════════════════════════════════════════════════
# AUTH ROUTES
# ════════════════════════════════════════════════════════════

@app.get("/")
def root():
    return {"status": "running", "version": "2.0.0"}


@app.post("/auth/register")
def register(body: RegisterInput, db: Session = Depends(get_db)):
    """Register with email + password"""
    # Check duplicate email
    existing = db.query(User).filter(User.email == body.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        name=body.name,
        email=body.email,
        hashed_password=hash_password(body.password),
        is_oauth=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_token(user.id)
    return {
        "token": token,
        "user": _user_dict(user),
        "message": "Account created successfully"
    }


@app.post("/auth/login")
def login(body: LoginInput, db: Session = Depends(get_db)):
    """Login with email + password"""
    user = db.query(User).filter(User.email == body.email).first()
    if not user or not user.hashed_password:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    # Update last login
    user.last_login = datetime.utcnow()
    db.commit()

    token = create_token(user.id)
    return {"token": token, "user": _user_dict(user)}


@app.get("/auth/me")
def get_me(current_user: User = Depends(get_current_user)):
    """Get current logged-in user info"""
    return {"user": _user_dict(current_user)}


# ════════════════════════════════════════════════════════════
# LINKEDIN OAUTH ROUTES
# ════════════════════════════════════════════════════════════

@app.get("/auth/linkedin")
def linkedin_login():
    """
    Step 1: Redirect user to LinkedIn login page.
    Frontend calls this endpoint → we redirect to LinkedIn.

    NOTE: You need to set up a LinkedIn Developer App first:
    1. Go to https://www.linkedin.com/developers/apps
    2. Create app → get Client ID & Secret
    3. Add redirect URI: http://localhost:8000/auth/linkedin/callback
    4. Paste credentials in auth.py

    Until credentials are set, this returns the auth URL for testing.
    """
    if LINKEDIN_CLIENT_ID == "YOUR_LINKEDIN_CLIENT_ID":
        # Return demo mode response when no credentials set
        return {
            "demo_mode": True,
            "message": "LinkedIn OAuth not configured yet. See auth.py for setup instructions.",
            "setup_url": "https://www.linkedin.com/developers/apps"
        }

    params = (
        f"?response_type=code"
        f"&client_id={LINKEDIN_CLIENT_ID}"
        f"&redirect_uri={LINKEDIN_REDIRECT_URI}"
        f"&scope=openid%20profile%20email"
        f"&state=linkedin_oauth_state"
    )
    return RedirectResponse(LINKEDIN_AUTH_URL + params)


@app.get("/auth/linkedin/callback")
async def linkedin_callback(code: str, db: Session = Depends(get_db)):
    """
    Step 2: LinkedIn redirects here with an auth code.
    We exchange it for a token, fetch user info, log them in.
    """
    async with httpx.AsyncClient() as client:
        # Exchange code for access token
        token_resp = await client.post(LINKEDIN_TOKEN_URL, data={
            "grant_type":    "authorization_code",
            "code":          code,
            "redirect_uri":  LINKEDIN_REDIRECT_URI,
            "client_id":     LINKEDIN_CLIENT_ID,
            "client_secret": LINKEDIN_CLIENT_SECRET,
        })
        token_data = token_resp.json()

        if "access_token" not in token_data:
            raise HTTPException(status_code=400, detail="LinkedIn auth failed. Check your app credentials.")

        access_token = token_data["access_token"]

        # Fetch user profile from LinkedIn OpenID Connect
        profile_resp = await client.get(
            LINKEDIN_USERINFO,
            headers={"Authorization": f"Bearer {access_token}"}
        )
        profile = profile_resp.json()

    # Extract user info from LinkedIn response
    linkedin_id = profile.get("sub", "")
    name        = profile.get("name", profile.get("given_name", "LinkedIn User"))
    email       = profile.get("email", f"{linkedin_id}@linkedin.local")
    avatar      = profile.get("picture", None)

    # Find or create user
    user = db.query(User).filter(User.linkedin_id == linkedin_id).first()
    if not user:
        # Check by email as fallback
        user = db.query(User).filter(User.email == email).first()

    if not user:
        user = User(
            name=name, email=email,
            linkedin_id=linkedin_id,
            linkedin_token=access_token,
            avatar_url=avatar,
            is_oauth=True,
        )
        db.add(user)
    else:
        user.linkedin_token = access_token
        user.avatar_url = avatar
        user.last_login = datetime.utcnow()

    db.commit()
    db.refresh(user)

    token = create_token(user.id)

    # Redirect to frontend with token in URL
    # Frontend reads this and stores it in localStorage
    return RedirectResponse(
        f"http://localhost:5500/pages/dashboard.html?token={token}&name={name}"
    )


# ════════════════════════════════════════════════════════════
# PROFILE ROUTES
# ════════════════════════════════════════════════════════════

@app.post("/analyze")
def analyze_profile(
    profile: ProfileInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_optional_user)
):
    """Analyze profile — works for guests and logged-in users"""
    analyzer = LinkedInAnalyzer(profile)
    result   = analyzer.run_full_analysis()

    # If logged in — save to history and update user profile
    if current_user:
        # Save score on user record
        current_user.last_score  = result["profile_score"]
        current_user.headline    = profile.headline
        current_user.summary     = profile.summary
        current_user.skills      = profile.skills
        current_user.target_role = profile.target_role
        db.commit()

        # Save history entry
        history = AnalysisHistory(
            user_id=current_user.id,
            score=result["profile_score"],
            result_json=json.dumps(result),
        )
        db.add(history)
        db.commit()

    return result


@app.put("/profile/update")
def update_profile(
    body: ProfileUpdateInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update stored profile fields"""
    if body.headline    is not None: current_user.headline    = body.headline
    if body.summary     is not None: current_user.summary     = body.summary
    if body.skills      is not None: current_user.skills      = body.skills
    if body.target_role is not None: current_user.target_role = body.target_role
    if body.industry    is not None: current_user.industry    = body.industry
    db.commit()
    return {"message": "Profile updated", "user": _user_dict(current_user)}


@app.get("/history")
def get_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get analysis history for current user"""
    rows = (
        db.query(AnalysisHistory)
        .filter(AnalysisHistory.user_id == current_user.id)
        .order_by(AnalysisHistory.created_at.desc())
        .limit(10)
        .all()
    )
    return {
        "history": [
            {
                "id":         r.id,
                "score":      r.score,
                "created_at": r.created_at.strftime("%d %b %Y, %I:%M %p"),
                "result":     json.loads(r.result_json),
            }
            for r in rows
        ]
    }


# ════════════════════════════════════════════════════════════
# DAILY SUGGESTIONS ROUTE
# ════════════════════════════════════════════════════════════

@app.get("/daily")
def daily_suggestions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_optional_user)
):
    """
    Returns personalised daily suggestions:
    - What profile change to make today
    - When & what to post on LinkedIn
    - Whether today is a good day to apply for jobs
    """
    if current_user:
        user_data = {
            "name":        current_user.name,
            "skills":      current_user.skills or "",
            "last_score":  current_user.last_score or 0,
            "target_role": current_user.target_role or "",
            "industry":    current_user.industry or "general",
        }
    else:
        # Guest — return generic suggestions
        user_data = {
            "name": "there", "skills": "", "last_score": 0,
            "target_role": "", "industry": "general"
        }

    engine = DailyEngine(user_data)
    return engine.generate()


# ════════════════════════════════════════════════════════════
# HELPER
# ════════════════════════════════════════════════════════════

def _user_dict(user: User) -> dict:
    return {
        "id":          user.id,
        "name":        user.name,
        "email":       user.email,
        "avatar_url":  user.avatar_url,
        "is_oauth":    user.is_oauth,
        "last_score":  user.last_score,
        "headline":    user.headline,
        "skills":      user.skills,
        "target_role": user.target_role,
        "created_at":  user.created_at.strftime("%d %b %Y"),
    }
