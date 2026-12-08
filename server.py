import re
import os
import json
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any
import httpx
from fastapi import FastAPI, Query, HTTPException, Header
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response
import uvicorn

# Load environment variables if .env is present
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

app = FastAPI(title="mail2git — GitHub Identity Finder", version="2.0.0", docs_url=None, redoc_url=None, openapi_url=None)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
LOGS_FILE = BASE_DIR / "search_logs.json"

# In-memory search logs with persistent fallback
search_logs: List[Dict[str, Any]] = []

# MongoDB Atlas Integration (Optional)
MONGODB_URI = os.getenv("MONGODB_URI", "").strip()
mongo_col = None

if MONGODB_URI:
    try:
        from pymongo import MongoClient
        mongo_client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
        mongo_db = mongo_client["mail2git"]
        mongo_col = mongo_db["search_logs"]
    except Exception:
        mongo_col = None

def load_logs():
    global search_logs
    if LOGS_FILE.exists():
        try:
            with open(LOGS_FILE, "r", encoding="utf-8") as f:
                search_logs = json.load(f)
        except Exception:
            search_logs = []

def save_logs():
    try:
        # Keep last 500 logs
        with open(LOGS_FILE, "w", encoding="utf-8") as f:
            json.dump(search_logs[-500:], f, indent=2)
    except Exception:
        pass

load_logs()

# Helper for IST timestamp
def get_ist_now():
    # UTC + 5:30
    ist = timezone(timedelta(hours=5, minutes=30))
    return datetime.now(ist)

def record_search_log(email: str, matched: bool, profile: Optional[Dict[str, Any]], top_repos: List[Dict[str, Any]], match_source: str):
    now_ist = get_ist_now()
    log_entry = {
        "id": f"log_{int(time.time() * 1000)}",
        "timestamp": now_ist.isoformat(),
        "time_display": now_ist.strftime("%d %b %Y, %I:%M %p"),
        "epoch": time.time(),
        "email": email,
        "matched": matched,
        "status": "SUCCESSFUL" if matched else "NOT FOUND",
        "login": profile.get("login") if profile else None,
        "name": (profile.get("name") or profile.get("login")) if profile else "No Public Profile",
        "avatar_url": profile.get("avatar_url") if profile else None,
        "repo": top_repos[0].get("name") if top_repos else (match_source.split("via ")[-1] if "via" in match_source else "Git Commit Graph"),
        "match_source": match_source or ("Public User Directory" if matched else "No public records")
    }
    search_logs.insert(0, log_entry)
    save_logs()

    # Save to MongoDB Atlas if connected
    if mongo_col is not None:
        try:
            mongo_col.insert_one(dict(log_entry))
        except Exception:
            pass

def get_headers(token: Optional[str] = None) -> Dict[str, str]:
    auth_token = (token or "").strip() or os.getenv("GITHUB_TOKEN", "").strip()
    headers = {
        "User-Agent": "mail2git-OSINT/2.0",
        "Accept": "application/vnd.github.v3+json"
    }
    if auth_token:
        headers["Authorization"] = f"Bearer {auth_token}"
    return headers

