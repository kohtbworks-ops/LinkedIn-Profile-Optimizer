# ============================================================
# LinkedIn Analyzer - NLP Processing Module
# ============================================================
# This module does all the heavy lifting:
#   - Scoring algorithm
#   - Keyword analysis (TF-IDF style)
#   - Headline suggestions
#   - Summary rewrites
#   - Skill gap detection
# ============================================================

import re
import math
from collections import Counter
from typing import List, Dict

# ---- Master keyword database ----
# These are the keywords recruiters and ATS systems look for
TRENDING_KEYWORDS = {
    "technology": [
        "python", "javascript", "react", "node.js", "sql", "nosql", "mongodb",
        "postgresql", "aws", "azure", "gcp", "docker", "kubernetes", "ci/cd",
        "machine learning", "deep learning", "nlp", "computer vision", "tensorflow",
        "pytorch", "scikit-learn", "data science", "data engineering", "api",
        "rest api", "graphql", "microservices", "devops", "linux", "git",
        "agile", "scrum", "typescript", "java", "c++", "golang", "rust",
        "spark", "hadoop", "airflow", "tableau", "power bi", "excel",
        "blockchain", "cybersecurity", "cloud computing", "llm", "generative ai"
    ],
    "business": [
        "leadership", "strategy", "business development", "stakeholder management",
        "project management", "product management", "digital transformation",
        "revenue growth", "cost optimization", "p&l", "go-to-market",
        "cross-functional", "team management", "budget management",
        "client relations", "negotiation", "sales", "marketing",
        "market research", "competitive analysis", "kpi", "okr",
        "process improvement", "six sigma", "lean", "change management"
    ],
    "soft_skills": [
        "communication", "problem solving", "critical thinking",
        "collaboration", "adaptability", "innovation", "creativity",
        "time management", "attention to detail", "analytical",
        "results-driven", "self-motivated", "team player",
        "mentoring", "coaching", "presentation skills"
    ]
}

# All keywords in a flat list for easy searching
ALL_KEYWORDS = []
for category_keywords in TRENDING_KEYWORDS.values():
    ALL_KEYWORDS.extend(category_keywords)

# ---- Strong action verbs for bullet points ----
ACTION_VERBS = [
    "Led", "Developed", "Designed", "Built", "Implemented", "Architected",
    "Optimized", "Increased", "Reduced", "Managed", "Delivered", "Launched",
    "Improved", "Collaborated", "Mentored", "Scaled", "Automated", "Analyzed",
    "Created", "Drove", "Spearheaded", "Achieved", "Streamlined", "Deployed"
]

# ---- Headline templates by role ----
HEADLINE_TEMPLATES = {
    "software": [
        "{role} | {skill1} & {skill2} | Building scalable solutions",
        "Full Stack {role} | {skill1} • {skill2} • {skill3}",
        "{role} @ {company_placeholder} | Passionate about {skill1} & system design"
    ],
    "data": [
        "Data {role} | {skill1} | Turning data into decisions",
        "{role} | ML & {skill1} | Building intelligent systems",
        "Data {role} specializing in {skill1} & {skill2}"
    ],
    "product": [
        "Product {role} | Building user-centric products | {skill1}",
        "{role} | 0→1 Product Building | {skill1} & {skill2}",
        "Senior {role} driving {skill1} & growth strategy"
    ],
    "marketing": [
        "{role} | Growth & {skill1} | Data-driven marketing",
        "Digital Marketing {role} | SEO • {skill1} • Content",
        "{role} specializing in {skill1} & brand strategy"
    ],
    "general": [
        "{role} | {skill1} & {skill2} | Open to opportunities",
        "Experienced {role} | {skill1} • {skill2} • {skill3}",
        "{role} delivering results through {skill1} & innovation"
    ]
}

# ---- Summary templates ----
SUMMARY_TEMPLATES = [
    """{hook}

With {experience_hint} experience in {domain}, I specialize in {skill_str}. {achievement_sentence}

I thrive in {work_style} environments where I can {value_add}. {closing}

📍 {open_to}""",

    """🚀 {hook}

💡 What I do: {skill_str}
📈 Impact: {achievement_sentence}  
🎯 Focus: {value_add}

{closing}

Let's connect if you're working on {domain} challenges!""",

    """{hook}

Throughout my career, I've developed expertise in {skill_str}. {achievement_sentence}

My approach: {value_add}.

{closing}

Open to {open_to}."""
]


