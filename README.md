# Domain Agent
Store and retrieve industry-specific discovery questions with optional AI-powered similarity matching. Built with FastAPI.

## What It Does
- Browse discovery questions by industry through a web interface
- Add/update industries via admin dashboard or API
- AI suggests similar industries when exact matches aren't found (requires Ollama)

## Setup
```bash
# Clone and install
git clone <your-repo-url>
cd domain_Agent
python3 -m venv venv
source venv/bin/activate
pip install fastapi uvicorn httpx sqlmodel

# Run
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/ to use the app, or `/admin.html` to add industries.

## Quick API Examples

**Add an industry:**
```bash
curl -X POST http://127.0.0.1:8000/api/questions \
  -H "Content-Type: application/json" \
  -d '{"industryKeyword":"Manufacturing","questions":["Question 1","Question 2"]}'
```

**Update questions:**
```bash
curl -X PUT http://127.0.0.1:8000/api/questions/Manufacturing \
  -H "Content-Type: application/json" \
  -d '{"questions":["New question 1","New question 2"]}'
```

**List all industries:**
```bash
curl http://127.0.0.1:8000/api/industries
```

## Optional: Enable AI Similarity

If you want the AI to suggest similar industries when there's no exact match:

1. Install Ollama from https://ollama.ai
2. Run `ollama pull llama3:8b`
3. Keep Ollama running in the background

The app works fine without this—you just won't get similarity suggestions.

## Troubleshooting

**Browser showing old data?** Use private/incognito mode or hard refresh (`Cmd+Shift+R`).

**"command not found: uvicorn"?** Activate your venv first: `source venv/bin/activate`

**Need a fresh start?** Delete `database.db` and restart the server.
