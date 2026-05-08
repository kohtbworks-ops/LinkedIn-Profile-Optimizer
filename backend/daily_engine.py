# daily_engine.py — Day-by-day suggestion generator
from datetime import datetime
import json

POST_TIMING = {
    0: {"day": "Monday",    "time": "8:00 – 9:00 AM",  "score": 3, "reason": "People check LinkedIn before their week starts. Career motivation content works best."},
    1: {"day": "Tuesday",   "time": "10:00 – 11:00 AM","score": 5, "reason": "Best day of the week. High recruiter + professional activity. Post anything here."},
    2: {"day": "Wednesday", "time": "12:00 – 1:00 PM", "score": 5, "reason": "Lunch-break browsing peak. Industry insights and how-to posts dominate."},
    3: {"day": "Thursday",  "time": "9:00 – 10:00 AM", "score": 4, "reason": "Second-best day. Recruiters and job seekers are most active. Career stories work well."},
    4: {"day": "Friday",    "time": "8:00 – 9:00 AM",  "score": 2, "reason": "Post before 10 AM only — engagement collapses after noon on Fridays."},
    5: {"day": "Saturday",  "time": "10:00 – 11:00 AM","score": 2, "reason": "Low volume but dedicated users. Niche content gets proportionally better engagement."},
    6: {"day": "Sunday",    "time": "6:00 – 8:00 PM",  "score": 3, "reason": "People prep for the week. Goal-setting and career prep content performs best."},
}

APPLY_TIMING = {
    "best_days": ["Tuesday", "Wednesday", "Thursday"],
    "best_time": "8:00 – 10:00 AM",
    "reason": "Applications submitted early Tue–Thu are reviewed 3× faster. Recruiters clear inbox Monday and shortlist from Tuesday.",
    "avoid": "Friday afternoon and weekends — your application gets buried under Monday's pile.",
    "within_hours": 48,
}

POST_IDEAS = [
    {"hook": "I learned something about {skill} that nobody talks about...", "type": "Insight post",   "format": "Hook → Story → Lesson → Question"},
    {"hook": "3 things I wish I knew before starting with {skill}",         "type": "List post",       "format": "Intro → 3 numbered points → CTA"},
    {"hook": "We failed our {skill} project. Here's what saved us.",        "type": "Story post",      "format": "Failure → Pivot → Outcome → Lesson"},
    {"hook": "Hot take: Most {skill} tutorials teach it completely wrong.",  "type": "Opinion post",    "format": "Bold claim → Why → What actually works"},
    {"hook": "I built something with {skill} in a weekend. Full breakdown:","type": "Tutorial post",   "format": "Steps + visuals → result → GitHub link"},
    {"hook": "Got rejected 12 times. Company 13 changed everything.",       "type": "Career story",    "format": "Low point → Actions → Turning point → Takeaway"},
    {"hook": "The uncomfortable truth about getting noticed on LinkedIn:",   "type": "Honest insight",  "format": "Myth → Reality → What actually works"},
    {"hook": "I asked 10 senior {role}s what they look for. Surprising:",   "type": "Research post",   "format": "Question → Answers → Patterns → Your take"},
    {"hook": "6 months ago I had zero connections. Today I have 3 offers.", "type": "Transformation",  "format": "Before → Actions taken → After → Tips"},
    {"hook": "Everyone talks about {skill}. Nobody talks about this part:", "type": "Niche insight",   "format": "Common view → Deeper truth → Example → CTA"},
]

PROFILE_TASKS = [
    {"task": "Rewrite your headline",         "detail": "Add your top 2 skills + a value statement. You have 220 chars — most people use only 60.", "time": "10 min", "impact": "High"},
    {"task": "Add 3 quantified achievements", "detail": "Find 3 bullets in your experience and add a number (%, revenue, time saved, team size).",    "time": "20 min", "impact": "High"},
    {"task": "Request 1 recommendation",      "detail": "Message your most recent manager. One specific recommendation beats ten generic ones.",       "time": "10 min", "impact": "High"},
    {"task": "Update your Featured section",  "detail": "Pin your best post, project link, or portfolio. It's the first thing profile visitors scroll to.", "time": "10 min", "impact": "High"},
    {"task": "Optimize your About opener",    "detail": "Your first 2 lines show WITHOUT clicking 'see more'. Make them your strongest hook.",          "time": "15 min", "impact": "High"},
    {"task": "Get 3 skill endorsements",      "detail": "Ask 3 colleagues to endorse your top skills. Endorsed skills rank higher in recruiter search.", "time": "5 min",  "impact": "Medium"},
    {"task": "Follow 5 target companies",     "detail": "Following companies puts their jobs in your feed. Recruiters see who follows them.",           "time": "5 min",  "impact": "Medium"},
    {"task": "Connect with 10 people in your target role", "detail": "Search your target title, filter by 2nd connections, send personalised notes.",   "time": "20 min", "impact": "High"},
    {"task": "Add a LinkedIn banner image",   "detail": "Create one on Canva with your name, role, and 2–3 keywords. It's prime visual real estate.",  "time": "20 min", "impact": "Medium"},
    {"task": "Turn on Open to Work (recruiter only)", "detail": "Set it to show ONLY to recruiters (not public if employed). Add specific job titles.", "time": "5 min",  "impact": "High"},
    {"task": "Engage with 5 industry posts",  "detail": "Comment something genuinely useful on 5 posts. Your profile is seen by their entire network.", "time": "15 min", "impact": "Medium"},
    {"task": "Customise your LinkedIn URL",   "detail": "Edit public profile → Customize URL → firstname-lastname. Then add it to your resume.",        "time": "3 min",  "impact": "Medium"},
    {"task": "Add a recent course or cert",   "detail": "Even free courses count. LinkedIn Learning certs appear directly on profile and signal growth.","time": "5 min",  "impact": "Medium"},
    {"task": "Update your profile photo",     "detail": "Professional headshot, good lighting, plain background. Photos = 21× more profile views.",     "time": "5 min",  "impact": "High"},
]

