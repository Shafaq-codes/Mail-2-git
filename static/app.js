// mail2git Frontend Application Logic
document.addEventListener("DOMContentLoaded", () => {
  const switchBtn = document.getElementById("switch-site-btn");
  if (switchBtn) {
    const isLocal = ["localhost", "127.0.0.1"].includes(window.location.hostname);
    switchBtn.href = isLocal ? "http://127.0.0.1:3001" : "https://git2mail.vercel.app";
  }

  // Elements
  const searchForm = document.getElementById("search-form");
  const emailInput = document.getElementById("email-input");
  const searchBtn = document.getElementById("search-btn");
  const btnSpinner = document.getElementById("btn-spinner");
  const btnText = document.querySelector(".btn-text");
  const btnIcon = document.querySelector(".btn-icon");

  const resultsSection = document.getElementById("results-section");
  const notFoundSection = document.getElementById("not-found-section");

  // Copy Handle
  const copyHandleBtn = document.getElementById("copy-handle-btn");
  const profileHandle = document.getElementById("profile-handle");

  if (copyHandleBtn) {
    copyHandleBtn.addEventListener("click", () => {
      const handle = profileHandle.textContent.replace("@", "");
      navigator.clipboard.writeText(handle).then(() => {
        showToast(`Copied @${handle} to clipboard!`);
      });
    });
  }

  // Form Submit
  searchForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const email = emailInput.value.trim();
    if (!email) return;

    // Reset UI
    resultsSection.classList.add("hidden");
    notFoundSection.classList.add("hidden");

    // Spinner state
    setLoading(true);

    try {
      const params = new URLSearchParams({ email });
      const response = await fetch(`/api/search?${params.toString()}`);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || "Search request failed");
      }

      const data = await response.json();

      if (data.matched && data.profile) {
        // Render Profile & Results
        renderResults(data);
      } else {
        notFoundSection.classList.remove("hidden");
        requestAnimationFrame(() => {
          notFoundSection.scrollIntoView({ behavior: "smooth", block: "start" });
        });
      }
    } catch (err) {
      console.error(err);
      showToast(`Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  });

  function setLoading(loading) {
    if (loading) {
      searchBtn.disabled = true;
      btnSpinner.classList.remove("hidden");
      btnText.textContent = "Scanning...";
      btnIcon.classList.add("hidden");
    } else {
      searchBtn.disabled = false;
      btnSpinner.classList.add("hidden");
      btnText.textContent = "Trace GitHub ID";
      btnIcon.classList.remove("hidden");
    }
  }

  function renderResults(data) {
    const { profile, top_repos, evidence } = data;

    // Profile Details
    document.getElementById("profile-avatar").src = profile.avatar_url || "https://github.githubassets.com/images/modules/logos_page/GitHub-Mark.png";
    document.getElementById("profile-name").textContent = profile.name || profile.login;
    document.getElementById("profile-handle").textContent = `@${profile.login}`;
    document.getElementById("profile-bio").textContent = profile.bio || "No public bio provided.";
    document.getElementById("profile-link-btn").href = profile.html_url;

    // Meta Pills
    const locElem = document.getElementById("meta-location");
    if (profile.location) {
      locElem.classList.remove("hidden");
      locElem.querySelector(".meta-text").textContent = profile.location;
    } else {
      locElem.classList.add("hidden");
    }

    const compElem = document.getElementById("meta-company");
    if (profile.company) {
      compElem.classList.remove("hidden");
      compElem.querySelector(".meta-text").textContent = profile.company;
    } else {
      compElem.classList.add("hidden");
    }

    const createdElem = document.getElementById("meta-created");
    if (profile.created_at) {
      const year = new Date(profile.created_at).toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' });
      createdElem.querySelector(".meta-text").textContent = `Joined ${year}`;
    }

    // Stats
    document.getElementById("stat-repos").textContent = profile.public_repos || 0;
    document.getElementById("stat-followers").textContent = profile.followers || 0;
    document.getElementById("stat-following").textContent = profile.following || 0;
    document.getElementById("stat-gists").textContent = profile.public_gists || 0;

    // Repositories
    const reposSection = document.getElementById("repos-section");
    const reposGrid = document.getElementById("repos-grid");
    const reposCountBadge = document.getElementById("repos-count-badge");

    if (top_repos && top_repos.length > 0) {
      reposSection.classList.remove("hidden");
      reposCountBadge.textContent = `${top_repos.length} Repositories`;
      reposGrid.innerHTML = top_repos.map(r => `
        <div class="repo-card">
          <div class="repo-main">
            <div class="repo-title-row">
              <a href="${r.html_url}" target="_blank" class="repo-link">
                ${escapeHtml(r.name)}
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"></path><polyline points="15 3 21 3 21 9"></polyline><line x1="10" y1="14" x2="21" y2="3"></line></svg>
              </a>
            </div>
            <p class="repo-desc">${escapeHtml(r.description || "No description provided.")}</p>
          </div>
          <div class="repo-footer">
            ${r.language ? `
              <span class="lang-indicator">
                <span class="lang-dot"></span>
                ${r.language}
              </span>
            ` : "<span></span>"}
          </div>
        </div>
      `).join("");
    } else {
      reposSection.classList.add("hidden");
    }

    // Show Results
    resultsSection.classList.remove("hidden");
    requestAnimationFrame(() => {
      resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  }

  // Toast Helper
  function showToast(message) {
    const toast = document.getElementById("toast");
    if (toast) {
      toast.textContent = message;
      toast.classList.remove("hidden");
      setTimeout(() => {
        toast.classList.add("hidden");
      }, 3200);
    }
  }

  function escapeHtml(str) {
    if (!str) return "";
    return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }
});
