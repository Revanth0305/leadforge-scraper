# LeadForge — Keyword-Driven Google Lead Scraper & Enrichment Platform

A full-stack, client-ready lead generation and enrichment platform with a 4-stage pipeline, real-time cycle-by-cycle progress streaming, website contact crawling, DNS MX email verification, and CRM-ready exports.

## Architecture

1. **Cycle 1 — Keyword & Geo Matrix Expansion**: Expands seed keywords, locations, and intent modifiers into structured search queries.
2. **Cycle 2 — Google Discovery**: Pluggable provider layer supporting **Google Places API (New)**, **Google Custom Search JSON API**, **SerpAPI**, **Showcase Demo Mode**, and an extensible `DiscoveryProvider` base class for custom scraping strategies.
3. **Cycle 3 — Website Crawling & Contact Enrichment**: Async crawler visits discovered business websites (`/`, `/contact`, `/about`, `/team`) to extract emails, phone numbers, social links, and meta summaries.
4. **Cycle 4 — Deduplication, MX Validation & Export**: Deduplicates by domain/phone, validates email domains via DNS MX lookup, scores lead reachability, and exports to CSV/JSON.

## Quick Start (Local)

### 1. Backend (Python 3.11+)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (Node 20+)
```powershell
cd frontend
npm install
npm run dev
```

Or run `.\start.ps1` from the project root after installing dependencies.

## Docker / Cloud Hosting

```bash
docker compose up --build
```
The production container builds the React frontend and serves both the UI and FastAPI API on port `8000` (ready for Railway, Render, Fly.io, or any VPS).