CONTENT_TIPS = [
    "Posts with images get 2× more comments. Add a screenshot, chart, or photo.",
    "End every post with a question — it boosts comments by 3×.",
    "Your first 2 lines decide if people click 'see more'. Make them impossible to skip.",
    "Tag max 3 people. Over-tagging kills LinkedIn reach.",
    "Posts between 150–300 words get the highest engagement rate.",
    "Use line breaks every 1–2 sentences. Long paragraphs kill mobile readability.",
    "Share failures — they get 5× more engagement than success stories.",
    "Native videos get 3× more reach than YouTube links. Upload directly.",
]

INSIGHTS = [
    "LinkedIn's algorithm rewards consistency over virality. One post a week for 3 months beats 10 in one week.",
    "Recruiters search by skills, not job titles. Make sure your top 5 skills are in your headline AND summary.",
    "The first 10 minutes after posting are critical. Reply to every comment — it signals LinkedIn to boost the post.",
    "Profiles that post weekly get 2× more profile views than silent profiles.",
    "Your summary's first 2 lines appear in search results. That's your most valuable LinkedIn real estate.",
    "50% of hires come from the first 25% of applicants. Apply early or don't apply.",
    "A warm intro converts 5× better than a cold application. Use your network first.",
]


class DailyEngine:
    def __init__(self, user: dict):
        self.name        = user.get("name", "there")
        self.skills      = user.get("skills", "")
        self.score       = user.get("last_score", 0)
        self.target_role = user.get("target_role", "professional")
        self.now         = datetime.now()
        self.weekday     = self.now.weekday()
        self.day_of_year = self.now.timetuple().tm_yday

    def generate(self) -> dict:
        return {
            "date":                self.now.strftime("%A, %B %d %Y"),
            "greeting":           self._greeting(),
            "profile_task":       self._profile_task(),
            "post_suggestion":    self._post_suggestion(),
            "apply_suggestion":   self._apply_suggestion(),
            "weekly_goals":       self._weekly_goals(),
            "insight":            INSIGHTS[self.day_of_year % len(INSIGHTS)],
        }

    def _greeting(self):
        h = self.now.hour
        period = "Good morning" if h < 12 else "Good afternoon" if h < 17 else "Good evening"
        if self.score < 40:
            note = "Your profile needs attention — let's fix that today."
        elif self.score < 70:
            note = "Your profile is building momentum. Keep going!"
        else:
            note = "Your profile is strong. Focus on visibility today."
        return f"{period}, {self.name.split()[0]}! {note}"

    def _profile_task(self):
        task = PROFILE_TASKS[self.day_of_year % len(PROFILE_TASKS)]
        priority = "🔴 Critical" if self.score < 40 else "🟡 Important" if self.score < 70 else "🟢 Enhancement"
        return {**task, "priority": priority}

    def _post_suggestion(self):
        timing = POST_TIMING[self.weekday]
        idea   = POST_IDEAS[self.day_of_year % len(POST_IDEAS)]
        skills = [s.strip() for s in self.skills.split(",") if s.strip()]
        skill  = skills[0].title() if skills else "your field"
        hook   = idea["hook"].replace("{skill}", skill).replace("{role}", self.target_role or "professional")
        tip    = CONTENT_TIPS[self.day_of_year % len(CONTENT_TIPS)]

        return {
            "best_day_to_post": timing["day"],
            "best_time":        timing["time"],
            "post_quality_score": timing["score"],   # out of 5
            "timing_reason":    timing["reason"],
            "is_good_day":      self.weekday in [1, 2, 3],
            "idea": {"hook": hook, "type": idea["type"], "format": idea["format"]},
            "content_tip":      tip,
        }

    def _apply_suggestion(self):
        is_best = self.weekday in [1, 2, 3]
        today   = POST_TIMING[self.weekday]["day"]
        return {
            "is_best_apply_day": is_best,
            "today":             today,
            "best_days":         APPLY_TIMING["best_days"],
            "best_time":         APPLY_TIMING["best_time"],
            "reason":            APPLY_TIMING["reason"],
            "avoid_tip":         APPLY_TIMING["avoid"],
            "apply_within":      f"Apply within {APPLY_TIMING['within_hours']} hours of a posting going live.",
            "urgency_message":   "🟢 Great day to apply! Send those applications now." if is_best else f"🟡 {today} is okay for applying. Tue–Thu mornings give the best response rates.",
        }

    def _weekly_goals(self):
        days_left = 6 - self.weekday
        return [
            f"Apply to {max(3, days_left * 2)} jobs before Sunday",
            "Make 1 post this week (aim for Tue/Wed/Thu)",
            "Send 5 personalised connection requests",
            "Complete today's profile improvement task",
            "Engage with 5 posts in your industry",
        ]
