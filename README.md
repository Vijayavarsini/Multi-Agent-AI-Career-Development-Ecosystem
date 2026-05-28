# 🚀 Personalized Career Agentic Ecosystem

An AI-powered, multi-agent career management system built with FastAPI and React, orchestrated via a LangGraph pipeline.

## ✨ Features

- **LangGraph Career Pipeline** – Profile → Gap Analysis → Strategy → Schedule
- **Resume + GitHub profiling** – Extracts skills and experience from your resume and repos
- **Personalized roadmap** – Phases, weekly tasks, projects, and certifications
- **Schedule + .ics export** – Generates a weekly study schedule
- **Chat interface** – AI career coach with persistent memory (ChromaDB)
- **Dashboard** – Skill radar chart, gap analysis, and pipeline status
- **Auth system** – Per-user registration/login with JWT tokens

---

## 🏗️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11+, FastAPI, SQLAlchemy (async) |
| AI Agents | OpenAI-compatible API (OpenAI/Groq) |
| Vector DB | ChromaDB (local persistent) |
| Database | SQLite (aiosqlite) |
| Frontend | React 18, Vite, TailwindCSS, Zustand |
| Auth | JWT (python-jose), bcrypt |

---

## 📁 Project Structure

```
career-ecosystem/
├── backend/
│   ├── agents/                # AI agent modules
│   │   ├── profiler_agent.py
│   │   ├── strategist_agent.py
│   │   ├── scheduler_agent.py
│   │   └── chat_agent.py
│   ├── api/                   # FastAPI route handlers
│   │   ├── auth.py
│   │   ├── agents.py
│   │   ├── resume.py
│   │   ├── chat.py
│   │   ├── dashboard.py
│   │   └── export.py
│   ├── core/                  # Config and security
│   │   ├── config.py
│   │   └── security.py
│   ├── db/                    # Database models and schemas
│   │   ├── database.py
│   │   ├── models.py
│   │   └── schemas.py
│   ├── memory/                # ChromaDB vector memory
│   │   └── vector_store.py
│   ├── services/              # External service wrappers
│   │   ├── llm_service.py
│   │   ├── pdf_service.py
│   │   └── github_service.py
│   ├── utils/
│   ├── main.py
│   ├── requirements.txt
│   └── .env
├── frontend/
│   ├── src/
│   │   ├── components/layout/ # Sidebar, Header, Layout
│   │   ├── pages/             # All page components
│   │   ├── services/api.js    # Axios API service
│   │   ├── store/             # Zustand state stores
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   ├── vite.config.js
│   └── tailwind.config.js
└── README.md
```

---

## 🪟 Windows Setup (Step-by-Step)

### Prerequisites
- Python 3.11+ → https://www.python.org/downloads/
- Node.js 18+ → https://nodejs.org/
- Git → https://git-scm.com/

### Step 1 – Clone / Extract Project

```powershell
# If you have the ZIP file:
Expand-Archive career-ecosystem.zip -DestinationPath C:\Projects\
cd C:\Projects\career-ecosystem
```

### Step 2 – Backend Setup

```powershell
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Step 3 – Configure Environment

```powershell
# Copy sample .env (already present as .env)
# Open .env in notepad and set your OpenAI API key:
notepad .env
```

Edit `.env`:
```
OPENAI_API_KEY=sk-your-actual-openai-key-here
OPENAI_MODEL=gpt-4o-mini
SECRET_KEY=my-random-secure-secret-key-123
```

### Step 4 – Run Backend

```powershell
# Make sure venv is activated (you'll see (venv) in prompt)
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Backend will be available at: http://localhost:8000
API docs at: http://localhost:8000/docs

### Step 5 – Frontend Setup (new PowerShell tab)

```powershell
cd C:\Projects\career-ecosystem\frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

Frontend will be available at: http://localhost:5173

---

## 🎮 How to Use

1. **Register** – Create an account at http://localhost:5173/register
2. **Set Goal** – Go to Profile and set your career goal (optional)
3. **Upload Resume** – Go to Upload and add your PDF resume
4. **Run Pipeline** – Go to AI Agents → Run Career Pipeline
5. **Pick Role (if prompted)** – Choose from suggested roles
6. **Explore Roadmap** – View phases, weekly tasks, projects, and resources
7. **Export PDF** – Download the roadmap PDF from the Roadmap page
8. **Chat** – Ask the AI career coach anything
9. **Dashboard** – Track skill gaps and progress

---

## ⚙️ Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENAI_API_KEY` | OpenAI API key | optional (if using Groq) |
| `OPENAI_MODEL` | OpenAI model name | `gpt-4o-mini` |
| `GROQ_API` | Groq API key | optional (if using OpenAI) |
| `GROQ_MODEL` | Groq model name | `llama-3.1-70b-versatile` |
| `GITHUB_TOKEN` | GitHub API token (optional) | empty |
| `SECRET_KEY` | JWT signing secret | Change this! |

---

## 🧪 Testing the System

1. Register a new user
2. Upload `sample_resume.txt` as PDF (or create your own resume PDF)
3. Run the Career Pipeline
4. Check Dashboard for skill radar
5. Go to Roadmap to see your personalized plan
6. Export PDF and verify weekly tasks/resources
7. Chat with the AI coach

---

## 📦 Creating a ZIP

```powershell
# From the parent directory of career-ecosystem/
Compress-Archive -Path career-ecosystem -DestinationPath career-ecosystem.zip
```

---

## ❗ Troubleshooting

**`ModuleNotFoundError`** → Make sure venv is activated: `venv\Scripts\activate`

**`OPENAI_API_KEY not set`** → Edit `backend/.env` with your key

**PDF extraction returns empty** → Ensure PDF is text-based, not a scanned image

**ChromaDB errors** → Delete `backend/chroma_db/` folder and restart

**Frontend can't connect** → Ensure backend is running on port 8000

**Port 8000 in use** → Run with `--port 8001` and update vite.config.js proxy


uvicorn main:app --reload --port 8000- in backend
npm run dev - frontend