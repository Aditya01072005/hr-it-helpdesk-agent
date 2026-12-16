import asyncio
import os

from langgraph.graph import END, START, StateGraph

from app.agent.router import route_question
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
    graph.add_node("refusal", refuse)
    graph.add_node("output", check_output)
    graph.add_edge(START, "input")
    graph.add_conditional_edges(
        "input", lambda s: s["blocked"], {True: "refusal", False: "router"}
    )
    graph.add_conditional_edges("router", lambda s: s["route"], ["rag", "mcp", "refusal"])
    for node in ("rag", "mcp", "refusal"):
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
