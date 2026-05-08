// ============================================================
// LinkedIn Profile Optimizer — Frontend JavaScript (app.js)
// ============================================================
// Handles:
//   - Form submission & validation
//   - API calls to FastAPI backend
//   - Loading animation
//   - Rendering all result sections
//   - Tab switching, copy buttons
// ============================================================

// ----- CONFIGURATION -----
const API_BASE = "http://localhost:8000";   // Change this if your backend runs on a different port

// ----- UTILITY FUNCTIONS -----

/**
 * Returns element by ID (shorthand)
 */
const $ = (id) => document.getElementById(id);

/**
 * Copy text from an element to clipboard
 */
function copyText(elementId) {
  const el = $(elementId);
  const text = el.innerText;
  navigator.clipboard.writeText(text).then(() => {
    // Find the copy button near this element and flash it
    const btn = el.closest(".result-section")?.querySelector(".copy-btn")
              || document.querySelector(`[onclick*="${elementId}"]`);
    if (btn) {
      const original = btn.innerHTML;
      btn.innerHTML = '<i class="fas fa-check"></i> Copied!';
      btn.style.background = "#E7F5EE";
      btn.style.color = "#057642";
      setTimeout(() => {
        btn.innerHTML = original;
        btn.style.background = "";
        btn.style.color = "";
      }, 2000);
    }
  }).catch(() => {
    alert("Copy failed. Please select the text manually.");
  });
}

/**
 * Reset the form and hide results
 */
function resetForm() {
  $("results-section").style.display = "none";
  $("input-section").style.display = "block";
  window.scrollTo({ top: 0, behavior: "smooth" });
}

// ----- CHARACTER & WORD COUNTERS -----

$("headline").addEventListener("input", function () {
  $("headline-count").textContent = this.value.length;
  // Color warning near limit
  $("headline-count").style.color = this.value.length > 180 ? "#E53E3E" : "";
});

$("summary").addEventListener("input", function () {
  const words = this.value.trim() ? this.value.trim().split(/\s+/).length : 0;
  $("summary-count").textContent = words;
  $("summary-count").style.color = words < 50 ? "#E53E3E" : words > 300 ? "#057642" : "";
});

// ----- TAB SWITCHING -----

document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", function () {
    // Deactivate all
    document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".tab-content").forEach((t) => t.classList.remove("active"));

    // Activate clicked
    this.classList.add("active");
    const tabId = "tab-" + this.dataset.tab;
    $(tabId).classList.add("active");
  });
});

// ----- LOADING ANIMATION -----

let loadingInterval = null;

function startLoading() {
  const steps = ["step-1", "step-2", "step-3", "step-4"];
  let current = 0;

  // Highlight steps one by one
  loadingInterval = setInterval(() => {
    steps.forEach((id, i) => {
      const el = $(id);
      if (i < current) {
        el.classList.remove("active");
        el.classList.add("done");
        el.innerHTML = el.innerHTML.replace("fas fa-search", "fas fa-check")
                                   .replace("fas fa-chart-bar", "fas fa-check")
                                   .replace("fas fa-pen", "fas fa-check")
                                   .replace("fas fa-check-circle", "fas fa-check");
      } else if (i === current) {
        el.classList.add("active");
        el.classList.remove("done");
      } else {
        el.classList.remove("active", "done");
      }
    });
    current = (current + 1) % (steps.length + 1);
  }, 700);
}

function stopLoading() {
  if (loadingInterval) clearInterval(loadingInterval);
}

// ----- FORM SUBMISSION -----

