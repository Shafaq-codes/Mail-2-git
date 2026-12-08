# mail2git — Automated GitHub Identity Finder 🐙

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Deployed on Vercel](https://img.shields.io/badge/Deployed%20on-Vercel-000000?logo=vercel&logoColor=white)](https://mail2git.vercel.app)

**mail2git** is an open-source OSINT intelligence tool that traces, discovers, and verifies GitHub profiles, usernames, and public repositories from a target email address using public Git commit signatures and GitHub's REST API.

- **Live Demo:** [https://mail2git.vercel.app](https://mail2git.vercel.app)

---

## 📸 Preview

![mail2git Interface](assets/screenshot.png)

### 🎬 Demo

![mail2git Demo](assets/demo.gif)

- **[▶ Download / Watch Full HD Demo (MP4)](assets/demo.mp4)**

---

## ✨ Features

- **100% Cryptographic Verification:** Matches public Git commits (`author-email` & `committer-email`) in the global Git graph.
- **Deep Profile Enrichment:** Fetches GitHub user handles, avatar, bio, stats, and top repositories.
- **Live Investigation Pipeline:** Real-time visual timeline showing each verification step.
- **Zero Hallucination:** Accurate identity binding based on verified public records without speculative name guessing.
- **Flexible Storage:** Local JSON log fallback (`search_logs.json`) with optional MongoDB Atlas integration (`MONGODB_URI`).

---

## 🛠️ Tech Stack

- **Backend:** Python, FastAPI, Uvicorn, HTTPX
- **Frontend:** Vanilla HTML5, CSS3, JavaScript
- **Database (Optional):** MongoDB Atlas (`pymongo`, `dnspython`)
- **Deployment:** Vercel (`@vercel/python` & `@vercel/static`)

---

## 🚀 Local Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Shafaq-codes/Mail-2-git.git
   cd Mail-2-git
   ```

2. **Create a virtual environment (recommended) & install dependencies:**
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS/Linux:
   source .venv/bin/activate

   pip install -r requirements.txt
   ```

3. **Configure environment variables (optional):**
   Copy `.env.example` to `.env` and fill in values as needed:
   ```bash
   cp .env.example .env
   ```
   Available variables in `.env.example`:
   - `GITHUB_TOKEN` — Optional GitHub Personal Access Token (PAT) to increase GitHub API rate limits.
   - `MONGODB_URI` — Optional MongoDB Atlas connection string for persistent query logs.

4. **Run the server:**
   ```bash
   python server.py
   ```

5. Open **`http://127.0.0.1:3000`** in your browser.

---

## 📦 Deployment (Vercel)

- Configured via [vercel.json](vercel.json) using `@vercel/python` and `@vercel/static`.
- Add `GITHUB_TOKEN` and `MONGODB_URI` (plus any custom admin variables if used) in **Vercel Dashboard → Project Settings → Environment Variables**, then redeploy.

---

## 🤝 Contributing

Contributions, issues, and feature requests are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting a pull request.

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.
