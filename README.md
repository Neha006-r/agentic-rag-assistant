# Agentic RAG Assistant

A chatbot that decides, per question, whether to answer from a local knowledge
base (RAG), search the live web, or run a calculation — and shows you which
tool it picked and why. Built with Python/FastAPI + Groq (free LLM API) on the
backend, React + Vite on the frontend.

---

## 0. Prerequisites

- Python 3.10+ installed
- Node.js 18+ installed
- A free Groq API key: go to https://console.groq.com → sign up → API Keys →
  Create Key. Groq's free tier is generous and fast, and supports tool/function
  calling on Llama models, which is exactly what this project needs.

---

## 1. Backend setup (PowerShell)

Open PowerShell in the project folder and run these one at a time:

```powershell
cd agentic-rag-assistant\backend

python -m venv venv
venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

If PowerShell blocks the activation script with an execution-policy error, run
this once, then retry the activation line above:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

Now create your `.env` file:

```powershell
copy .env.example .env
```

Open `.env` in VS Code and paste in your real Groq key:

```
GROQ_API_KEY=gsk_your_actual_key_here
```

Build the knowledge base index (only needs to be done once, or again whenever
you add new `.txt` files to `knowledge_base/`):

```powershell
python build_index.py
```

You should see `Done. Created kb_index.faiss and kb_docs.npy`.

Start the backend server:

```powershell
uvicorn main:app --reload --port 8000
```

Leave this terminal running. Visit http://localhost:8000 in a browser — you
should see `{"status":"ok"}`.

---

## 2. Frontend setup (open a **second** PowerShell window)

```powershell
cd agentic-rag-assistant\frontend
npm install
npm run dev
```

It will print a local URL, usually `http://localhost:5173`. Open that in your
browser — you'll see the chat UI.

---

## 3. Try it out

With both servers running, test each tool:

- **Knowledge base:** "What is retrieval-augmented generation?"
- **Web search:** "What's the weather in Bangalore today?"
- **Calculator:** "What's 4832 divided by 17?"

Under each response you'll see a small tag showing which tool the agent
called and with what input — that's the "reasoning trace" that makes this
more than a plain chatbot.

---

## 4. Adding your own knowledge base

Drop any `.txt` files into `backend/knowledge_base/`, then re-run:

```powershell
python build_index.py
```

Good candidates: your HalluciGuard project notes, class notes, or any
reference material you want the assistant to be able to answer from.

---

## 5. What to put on your resume / CV

Once it's working, a good project bullet:

> Built an agentic RAG assistant that autonomously routes queries between
> document retrieval, web search, and calculation tools using function
> calling, with a React frontend visualizing the agent's tool-selection
> reasoning.

---

## 6. Project structure

```
agentic-rag-assistant/
  backend/
    main.py              FastAPI app, /chat endpoint
    agent.py             Agent loop: calls Groq, decides + runs tools
    build_index.py       One-time script to build the FAISS index
    tools/
      rag_tool.py         Knowledge base search
      search_tool.py      Web search (DuckDuckGo, no key needed)
      calculator_tool.py  Safe math evaluation
    knowledge_base/       Drop your .txt reference docs here
    requirements.txt
    .env.example
  frontend/
    src/
      App.jsx             Chat UI + tool trace display
      App.css
      main.jsx
    index.html
    package.json
    vite.config.js
```

---

## 7. Optional next steps (if you have a second weekend)

- Add a 4th tool, e.g. a weather API, to show the agent handling more variety
- Add conversation memory so it's a multi-turn chat, not one-shot Q&A
- Deploy backend to Render (same as your SmartPresence backend) and frontend
  to Vercel, and link both in your CV alongside the GitHub repo
