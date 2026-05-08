// auth-nav.js
// Renders the top-right nav area based on login state
// and saves analysis history when user is logged in

const API_AUTH = "http://localhost:8000";

(function initNav() {
  const token = localStorage.getItem("token");
  const user  = JSON.parse(localStorage.getItem("user") || "null");
  const area  = document.getElementById("nav-auth-area");
  if (!area) return;

  if (token && user) {
    // Logged in — show avatar + dashboard link + logout
    const avatarHTML = user.avatar_url
      ? `<img src="${user.avatar_url}" style="width:32px;height:32px;border-radius:50%;object-fit:cover;" alt="${user.name}"/>`
      : `<div style="width:32px;height:32px;border-radius:50%;background:#0A66C2;color:white;display:flex;align-items:center;justify-content:center;font-size:13px;font-weight:700;">${user.name.charAt(0).toUpperCase()}</div>`;

    area.innerHTML = `
      <span style="font-size:13px;font-weight:600;color:#495057;">Hi, ${user.name.split(" ")[0]}!</span>
      ${avatarHTML}
      <a href="pages/dashboard.html" style="padding:7px 13px;background:#EAF3FB;color:#0A66C2;border-radius:7px;font-size:13px;font-weight:600;text-decoration:none;border:1.5px solid #B6D4F5;">
        <i class="fas fa-th-large"></i> Dashboard
      </a>
      <button onclick="logoutUser()" style="padding:7px 13px;background:white;color:#B91C1C;border:1.5px solid #FECACA;border-radius:7px;font-size:13px;font-weight:600;cursor:pointer;font-family:inherit;">
        <i class="fas fa-sign-out-alt"></i> Logout
      </button>`;
  } else {
    // Not logged in — show login button
    area.innerHTML = `
      <a href="pages/login.html" style="padding:8px 16px;background:#0A66C2;color:white;border-radius:8px;font-size:13px;font-weight:600;text-decoration:none;display:flex;align-items:center;gap:6px;">
        <i class="fas fa-sign-in-alt"></i> Sign In / Register
      </a>`;
  }
})();

function logoutUser() {
  localStorage.removeItem("token");
  localStorage.removeItem("user");
  location.reload();
}

// Override API_BASE in app.js to include auth token in analyze calls
// Wrap the form submit to inject Authorization header
document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("profile-form");
  if (!form) return;

  // The existing submit listener in app.js calls fetch — we patch the global fetch
  // to add auth header if token exists
  const origFetch = window.fetch;
  window.fetch = function(url, opts = {}) {
    if (typeof url === "string" && url.includes("localhost:8000")) {
      const token = localStorage.getItem("token");
      if (token) {
        opts.headers = opts.headers || {};
        if (!opts.headers["Authorization"]) {
          opts.headers["Authorization"] = `Bearer ${token}`;
        }
      }
    }
    return origFetch(url, opts);
  };
});
