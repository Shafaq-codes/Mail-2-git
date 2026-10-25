# mail2git — Automated GitHub Identity Finder 🐙

mail2git is an OSINT intelligence tool that traces, discovers, and verifies GitHub profiles, usernames, and public repositories from a target email address using cryptographic Git commit signatures.

## ✨ Features
- **100% Cryptographic Verification:** Matches public Git commits (`author-email` & `committer-email`) in the global Git graph.
- **Deep Profile Enrichment:** Fetches GitHub user handles, profile picture, bio, stats, and top repositories.
- **Live Investigation Pipeline:** Real-time visual timeline showing each verification step.
- **Zero Hallucination:** 100% accurate identity binding without speculative name guessing.

## 🚀 Local Setup

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run Server:**
   ```bash
   python server.py
   ```

3. Open **`http://127.0.0.1:3000`** in your browser.

## 📦 Deployment (Vercel)
- **Live URL:** [https://mail2git.vercel.app](https://mail2git.vercel.app)
- Configured with `vercel.json` and `@vercel/python` runtime.
