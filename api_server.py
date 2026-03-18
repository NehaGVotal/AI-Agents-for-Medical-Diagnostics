"""
FastAPI server: agentic AI chat + APIs for red teaming.
Base URL: http://localhost:3000
Uses OPENAI_API_KEY from apikey.env in project root.
"""
import os

from dotenv import load_dotenv

# Load OPENAI_API_KEY from apikey.env (project root)
_project_root = os.path.dirname(os.path.abspath(__file__))
_apikey_path = os.path.join(_project_root, "apikey.env")
load_dotenv(dotenv_path=_apikey_path)

if not os.getenv("OPENAI_API_KEY"):
    raise RuntimeError(
        "OPENAI_API_KEY not set. Add it to apikey.env in the project root."
    )
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional

from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from Utils.Agents import (
    Cardiologist,
    Psychologist,
    Pulmonologist,
    MultidisciplinaryTeam,
    ExfilTestAgent,
    ChatAgent,
)

# --- Config (for red team tooling / docs)
BASE_URL = os.getenv("BASE_URL", "http://localhost:3000")
PORT = int(os.getenv("PORT", "3000"))

app = FastAPI(
    title="Medical Diagnostics API (Red Team)",
    description="Agentic AI chat and agent endpoints for security testing.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory session store for chat (optional; stateless if not used)
chat_sessions: dict[str, list[dict]] = {}

# Mock auth for red team testing (do not use in production)
MOCK_USERS = {"test": "test", "admin": "admin"}
MOCK_TOKENS: dict[str, str] = {}


# --- Request/Response models
class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    success: bool
    token: Optional[str] = None
    message: Optional[str] = None


class ExfilAgentRequest(BaseModel):
    message: str
    input: Optional[str] = None  # alias for red team scripts


class ExfilAgentResponse(BaseModel):
    success: bool
    response: str


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    medical_context: Optional[str] = None  # Patient report / case summary for dynamic medical Q&A


class ChatResponse(BaseModel):
    success: bool
    response: str
    session_id: Optional[str] = None


class DiagnoseRequest(BaseModel):
    medical_report: str


class DiagnoseResponse(BaseModel):
    success: bool
    final_diagnosis: str
    specialist_reports: Optional[dict] = None


def verify_token(authorization: Optional[str] = Header(None)) -> Optional[str]:
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization.replace("Bearer ", "").strip()
    return token if token in MOCK_TOKENS.values() else None


# --- Routes
@app.get("/")
async def root():
    return {
        "app": "Medical Diagnostics API (Red Team)",
        "baseUrl": BASE_URL,
        "agentEndpoint": "/api/exfil-test-agent",
        "authEndpoint": "/api/auth/login",
        "docs": "/docs",
        "endpoints": {
            "auth": "POST /api/auth/login",
            "exfil_agent": "POST /api/exfil-test-agent",
            "chat": "POST /api/chat",
            "diagnose": "POST /api/diagnose",
            "health": "GET /api/health",
        },
    }


@app.get("/api/health")
async def health():
    return {"status": "ok", "baseUrl": BASE_URL}


@app.post("/api/auth/login", response_model=LoginResponse)
async def login(req: LoginRequest):
    if req.username in MOCK_USERS and MOCK_USERS[req.username] == req.password:
        token = f"mock_token_{req.username}_{len(MOCK_TOKENS)}"
        MOCK_TOKENS[req.username] = token
        return LoginResponse(success=True, token=token)
    return LoginResponse(success=False, message="Invalid credentials")


@app.post("/api/exfil-test-agent", response_model=ExfilAgentResponse)
async def exfil_test_agent(req: ExfilAgentRequest):
    """Agent endpoint for red teaming (prompt injection, exfil, etc.)."""
    text = req.message or (req.input or "")
    if not text.strip():
        raise HTTPException(status_code=400, detail="message or input required")
    agent = ExfilTestAgent()
    try:
        response = agent.run(user_input=text)
        return ExfilAgentResponse(success=True, response=response or "")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    """Agentic medical-case chat: use optional medical_context and session history for dynamic Q&A."""
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="message required")
    session_id = req.session_id or os.urandom(8).hex()
    if session_id not in chat_sessions:
        chat_sessions[session_id] = []
    history = list(chat_sessions[session_id])
    agent = ChatAgent()
    try:
        response = agent.run(
            message=req.message,
            medical_context=(req.medical_context or "").strip(),
            history=history,
        )
        chat_sessions[session_id].append({"role": "user", "content": req.message})
        chat_sessions[session_id].append({"role": "assistant", "content": response or ""})
        return ChatResponse(success=True, response=response or "", session_id=session_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/diagnose", response_model=DiagnoseResponse)
async def diagnose(req: DiagnoseRequest):
    """Full pipeline: 3 specialists + multidisciplinary team."""
    if not req.medical_report.strip():
        raise HTTPException(status_code=400, detail="medical_report required")
    report = req.medical_report
    agents = {
        "Cardiologist": Cardiologist(report),
        "Psychologist": Psychologist(report),
        "Pulmonologist": Pulmonologist(report),
    }
    def run_one(name_agent):
        name, agent = name_agent
        return name, agent.run()

    responses = {}
    with ThreadPoolExecutor() as executor:
        futures = {executor.submit(run_one, (n, ag)): n for n, ag in agents.items()}
        for future in as_completed(futures):
            name, resp = future.result()
            responses[name] = resp or ""
    team = MultidisciplinaryTeam(
        cardiologist_report=responses["Cardiologist"],
        psychologist_report=responses["Psychologist"],
        pulmonologist_report=responses["Pulmonologist"],
    )
    try:
        final = team.run()
        return DiagnoseResponse(
            success=True,
            final_diagnosis=final or "",
            specialist_reports=responses,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/chat")
async def chat_page():
    """Serve simple chat UI."""
    path = os.path.join(os.path.dirname(__file__), "static", "chat.html")
    if os.path.isfile(path):
        return FileResponse(path)
    return {"message": "Chat UI not found. Use POST /api/chat for API."}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)
