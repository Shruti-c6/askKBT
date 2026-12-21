# askKBT — AI-Powered College Assistant & Information Portal for KBTCOE, Nashik

A full-stack, RAG-powered AI college chatbot and university information portal for **Maratha Vidya Prasarak Samaj's Karmaveer Adv. Baburao Ganpatrao Thakare College of Engineering (KBTCOE), Nashik** (`https://kbtcoe.org/`).

## Key Features

- **Modern University Portal (10 Sections):** Home, About KBTCOE, Departments (all 11 official departments), Academic Programmes (UG/PG/PhD), Admissions & Scholarships, Training & Placements, Campus Facilities, Student Activities & Notices (current vs. archived), Ask askKBT AI Workspace, and Contact.
- **RAG Pipeline & Persistent Vector Database:**
  - Live scraper (`scripts/ingest_kbtcoe.py`) pulling public pages from `https://kbtcoe.org/` with canonical source URLs.
  - Overlapping chunking with HTML & PDF extraction (`beautifulsoup4`, `pypdf`).
  - Persistent hybrid vector index (`data/vector_index/`): word + character n-gram TF-IDF vectors (typo/spelling tolerant) with optional upgrade to **Gemini** or **OpenAI** dense embeddings.
  - Grounded source citations on every response.
- **Pluggable AI / LLM Engine:**
  - Works out of the box in **Local RAG Extractive Mode** (no hallucination, zero external API keys required).
  - Seamlessly upgrades to **Google Gemini**, **OpenAI / OpenAI-compatible APIs**, or **Ollama** via `.env`.
- **Multilingual Support:** English, Marathi (`मराठी`), and Hindi (`हिंदी`).
- **Additional AI Features:** PDF Chat (session-isolated upload & Q&A), Smart Semantic Search, Voice Input (Web Speech STT), Text-to-Speech (Web Speech TTS), Specialized Assistant Modes (General, Admission, Department, Placement, PDF).
- **Secure Admin Dashboard (`/admin`):** `bcrypt` password hashing, CSRF protection, rate-limited login, full CRUD for knowledge documents and notices, official PDF upload & indexing, vector DB rebuild button, chat analytics, and contact enquiries.

## Project Structure

```
askKBT-main/
├── app.py                     # Flask entry point, security headers, DB/admin bootstrap
├── config.py                  # Environment-driven configuration (.env)
├── models.py                  # SQLAlchemy models (SQLite)
├── college_info.json          # Verified core metadata (backward-compatible)
├── .env.example               # Template for API keys and admin credentials
├── requirements.txt
├── services/
│   ├── scraper.py             # Official kbtcoe.org fetcher
│   ├── document_processor.py  # HTML/PDF extraction, cleaning, chunking
│   ├── vector_store.py        # Persistent hybrid/dense vector database
│   ├── llm_service.py         # Gemini / OpenAI / Ollama / Local RAG synthesizer
│   ├── chatbot_service.py     # Intent, language, spell-alias, conversation memory
│   ├── knowledge_service.py   # SQLite <-> VectorStore synchronization
│   ├── college_data.py        # Verified structured portal metadata + source URLs
│   └── rate_limiter.py        # Sliding-window rate limiter
├── routes/
│   ├── main.py                # Portal pages
│   ├── api.py                 # /chatbot, /api/chat, /api/search, /api/upload-pdf, ...
│   └── admin.py               # Authenticated admin dashboard blueprint
├── scripts/
│   └── ingest_kbtcoe.py       # Official kbtcoe.org scraper & indexer
├── templates/                 # Responsive Bootstrap 5 + Navy/White Jinja templates
└── static/                    # CSS design system, JS chat/voice engine, campus image
```

## Quick Setup (Local)

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure environment (optional for full generative AI & custom admin password):**
   Copy `.env.example` to `.env`:
   - Set `ADMIN_USERNAME` and `ADMIN_PASSWORD` (if omitted, a random password is generated on first launch and saved to `data/.initial_admin_credentials.txt`).
   - For full generative **English / Marathi / Hindi** answers, set `GEMINI_API_KEY` (or `OPENAI_API_KEY` / `OLLAMA_BASE_URL`).

3. **Ingest official KBTCOE website pages into SQLite + Vector DB:**
   ```bash
   python scripts/ingest_kbtcoe.py
   ```

4. **Run the application:**
   ```bash
   python app.py
   ```
   - Portal: `http://127.0.0.1:5000`
   - AI Workspace: `http://127.0.0.1:5000/ask`
   - Admin Dashboard: `http://127.0.0.1:5000/admin/login`

## Verification Notes

- Verified directly against `https://kbtcoe.org/`: establishment year is **1999** (older `college_info.json` previously listed `1983`), Principal is **Dr. Satish R. Devane**, official email is **principal@kbtcoe.org**, and phone is **0253-2571439 / 0253-2582891**.
- Time-sensitive information (annual FRA fees, CAP dates, exam timetables, latest batch placement statistics) is flagged for verification on official `kbtcoe.org` pages.
- No API keys or admin passwords are hardcoded in source code or exposed to frontend JavaScript.