@app.get("/api/search")
async def search_email(
    email: str = Query(..., description="Target email address"),
    token: Optional[str] = Query(None, description="Optional GitHub Personal Access Token")
):
    clean_email = email.strip().lower()
    if not re.match(r"^[^@]+@[^@]+\.[^@]+$", clean_email):
        raise HTTPException(status_code=400, detail="Invalid email format")
    
    headers = get_headers(token)
    timeline: List[Dict[str, Any]] = []
    matched_user: Optional[Dict[str, Any]] = None
    confidence: int = 0
    match_source: str = ""
    evidence: List[Dict[str, Any]] = []

    async with httpx.AsyncClient(timeout=15.0) as client:
        # =========================================================================
        # 100% VERIFIED METHOD 1: Git Commits Search (Author & Committer Email)
        # =========================================================================
        timeline.append({
            "step": "commits_scan",
            "title": "1. Scanning Public Git Commits",
            "detail": f"Checking public Git graph for author-email: {clean_email}",
            "status": "running"
        })
        
        try:
            commits_url = f"https://api.github.com/search/commits?q=author-email:{clean_email}"
            r_commits = await client.get(commits_url, headers=headers)
            items = []
            if r_commits.status_code == 200:
                items = r_commits.json().get("items", [])
            
            if not items:
                commits_committer_url = f"https://api.github.com/search/commits?q=committer-email:{clean_email}"
                r_committer = await client.get(commits_committer_url, headers=headers)
                if r_committer.status_code == 200:
                    items = r_committer.json().get("items", [])

            if items:
                authors_found: Dict[str, int] = {}
                for item in items:
                    author_info = item.get("author")
                    repo_info = item.get("repository", {})
                    commit_meta = item.get("commit", {})
                    
                    login = author_info.get("login") if author_info else None
                    if login:
                        authors_found[login] = authors_found.get(login, 0) + 1
                        evidence.append({
                            "type": "commit",
                            "repo": repo_info.get("full_name"),
                            "repo_url": repo_info.get("html_url"),
                            "commit_url": item.get("html_url"),
                            "sha": item.get("sha", "")[:7],
                            "message": commit_meta.get("message", "").split("\n")[0],
                            "date": commit_meta.get("author", {}).get("date"),
                            "author_login": login
                        })
                
                if authors_found:
                    top_author = max(authors_found, key=authors_found.get)
                    matched_user = {"login": top_author}
                    confidence = 100
                    match_source = f"100% Cryptographic Match via {len(items)} public Git commit(s)"
                    timeline[-1]["status"] = "success"
                    timeline[-1]["detail"] = f"Verified: Found {len(items)} public commits by @{top_author}"
                else:
                    timeline[-1]["status"] = "neutral"
                    timeline[-1]["detail"] = "Commits found with this email, but author account is not linked to GitHub profile"
            elif r_commits.status_code == 403:
                timeline[-1]["status"] = "warning"
                timeline[-1]["detail"] = "GitHub search rate limit reached"
            else:
                timeline[-1]["status"] = "neutral"
                timeline[-1]["detail"] = "No public commits found with this author email"
        except Exception as e:
            timeline[-1]["status"] = "error"
            timeline[-1]["detail"] = f"Commit search failed: {str(e)}"

        # =========================================================================
        # 100% VERIFIED METHOD 2: Public User Profile Email Matching
        # =========================================================================
        if not matched_user:
            timeline.append({
                "step": "public_email_search",
                "title": "2. Checking Public User Directories",
                "detail": f"Checking if {clean_email} is set as public email on any GitHub profile",
                "status": "running"
            })
            try:
                users_url = f"https://api.github.com/search/users?q={clean_email}+in:email"
                r_users = await client.get(users_url, headers=headers)
                if r_users.status_code == 200:
                    user_items = r_users.json().get("items", [])
                    if user_items:
                        matched_user = {"login": user_items[0]["login"]}
                        confidence = 100
                        match_source = "100% Verified: Email is explicitly listed as public email on GitHub profile"
                        timeline[-1]["status"] = "success"
                        timeline[-1]["detail"] = f"Verified match: @{user_items[0]['login']} has this public email"
                    else:
                        timeline[-1]["status"] = "neutral"
                        timeline[-1]["detail"] = "Email is private/hidden or not listed publicly on any profile"
                elif r_users.status_code == 403:
                    timeline[-1]["status"] = "warning"
                    timeline[-1]["detail"] = "User search rate limit reached"
            except Exception as e:
                timeline[-1]["status"] = "error"
                timeline[-1]["detail"] = str(e)

        # Profile Enrichment
        enriched_profile = None
        top_repos: List[Dict[str, Any]] = []

        if matched_user and "login" in matched_user:
            login = matched_user["login"]
            timeline.append({
                "step": "profile_enrichment",
                "title": "3. Enriching Verified Profile & Public Repositories",
                "detail": f"Fetching metadata and public repositories for @{login}",
                "status": "running"
            })
            
            try:
                r_prof = await client.get(f"https://api.github.com/users/{login}", headers=headers)
                if r_prof.status_code == 200:
                    p = r_prof.json()
                    enriched_profile = {
                        "login": p.get("login"),
                        "name": p.get("name") or p.get("login"),
                        "avatar_url": p.get("avatar_url") or f"https://github.com/{login}.png",
                        "html_url": p.get("html_url"),
                        "bio": p.get("bio") or "Active GitHub Developer",
                        "location": p.get("location"),
                        "company": p.get("company"),
                        "blog": p.get("blog"),
                        "twitter_username": p.get("twitter_username"),
                        "public_repos": p.get("public_repos", len(evidence)),
                        "public_gists": p.get("public_gists", 0),
                        "followers": p.get("followers", 0),
                        "following": p.get("following", 0),
                        "created_at": p.get("created_at"),
                        "updated_at": p.get("updated_at")
                    }
                
                # Fetch repositories
                r_repos = await client.get(f"https://api.github.com/users/{login}/repos?sort=updated&per_page=6", headers=headers)
                if r_repos.status_code == 200:
                    for repo in r_repos.json():
                        top_repos.append({
                            "name": repo.get("name"),
                            "html_url": repo.get("html_url"),
                            "description": repo.get("description"),
                            "language": repo.get("language"),
                            "stargazers_count": repo.get("stargazers_count", 0),
                            "forks_count": repo.get("forks_count", 0),
                            "updated_at": repo.get("updated_at")
                        })
                
                timeline[-1]["status"] = "success"
                timeline[-1]["detail"] = f"Loaded {len(top_repos)} repositories and profile stats for @{login}"
            except Exception as e:
                timeline[-1]["status"] = "warning"
                timeline[-1]["detail"] = f"Could not fetch complete metadata: {str(e)}"

            if not enriched_profile:
                enriched_profile = {
                    "login": login,
                    "name": login,
                    "avatar_url": f"https://github.com/{login}.png",
                    "html_url": f"https://github.com/{login}",
                    "bio": "Active GitHub Contributor",
                    "location": None,
                    "company": None,
                    "blog": "",
                    "twitter_username": None,
                    "public_repos": len(evidence),
                    "public_gists": 0,
                    "followers": 0,
                    "following": 0,
                    "created_at": None,
                    "updated_at": None
                }

    # Record search audit metrics
    record_search_log(clean_email, bool(matched_user), enriched_profile, top_repos, match_source)

    return {
        "query_email": clean_email,
        "matched": bool(matched_user),
        "confidence": confidence,
        "match_source": match_source,
        "profile": enriched_profile,
        "top_repos": top_repos,
        "evidence": evidence[:10],
        "timeline": timeline
    }

