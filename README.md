# 🔵 LinkedIn Profile Optimizer v2

Full-stack web app with:
- ✅ Email/Password Login & Register
- ✅ LinkedIn OAuth (Sign in with LinkedIn)
- ✅ Daily suggestions — what to post, when to apply, profile task of the day
- ✅ Analysis history (saved per user in SQLite)
- ✅ Profile score dashboard
- ✅ AI-powered profile analysis

---

## 📁 Project Structure

```
linkedin-optimizer-v2/
├── backend/
│   ├── main.py           ← All API routes (auth, analyze, daily, history)
│   ├── analyzer.py       ← NLP analysis engine
│   ├── daily_engine.py   ← Daily suggestions generator
│   ├── database.py       ← SQLite models (User, AnalysisHistory)
│   └── auth.py           ← JWT tokens, password hashing, LinkedIn OAuth
├── frontend/
│   ├── index.html        ← Main optimizer page (auth-aware)
│   ├── pages/
│   │   ├── login.html    ← Login + Register + LinkedIn OAuth
│   │   └── dashboard.html← Personal dashboard + daily suggestions
│   ├── css/style.css
│   └── js/
│       ├── app.js        ← Optimizer logic
│       └── auth-nav.js   ← Nav auth state + token injection
├── requirements.txt
└── README.md
```

---

## 🚀 Setup & Run (Mac)

### Step 1 — Install dependencies
```bash
cd linkedin-optimizer-v2
pip3 install -r requirements.txt
```

### Step 2 — Start backend
```bash
cd backend
python3 -m uvicorn main:app --reload
```
→ Runs at **http://localhost:8000**

### Step 3 — Start frontend (new terminal tab)
```bash
cd frontend
python3 -m http.server 5500
```
→ Open **http://localhost:5500**

---

## 👤 Feature 1 — Email Login & Register

1. Go to **http://localhost:5500/pages/login.html**
2. Click "Create Account" tab → fill name, email, password → submit
3. Automatically redirected to Dashboard
4. Next time: use "Sign In" tab

---

## 🔗 Feature 2 — LinkedIn OAuth Setup

LinkedIn OAuth requires a free Developer App:

### One-time setup (takes 5 minutes):
1. Go to **https://www.linkedin.com/developers/apps**
2. Click **"Create app"**
3. Fill in: App name (anything), LinkedIn Page (your own), Logo (any image)
4. Go to **Products** tab → Request **"Sign In with LinkedIn using OpenID Connect"**
5. Go to **Auth** tab → copy **Client ID** and **Client Secret**
6. Under "Authorized redirect URLs" add: `http://localhost:8000/auth/linkedin/callback`
7. Open `backend/auth.py` and paste:
   ```python
   LINKEDIN_CLIENT_ID     = "paste_client_id_here"
   LINKEDIN_CLIENT_SECRET = "paste_client_secret_here"
   ```
8. Restart backend → LinkedIn button now works!

**Until configured:** Email login works perfectly. LinkedIn button shows a helpful message.

---

## 📅 Feature 3 — Daily Suggestions

Available at **Dashboard** (http://localhost:5500/pages/dashboard.html) after login:

- **Today's Profile Task** — one specific improvement with time estimate and impact level
- **What to Post** — post hook idea, best time, format guide, content tip
- **When to Apply** — is today a good apply day? Best times, what to avoid
- **Weekly Goals** — 5 concrete goals for the week
- **Insight of the Day** — research-backed LinkedIn insight, rotates daily

Suggestions are personalised based on your profile data and score.

---

## ⏰ Feature 4 — Apply Timing Intelligence

The dashboard shows:
- ✅ **Best days to apply:** Tuesday, Wednesday, Thursday
- ✅ **Best time:** 8:00–10:00 AM
- ✅ **Why:** Research shows early Tue–Thu applications are reviewed 3× faster
- ✅ **Avoid:** Friday afternoon and weekends
- ✅ **Rule:** Apply within 48 hours of a job posting going live

---

## 🔌 API Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/auth/register` | No | Create account |
| POST | `/auth/login` | No | Login, get token |
| GET | `/auth/me` | Yes | Get current user |
| GET | `/auth/linkedin` | No | Start LinkedIn OAuth |
| GET | `/auth/linkedin/callback` | No | LinkedIn OAuth callback |
| POST | `/analyze` | Optional | Analyze profile |
| PUT | `/profile/update` | Yes | Update profile fields |
| GET | `/history` | Yes | Get analysis history |
| GET | `/daily` | Optional | Get daily suggestions |

---

## 🛠 Troubleshooting

**`pip3` not found:** Install Python from python.org — check "Add to PATH"

**Backend won't start:** Make sure you're inside the `backend/` folder

**LinkedIn button says "not configured":** Follow OAuth setup steps above — email login works in the meantime

**CORS error:** Use `python3 -m http.server 5500` for the frontend, not file:// directly

**Database errors:** Delete `backend/linkedin_optimizer.db` and restart — it recreates automatically
# LinkedIn-Profile-Optimizer