$("profile-form").addEventListener("submit", async function (e) {
  e.preventDefault();

  // Collect form values
  const data = {
    name:        $("name").value.trim(),
    headline:    $("headline").value.trim(),
    summary:     $("summary").value.trim(),
    skills:      $("skills").value.trim(),
    experience:  $("experience").value.trim(),
    resume_text: $("resume_text").value.trim(),
    target_role: $("target_role").value.trim(),
  };

  // Basic validation
  if (!data.name || !data.headline || !data.skills) {
    alert("Please fill in Name, Headline, and Skills at minimum.");
    return;
  }

  // Show loading, hide form
  $("input-section").style.display = "none";
  $("loading").style.display = "block";
  $("results-section").style.display = "none";
  startLoading();

  try {
    // Call backend API
    const response = await fetch(`${API_BASE}/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });

    if (!response.ok) {
      throw new Error(`Server error: ${response.status}`);
    }

    const result = await response.json();

    // Stop loading and render results
    stopLoading();
    $("loading").style.display = "none";
    renderResults(result, data);
    $("results-section").style.display = "block";

    // Smooth scroll to results
    setTimeout(() => {
      $("results-section").scrollIntoView({ behavior: "smooth", block: "start" });
    }, 100);

  } catch (err) {
    stopLoading();
    $("loading").style.display = "none";
    $("input-section").style.display = "block";

    if (err.message.includes("Failed to fetch") || err.message.includes("NetworkError")) {
      alert(
        "❌ Could not connect to the backend.\n\n" +
        "Make sure the backend is running:\n" +
        "  cd backend\n" +
        "  uvicorn main:app --reload\n\n" +
        "Then try again."
      );
    } else {
      alert("Something went wrong: " + err.message);
    }
  }
});

// ============================================================
// RENDER FUNCTIONS — one per section
// ============================================================

function renderResults(data, inputData) {
  renderScore(data.profile_score, data.score_breakdown);
  renderHeadline(data.improved_headline);
  renderSummary(data.improved_summary);
  renderKeywords(data.keyword_analysis, data.missing_keywords);
  renderSkills(data.skill_suggestions);
  renderTips(data.ats_tips, data.general_tips);
}

// ----- 1. SCORE -----

function renderScore(total, breakdown) {
  // Animate score number
  let current = 0;
  const target = total;
  const duration = 1200;
  const step = target / (duration / 30);
  const interval = setInterval(() => {
    current = Math.min(current + step, target);
    $("score-number").textContent = Math.round(current);
    if (current >= target) clearInterval(interval);
  }, 30);

  // Animate ring (circumference of r=52 circle ≈ 326.7)
  const circumference = 326;
  const offset = circumference - (total / 100) * circumference;
  setTimeout(() => {
    const ring = $("score-ring");
    ring.style.strokeDashoffset = offset;
    // Color by score
    ring.style.stroke = total >= 70 ? "#057642" : total >= 45 ? "#B54708" : "#B91C1C";
  }, 200);

  // Breakdown bars
  const breakdownEl = $("score-breakdown");
  const labels = {
    headline: "Headline",
    summary: "Summary",
    skills: "Skills",
    keywords: "Keywords",
    experience: "Experience",
  };

  breakdownEl.innerHTML = Object.entries(breakdown).map(([key, val]) => {
    const pct = Math.round((val.score / val.max) * 100);
    return `
      <div class="breakdown-item">
        <span class="breakdown-label">${labels[key] || key}</span>
        <div class="breakdown-bar">
          <div class="breakdown-fill" style="width:0%" data-pct="${pct}"></div>
        </div>
        <span class="breakdown-val">${val.score}/${val.max}</span>
      </div>`;
  }).join("");

  // Animate bars after short delay
  setTimeout(() => {
    document.querySelectorAll(".breakdown-fill").forEach((bar) => {
      bar.style.width = bar.dataset.pct + "%";
      const pct = parseInt(bar.dataset.pct);
      bar.style.background = pct >= 70 ? "#057642" : pct >= 45 ? "#B54708" : "#B91C1C";
    });
  }, 300);
}

// ----- 2. HEADLINE -----

function renderHeadline(data) {
  // Original
  $("hl-original").textContent = data.original || "(No headline provided)";

  // Issues
  const issuesEl = $("hl-issues");
  if (data.issues && data.issues.length > 0) {
    issuesEl.innerHTML = data.issues.map(issue => `
      <div class="issue-item">
        <i class="fas fa-exclamation-triangle"></i>
        <span>${issue}</span>
      </div>`).join("");
  } else {
    issuesEl.innerHTML = "";
  }

  // Suggestions (3 options)
  const sugEl = $("hl-suggestions");
  sugEl.innerHTML = data.suggestions.map((s, i) => `
    <div class="hl-option">
      <span>${i + 1}. ${s}</span>
      <button class="copy-mini" onclick="copyMini(this, '${escapeForAttr(s)}')">Copy</button>
    </div>`).join("");

  // Char info
  $("hl-char-info").textContent =
    `Your current headline: ${data.character_count} / ${data.max_characters} characters`;
}

function copyMini(btn, text) {
  navigator.clipboard.writeText(text).then(() => {
    btn.textContent = "Copied!";
    setTimeout(() => btn.textContent = "Copy", 1800);
  });
}

// ----- 3. SUMMARY -----

function renderSummary(data) {
  $("sum-original").textContent = data.original || "(No summary provided)";
  $("sum-improved").textContent = data.improved;

  $("sum-word-counts").textContent =
    `Before: ${data.word_count_original} words → After: ${data.word_count_improved} words`;

  const issuesEl = $("sum-issues");
  if (data.issues && data.issues.length > 0) {
    issuesEl.innerHTML = data.issues.map(issue => `
      <div class="issue-item">
        <i class="fas fa-exclamation-triangle"></i>
        <span>${issue}</span>
      </div>`).join("");
  } else {
    issuesEl.innerHTML = "";
  }

  // Writing tips
  $("sum-tips").innerHTML = `
    <h4><i class="fas fa-lightbulb"></i> Writing Tips</h4>
    <ul>${data.writing_tips.map(t => `<li>${t}</li>`).join("")}</ul>`;
}

// ----- 4. KEYWORDS -----

function renderKeywords(kwData, missingData) {
  const maxCount = kwData.top_keywords.length > 0 ? kwData.top_keywords[0].count : 1;

  // Richness badge
  const richness = kwData.keyword_richness;
  const richnessClass = richness.toLowerCase().includes("excel") || richness.toLowerCase().includes("good")
    ? "richness-good"
    : richness.toLowerCase().includes("average")
    ? "richness-ok"
    : "richness-low";

  let html = `
    <div style="grid-column: 1 / -1;">
      <div class="richness-badge ${richnessClass}">${richness}</div>
      <p style="font-size:13px;color:var(--gray-500);margin-bottom:1rem;">
        Found <strong>${kwData.total_keywords_found}</strong> unique industry keywords in your profile
      </p>
    </div>

    <!-- Top keywords bar chart -->
    <div class="kw-section">
      <h3><i class="fas fa-chart-bar" style="color:var(--blue);margin-right:6px;"></i>Top Keywords by Frequency</h3>
      ${kwData.top_keywords.length > 0
        ? kwData.top_keywords.map(kw => `
          <div class="kw-bar-item">
            <div>
              <div class="kw-name">${kw.keyword}</div>
              <div class="kw-bar-wrap">
                <div class="kw-bar-fill" style="width:0%" data-w="${Math.round((kw.count / maxCount) * 100)}"></div>
              </div>
            </div>
            <span class="kw-count">×${kw.count}</span>
          </div>`).join("")
        : '<p style="font-size:13px;color:var(--gray-500);">No matching keywords found. Try adding more industry terms.</p>'
      }
    </div>

    <!-- Categorized keywords -->
    <div class="kw-section">
      <h3><i class="fas fa-tags" style="color:var(--blue);margin-right:6px;"></i>Keywords by Category</h3>
      ${renderCategoryTags("Technical", kwData.by_category.technology, "tech")}
      ${renderCategoryTags("Business", kwData.by_category.business, "biz")}
      ${renderCategoryTags("Soft Skills", kwData.by_category.soft_skills, "soft")}

      <div style="margin-top:1.5rem;">
        <h3 style="font-size:13px;color:#92400E;margin-bottom:8px;">
          <i class="fas fa-exclamation-circle" style="margin-right:5px;"></i>
          Critical Missing Keywords
        </h3>
        <div class="keyword-tags">
          ${missingData.critical_missing.map(kw => `<span class="kw-tag missing">+ ${kw}</span>`).join("") || "<span style='font-size:13px;color:var(--gray-500);'>None — great coverage!</span>"}
        </div>
        ${missingData.critical_missing.length > 0 ? `<p style="font-size:12px;color:var(--gray-500);margin-top:8px;">${missingData.how_to_add}</p>` : ""}
      </div>
    </div>`;

  $("keywords-content").innerHTML = html;

  // Animate bars
  setTimeout(() => {
    document.querySelectorAll(".kw-bar-fill").forEach(bar => {
      bar.style.width = bar.dataset.w + "%";
    });
  }, 200);
}

function renderCategoryTags(title, tags, cssClass) {
  if (!tags || tags.length === 0) return "";
  return `
    <div style="margin-bottom:12px;">
      <div style="font-size:12px;font-weight:600;color:var(--gray-500);margin-bottom:6px;">${title}</div>
      <div class="keyword-tags">
        ${tags.map(t => `<span class="kw-tag ${cssClass}">${t}</span>`).join("")}
      </div>
    </div>`;
}

// ----- 5. SKILLS -----

function renderSkills(data) {
  $("skills-content").innerHTML = `
    <p class="skill-counter">
      You have <strong>${data.current_skill_count}</strong> skills listed.
      <em style="color:var(--gray-500);">${data.optimal_skill_count}</em>
    </p>

    <div class="skills-grid">
      <div class="skills-section-box">
        <h3 style="color:var(--green);">
          <i class="fas fa-check-circle" style="margin-right:5px;"></i>
          Skills You Have
        </h3>
        <div style="margin-top:8px;">
          ${data.already_strong.length > 0
            ? data.already_strong.map(s => `<span class="skill-chip have">${s}</span>`).join("")
            : '<span style="font-size:13px;color:var(--gray-500);">No strong matches detected</span>'
          }
        </div>
      </div>

      <div class="skills-section-box">
        <h3 style="color:var(--blue);">
          <i class="fas fa-plus-circle" style="margin-right:5px;"></i>
          Recommended Additions
        </h3>
        <div style="margin-top:8px;">
          ${data.recommended_additions.length > 0
            ? data.recommended_additions.map(s => `<span class="skill-chip add">+ ${s}</span>`).join("")
            : '<span style="font-size:13px;color:var(--green);">Great! You seem to have the core skills.</span>'
          }
        </div>
      </div>
    </div>

    <div class="skill-tips">
      ${data.tips.map(tip => `
        <div class="skill-tip">
          <i class="fas fa-info-circle"></i>
          <span>${tip}</span>
        </div>`).join("")}
    </div>`;
}

// ----- 6. TIPS -----

function renderTips(atsTips, generalTips) {
  $("tips-content").innerHTML = `
    <div class="tip-category">
      <i class="fas fa-robot" style="color:var(--blue);margin-right:6px;"></i>
      ATS Optimization Tips
    </div>
    ${atsTips.map((tip, i) => `
      <div class="tip-item">
        <div class="tip-num">${i + 1}</div>
        <span>${tip}</span>
      </div>`).join("")}

    <div class="tip-category" style="margin-top:1.5rem;">
      <i class="fas fa-star" style="color:#F59E0B;margin-right:6px;"></i>
      General LinkedIn Best Practices
    </div>
    ${generalTips.map((tip, i) => `
      <div class="tip-item">
        <div class="tip-num" style="background:#F59E0B;">${i + 1}</div>
        <span>${tip}</span>
      </div>`).join("")}`;
}

// ----- HELPERS -----

/**
 * Escape text for safe use in HTML attribute strings
 */
function escapeForAttr(str) {
  return str.replace(/'/g, "\\'").replace(/"/g, "&quot;");
}