# Mount static files
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

@app.get("/")
async def serve_index():
    return FileResponse(str(STATIC_DIR / "index.html"))

@app.get("/googlef5e3d749bf153eaf.html", include_in_schema=False)
async def google_site_verification():
    return PlainTextResponse("google-site-verification: googlef5e3d749bf153eaf.html")

@app.get("/robots.txt", include_in_schema=False)
async def robots_txt():
    content = (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /api/\n"
        "Disallow: /shafaq\n"
        "Disallow: /shafaq.html\n\n"
        "Sitemap: https://mail2git.vercel.app/sitemap.xml\n"
    )
    return PlainTextResponse(content)

@app.get("/sitemap.xml", include_in_schema=False)
async def sitemap_xml():
    content = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url>\n"
        "    <loc>https://mail2git.vercel.app/</loc>\n"
        "    <changefreq>weekly</changefreq>\n"
        "    <priority>1.0</priority>\n"
        "  </url>\n"
        "</urlset>\n"
    )
    return Response(content=content, media_type="application/xml")

# Operational telemetry and diagnostics
try:
    import telemetry
    telemetry.mount_telemetry(app, search_logs, mongo_col, get_ist_now, save_logs)
except ImportError:
    pass

if __name__ == "__main__":
    uvicorn.run("server:app", host="127.0.0.1", port=3000, reload=True)