class LinkedInAnalyzer:
    """
    Main analyzer class. Takes a ProfileInput object and
    produces a comprehensive optimization report.
    """

    def __init__(self, profile):
        self.name = profile.name.strip()
        self.headline = profile.headline.strip()
        self.summary = profile.summary.strip()
        self.skills_raw = profile.skills.strip()
        self.experience = profile.experience.strip() if profile.experience else ""
        self.resume_text = profile.resume_text.strip() if profile.resume_text else ""
        self.target_role = profile.target_role.strip() if profile.target_role else ""

        # Parse skills into a list
        self.skills_list = [s.strip().lower() for s in self.skills_raw.split(",") if s.strip()]

        # Combine all text for keyword analysis
        self.full_text = f"{self.headline} {self.summary} {self.skills_raw} {self.experience} {self.resume_text}".lower()

    # ================================================================
    # MAIN ENTRY POINT
    # ================================================================
    def run_full_analysis(self) -> dict:
        """Runs all analysis steps and returns a combined result"""
        score_breakdown = self.calculate_score()
        return {
            "profile_score": score_breakdown["total"],
            "score_breakdown": score_breakdown["breakdown"],
            "improved_headline": self.suggest_headline(),
            "improved_summary": self.rewrite_summary(),
            "keyword_analysis": self.analyze_keywords(),
            "skill_suggestions": self.suggest_skills(),
            "missing_keywords": self.find_missing_keywords(),
            "ats_tips": self.generate_ats_tips(),
            "general_tips": self.generate_general_tips()
        }

    # ================================================================
    # 1. SCORING ALGORITHM
    # ================================================================
    def calculate_score(self) -> dict:
        """
        Scores the profile out of 100 across multiple dimensions.
        Each dimension has a max score — we add them all up.
        """
        breakdown = {}

        # --- Headline score (max 20) ---
        hl_score = 0
        if len(self.headline) > 10:
            hl_score += 5                           # has a headline
        if len(self.headline) >= 40:
            hl_score += 5                           # reasonable length
        if any(char in self.headline for char in ["|", "•", "&", "-"]):
            hl_score += 5                           # has separators (structured)
        # Check if headline contains keywords
        hl_lower = self.headline.lower()
        if any(kw in hl_lower for kw in ALL_KEYWORDS):
            hl_score += 5                           # contains industry keywords
        breakdown["headline"] = {"score": hl_score, "max": 20}

        # --- Summary score (max 25) ---
        sum_score = 0
        word_count = len(self.summary.split())
        if word_count >= 50:
            sum_score += 5
        if word_count >= 120:
            sum_score += 5                          # good length
        if word_count >= 200:
            sum_score += 5                          # detailed
        # Check for numbers/metrics
        if re.search(r'\d+%|\d+\+|\d+ years|\$\d+', self.summary):
            sum_score += 5                          # has quantified impact
        # Check for action verbs
        if any(verb.lower() in self.summary.lower() for verb in ACTION_VERBS):
            sum_score += 5
        breakdown["summary"] = {"score": sum_score, "max": 25}

        # --- Skills score (max 20) ---
        sk_score = 0
        if len(self.skills_list) >= 3:
            sk_score += 5
        if len(self.skills_list) >= 7:
            sk_score += 5
        if len(self.skills_list) >= 12:
            sk_score += 5
        # Check if skills match known keywords
        matched = sum(1 for s in self.skills_list if any(kw in s for kw in ALL_KEYWORDS))
        if matched >= 3:
            sk_score += 5
        breakdown["skills"] = {"score": sk_score, "max": 20}

        # --- Keyword density score (max 20) ---
        kw_score = 0
        found_keywords = [kw for kw in ALL_KEYWORDS if kw in self.full_text]
        unique_count = len(set(found_keywords))
        if unique_count >= 3:
            kw_score += 5
        if unique_count >= 8:
            kw_score += 5
        if unique_count >= 15:
            kw_score += 5
        if unique_count >= 25:
            kw_score += 5
        breakdown["keywords"] = {"score": kw_score, "max": 20}

        # --- Experience/Resume score (max 15) ---
        exp_score = 0
        exp_text = f"{self.experience} {self.resume_text}"
        if len(exp_text.strip()) > 50:
            exp_score += 5
        if re.search(r'\d+', exp_text):            # contains numbers
            exp_score += 5
        if any(verb.lower() in exp_text.lower() for verb in ACTION_VERBS):
            exp_score += 5
        breakdown["experience"] = {"score": exp_score, "max": 15}

        total = sum(v["score"] for v in breakdown.values())
        return {"total": total, "breakdown": breakdown}

    # ================================================================
    # 2. HEADLINE SUGGESTIONS
    # ================================================================
    def suggest_headline(self) -> dict:
        """Generate 3 improved headline options"""
        # Detect role category from text
        category = self._detect_role_category()
        templates = HEADLINE_TEMPLATES.get(category, HEADLINE_TEMPLATES["general"])

        # Extract top skills for templates
        top_skills = self._get_top_skills()
        s1 = top_skills[0] if len(top_skills) > 0 else "Technology"
        s2 = top_skills[1] if len(top_skills) > 1 else "Innovation"
        s3 = top_skills[2] if len(top_skills) > 2 else "Strategy"

        # Try to extract role from existing headline
        role = self._extract_role_from_headline()

        suggestions = []
        for template in templates[:3]:
            suggestion = template.format(
                role=role,
                skill1=s1.title(),
                skill2=s2.title(),
                skill3=s3.title(),
                company_placeholder="[Company]"
            )
            suggestions.append(suggestion)

        # Analysis of current headline
        issues = []
        if len(self.headline) < 30:
            issues.append("Too short — LinkedIn allows 220 characters, use them!")
        if not any(char in self.headline for char in ["|", "•", "—"]):
            issues.append("Add separators (|, •) to make it scannable")
        if not any(kw in self.headline.lower() for kw in ALL_KEYWORDS):
            issues.append("No industry keywords found — recruiters won't find you")
        if len(self.headline.split()) < 5:
            issues.append("Add your specialization or value proposition")

        return {
            "original": self.headline,
            "suggestions": suggestions,
            "issues": issues if issues else ["Your headline looks decent! Consider A/B testing these options."],
            "character_count": len(self.headline),
            "max_characters": 220
        }

    # ================================================================
    # 3. SUMMARY REWRITE
    # ================================================================
    def rewrite_summary(self) -> dict:
        """Generate an improved summary/about section"""
        top_skills = self._get_top_skills()
        skill_str = ", ".join(s.title() for s in top_skills[:4]) if top_skills else "your core skills"
        role = self._extract_role_from_headline()
        category = self._detect_role_category()

        # Build template variables
        domain_map = {
            "software": "software engineering & product development",
            "data": "data science & analytics",
            "product": "product management & strategy",
            "marketing": "digital marketing & growth",
            "general": "my field"
        }
        domain = domain_map.get(category, "my field")

        # Detect experience level hint
        years_match = re.search(r'(\d+)\s*\+?\s*years?', self.full_text, re.IGNORECASE)
        experience_hint = f"{years_match.group(1)}+ years" if years_match else "several years of"

        hook = f"I'm {self.name}, a {role} who believes great {category if category != 'general' else 'work'} starts with understanding the problem deeply."

        achievement_sentence = "I've consistently delivered results that matter to the business."
        if re.search(r'\d+%', self.full_text):
            nums = re.findall(r'(\d+)%', self.full_text)
            achievement_sentence = f"I've driven measurable impact — including improvements of {nums[0]}%+ in key metrics."

        work_style = "fast-paced, collaborative"
        value_add = f"combine technical expertise in {skill_str} with clear communication"
        closing = f"I'm currently exploring new opportunities in {self.target_role if self.target_role else role + ' roles'}."
        open_to = self.target_role if self.target_role else f"exciting {category} opportunities"

        # Pick a template
        template = SUMMARY_TEMPLATES[0]
        improved = template.format(
            hook=hook,
            experience_hint=experience_hint,
            domain=domain,
            skill_str=skill_str,
            achievement_sentence=achievement_sentence,
            work_style=work_style,
            value_add=value_add,
            closing=closing,
            open_to=open_to
        )

        # Analysis of current summary
        issues = []
        word_count = len(self.summary.split())
        if word_count < 50:
            issues.append(f"Too short ({word_count} words) — aim for 150-300 words")
        if not re.search(r'\d+', self.summary):
            issues.append("Add quantified achievements (numbers, percentages, revenue)")
        if self.summary.lower().startswith("i am") or self.summary.lower().startswith("i'm"):
            issues.append("Don't start with 'I am' — hook the reader with value first")
        if "passionate" in self.summary.lower():
            issues.append("Avoid overused words like 'passionate' — show, don't tell")
        if "guru" in self.summary.lower() or "ninja" in self.summary.lower():
            issues.append("Avoid title clichés like 'guru' or 'ninja'")

        return {
            "original": self.summary,
            "improved": improved,
            "word_count_original": word_count,
            "word_count_improved": len(improved.split()),
            "issues": issues if issues else ["Summary structure looks reasonable — see improved version below"],
            "writing_tips": [
                "Start with a compelling hook about the value you provide",
                "Use 2-3 short paragraphs instead of one large block",
                "Include specific metrics and achievements",
                "End with a clear call to action",
                "Use emojis sparingly (1-2 max) to add visual interest"
            ]
        }

    # ================================================================
    # 4. KEYWORD ANALYSIS (TF-IDF Style)
    # ================================================================
    def analyze_keywords(self) -> dict:
        """Analyze keyword usage and density"""
        # Count keyword occurrences
        keyword_counts = {}
        for kw in ALL_KEYWORDS:
            count = self.full_text.count(kw)
            if count > 0:
                keyword_counts[kw] = count

        # Sort by frequency
        sorted_kws = sorted(keyword_counts.items(), key=lambda x: x[1], reverse=True)
        top_10 = sorted_kws[:10]

        # Calculate keyword density
        total_words = len(self.full_text.split())
        densities = []
        for kw, count in top_10:
            density = round((count / total_words) * 100, 2) if total_words > 0 else 0
            densities.append({
                "keyword": kw.title(),
                "count": count,
                "density_percent": density
            })

        # Categorize found keywords
        categorized = {"technology": [], "business": [], "soft_skills": []}
        for kw, _ in sorted_kws:
            for cat, cat_kws in TRENDING_KEYWORDS.items():
                if kw in cat_kws:
                    categorized[cat].append(kw.title())
                    break

        return {
            "total_keywords_found": len(keyword_counts),
            "top_keywords": densities,
            "by_category": categorized,
            "keyword_richness": self._rate_keyword_richness(len(keyword_counts))
        }

    # ================================================================
    # 5. SKILL RECOMMENDATIONS
    # ================================================================
    def suggest_skills(self) -> dict:
        """Recommend skills based on role detection"""
        category = self._detect_role_category()
        current_skills_lower = [s.lower() for s in self.skills_list]

        # Role-specific skill recommendations
        role_skills = {
            "software": [
                "Python", "JavaScript", "React", "Node.js", "Docker",
                "AWS", "System Design", "REST API", "Git", "SQL",
                "Microservices", "CI/CD", "Agile", "TypeScript"
            ],
            "data": [
                "Python", "SQL", "Machine Learning", "Pandas", "NumPy",
                "TensorFlow", "Tableau", "Power BI", "Statistics",
                "Data Visualization", "Spark", "Airflow", "Scikit-learn"
            ],
            "product": [
                "Product Strategy", "Roadmapping", "Agile", "Scrum",
                "User Research", "A/B Testing", "Data Analysis", "SQL",
                "Wireframing", "Figma", "Stakeholder Management", "OKRs"
            ],
            "marketing": [
                "SEO/SEM", "Google Analytics", "Content Marketing",
                "Social Media Marketing", "Email Marketing", "HubSpot",
                "A/B Testing", "Copywriting", "Brand Strategy", "CRM"
            ],
            "general": [
                "Project Management", "Microsoft Office", "Communication",
                "Data Analysis", "Problem Solving", "Team Leadership",
                "Strategic Planning", "Budget Management"
            ]
        }

        recommended = role_skills.get(category, role_skills["general"])

        # Find skills not already listed
        missing = [s for s in recommended if s.lower() not in current_skills_lower]
        already_have = [s for s in recommended if s.lower() in current_skills_lower]

        return {
            "current_skill_count": len(self.skills_list),
            "recommended_additions": missing[:8],          # top 8 missing
            "already_strong": already_have[:5],
            "optimal_skill_count": "15-25 skills recommended by LinkedIn algorithm",
            "tips": [
                "LinkedIn recommends 5+ skills for 17x more views",
                "Get skills endorsed by colleagues for credibility",
                "List skills in order of relevance to your target role",
                "Take LinkedIn skill assessments to get verified badges"
            ]
        }

    # ================================================================
    # 6. MISSING KEYWORD DETECTION
    # ================================================================
    def find_missing_keywords(self) -> dict:
        """Find high-value keywords missing from the profile"""
        category = self._detect_role_category()

        # Category-specific must-have keywords
        must_have = {
            "software": ["full stack", "api", "cloud", "agile", "git", "testing"],
            "data": ["machine learning", "data analysis", "sql", "visualization", "python"],
            "product": ["product management", "roadmap", "agile", "user research", "kpi"],
            "marketing": ["seo", "content marketing", "analytics", "social media", "growth"],
            "general": ["project management", "leadership", "strategy", "communication", "analysis"]
        }

        category_must_have = must_have.get(category, must_have["general"])
        missing = [kw for kw in category_must_have if kw not in self.full_text]

        # High-value universal keywords
        universal_power_words = [
            "results-driven", "data-driven", "cross-functional",
            "scalable", "innovative", "strategic"
        ]
        missing_universal = [w for w in universal_power_words if w not in self.full_text]

        return {
            "critical_missing": [kw.title() for kw in missing],
            "power_words_missing": missing_universal,
            "impact": "Adding these keywords can improve ATS match rate by 40-60%",
            "how_to_add": "Naturally weave missing keywords into your summary, experience bullet points, and skills section"
        }

    # ================================================================
    # 7. ATS TIPS
    # ================================================================
    def generate_ats_tips(self) -> List[str]:
        """Generate ATS (Applicant Tracking System) specific tips"""
        tips = []

        if not re.search(r'\d+%|\d+\+|\d+ years', self.full_text):
            tips.append("📊 Add quantified achievements: '40% reduction in load time', '₹2Cr revenue generated'")

        if len(self.skills_list) < 10:
            tips.append(f"🔧 You have {len(self.skills_list)} skills listed — aim for 15-20 for maximum ATS visibility")

        if not any(verb.lower() in self.full_text for verb in ["led", "managed", "developed", "built", "designed"]):
            tips.append("💪 Use strong action verbs: Led, Built, Designed, Optimized, Scaled")

        tips.extend([
            "🎯 Mirror the exact keywords from job descriptions in your profile",
            "📝 Spell out abbreviations at least once (e.g., 'Natural Language Processing (NLP)')",
            "🔍 Use both abbreviated and full forms of skills (e.g., 'Machine Learning (ML)')",
            "✅ LinkedIn profiles with profile photos get 21x more views — ensure yours is professional"
        ])

        return tips[:6]

    # ================================================================
    # 8. GENERAL TIPS
    # ================================================================
    def generate_general_tips(self) -> List[str]:
        """General LinkedIn optimization tips"""
        return [
            "🌐 Customize your LinkedIn URL (e.g., linkedin.com/in/yourname) for a professional look",
            "📸 Add a custom banner image related to your industry",
            "🏆 Feature your top 3 projects or posts in the 'Featured' section",
            "✍️ Post 2-3 times per week to increase profile visibility by up to 5x",
            "🤝 Request recommendations from managers and colleagues (aim for 5+)",
            "📅 Update your profile every 3-6 months even without a job change",
            "🔔 Turn on 'Open to Work' with targeted job types for better recruiter matches",
            "💬 Engage with posts in your industry — comments boost your visibility significantly"
        ]

    # ================================================================
    # HELPER METHODS
    # ================================================================
    def _detect_role_category(self) -> str:
        """Detect whether this is a tech, data, product, marketing, or general profile"""
        text = self.full_text + " " + self.target_role.lower()

        scores = {
            "software": sum(1 for w in ["developer", "engineer", "software", "programming", "code", "backend", "frontend"] if w in text),
            "data": sum(1 for w in ["data", "analyst", "science", "machine learning", "statistics", "ml", "ai"] if w in text),
            "product": sum(1 for w in ["product", "manager", "roadmap", "agile", "ux", "user research"] if w in text),
            "marketing": sum(1 for w in ["marketing", "seo", "content", "brand", "growth", "campaign"] if w in text),
        }

        best = max(scores, key=scores.get)
        return best if scores[best] > 0 else "general"

    def _extract_role_from_headline(self) -> str:
        """Try to extract the job title from the headline"""
        if not self.headline:
            return "Professional"
        # Take the first segment (before | or •)
        parts = re.split(r'[|•–—]', self.headline)
        role = parts[0].strip() if parts else self.headline
        return role if len(role) < 50 else "Professional"

    def _get_top_skills(self) -> List[str]:
        """Return the most relevant skills from the list"""
        if not self.skills_list:
            return ["Technology", "Innovation", "Strategy"]
        # Prioritize skills that match known keywords
        known = [s for s in self.skills_list if any(kw in s for kw in ALL_KEYWORDS)]
        unknown = [s for s in self.skills_list if s not in known]
        combined = known + unknown
        return combined[:6]

    def _rate_keyword_richness(self, count: int) -> str:
        """Rate keyword richness based on count"""
        if count >= 20:
            return "Excellent — highly keyword-rich profile"
        elif count >= 12:
            return "Good — decent keyword coverage"
        elif count >= 6:
            return "Average — add more industry keywords"
        elif count >= 2:
            return "Low — significantly missing keywords"
        else:
            return "Very Low — urgent keyword optimization needed"
