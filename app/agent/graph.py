import asyncio
import os

from langgraph.graph import END, START, StateGraph

from app.agent.router import route_question, ticket_details
from app.tickets import TicketCreate
from app.tools.mcp_client import create_ticket, get_ticket_status
from app.agent.state import AgentState
from app.guardrails.input_guard import validate
from app.guardrails.output_guard import sanitize
from app.rag.answer_generator import generate_policy_answer
from app.tools.mcp_client import fetch_record, format_record


async def check_input(state: AgentState) -> AgentState:
    text = validate(state["question"], state["identity"])
    return {"question": text, "blocked": not text}


async def route(state: AgentState) -> AgentState:
    destination, field = route_question(state["question"])
    return {"route": destination, "field": field}


async def policy(state: AgentState) -> AgentState:
    result = await asyncio.to_thread(generate_policy_answer, state["question"])
    return {"answer": result["answer"], "sources": result["sources"]}


async def personal(state: AgentState) -> AgentState:
    data = await fetch_record(state["field"], state["identity"])
    return {
        "answer": format_record(
            state["field"],
            data,
            state["question"]
        )
    }


async def ticket(state: AgentState) -> AgentState:
    if state["field"] == "create":
        category, details = ticket_details(state["question"])
        try:
            request = TicketCreate(
                category=category, subject=f"{category} support request", description=details
            )
        except ValueError:
            return await refuse(state)
        result = await create_ticket(request)
        prefix = "Created "
    else:
        result = await get_ticket_status(int(state["field"]))
        if result is None:
            return {"answer": "Ticket not found.", "blocked": True}
        prefix = ""
    return {"answer": f"{prefix}{result.category} ticket #{result.ticket_id} ({result.status})."}


async def refuse(state: AgentState) -> AgentState:
    return {
        "answer": "Please ask about an HR or IT policy or your own work details, leave balance or devices.",
        "route": "refusal",
        "blocked": True,
    }


async def check_output(state: AgentState) -> AgentState:
    return {"answer": sanitize(state["answer"])}


def _build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("input", check_input)
    graph.add_node("router", route)
    graph.add_node("rag", policy)
    graph.add_node("mcp", personal)
    graph.add_node("ticket", ticket)
    graph.add_node("refusal", refuse)
    graph.add_node("output", check_output)
    graph.add_edge(START, "input")
    graph.add_conditional_edges(
        "input", lambda s: s["blocked"], {True: "refusal", False: "router"}
    )
    destinations = ["rag", "mcp", "ticket", "refusal"]
    graph.add_conditional_edges("router", lambda s: s["route"], destinations)
    for node in destinations:
        graph.add_edge(node, "output")
    graph.add_edge("output", END)
    return graph.compile()


_GRAPH = _build_graph()


async def ask_agent(question: str) -> dict:
    try:
        result = await _GRAPH.ainvoke({
            "question": question,
            "identity": os.getenv("DEMO_EMPLOYEE_ID", "E102").strip().upper(),
            "sources": [],
            "blocked": False,
        })
        return {key: result[key] for key in ("answer", "sources", "route", "blocked")}
    except Exception:
        return {
            "answer": "I couldn't complete your request. Please try again later.",
            "sources": [],
            "route": "error",
            "blocked": True,
        }
