import os
from secrets import compare_digest
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.agent.graph import ask_agent
from app.guardrails.input_guard import EMPLOYEE_ID
from app.guardrails.output_guard import sanitize
from app.tickets import TicketCreate, TicketId, TicketResult, current_employee
from app.tools import mcp_client


async def authorize(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))],
):
    expected = os.getenv("HELPDESK_API_TOKEN", "").strip()
    if not expected or not credentials or not compare_digest(
        credentials.credentials.encode(), expected.encode()
    ):
        raise HTTPException(401, "Unauthorized", headers={"WWW-Authenticate": "Bearer"})
    if not EMPLOYEE_ID.fullmatch(current_employee()):
        raise HTTPException(403, "Access denied")
    if request.query_params or "x-employee-id" in request.headers:
        raise HTTPException(400, "Unexpected request parameters")


app = FastAPI(title="HR/IT Helpdesk", dependencies=[Depends(authorize)])
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, exc: RequestValidationError):
    return JSONResponse({"detail": "Invalid request"}, status_code=422)


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1, max_length=500, pattern=r"\S")


class ChatResponse(BaseModel):
    answer: str
    sources: list[dict[str, str]]
    route: Literal["rag", "mcp", "ticket", "refusal", "error"]
    blocked: bool

    @field_validator("answer")
    @classmethod
    def clean_answer(cls, value):
        return sanitize(value)

    @field_validator("sources")
    @classmethod
    def clean_sources(cls, sources):
        return [
            {key: sanitize(value) for key, value in source.items()
             if key in {"file", "policy_id", "section"}}
            for source in sources
        ]


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/api/chat")
async def chat(body: ChatRequest) -> ChatResponse:
    try:
        return ChatResponse.model_validate(await ask_agent(body.message))
    except Exception:
        return ChatResponse(answer="Request unavailable.", sources=[], route="error", blocked=True)


@app.post("/api/tickets", status_code=201)
async def create_ticket(body: TicketCreate) -> TicketResult:
    try:
        return await mcp_client.create_ticket(body)
    except Exception:
        raise HTTPException(503, "Ticket service unavailable") from None


@app.get("/api/tickets/{ticket_id}")
async def ticket_status(ticket_id: TicketId) -> TicketResult:
    try:
        result = await mcp_client.get_ticket_status(ticket_id)
    except Exception:
        raise HTTPException(503, "Ticket service unavailable") from None
    if result is None:
        raise HTTPException(404, "Ticket not found")
    return result
