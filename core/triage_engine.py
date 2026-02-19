import os
import sys
from dotenv import load_dotenv
from langgraph.graph import StateGraph, END
from langchain_ollama import ChatOllama

from core.state import IncidentState, TriageResult
from core.tools.log_parser import parse_incident
from core.util.json_extract import extract_json_obj
from core import prompts

load_dotenv()

MODEL = os.getenv("MODEL", "llama3.2:3b")
_llm = ChatOllama(model=MODEL, temperature=0)

def _invoke(prompt: str) -> str:
    # Avoid stdout logging (important for MCP stdio transport)
    try:
        return _llm.invoke(prompt).content.strip()
    except Exception as e:
        print(f"LLM invoke failed: {e}", file=sys.stderr)
        raise

def node_parse(state: IncidentState):
    return {"parsed": parse_incident(state["text"])}

def node_classify(state: IncidentState):
    hints = ", ".join(state["parsed"].get("hints", [])) or "none"
    exc = state["parsed"].get("exception") or "none"
    service = state["parsed"].get("service_hint") or "none"

    prompt = prompts.CLASSIFY_PROMPT.format(
        labels=", ".join(prompts.ALLOWED),
        exception=exc,
        hints=hints,
        service=service,
        text=state["text"],
    )
    label = _invoke(prompt).lower()
    if label not in prompts.ALLOWED:
        label = "unknown"
    return {"category": label}

def _generate_with(prompt_template: str, state: IncidentState) -> TriageResult:
    prompt = prompt_template.format(
        category=state["category"],
        text=state["text"],
        json_spec=prompts.BASE_JSON_SPEC
    )
    raw = _invoke(prompt)
    obj = extract_json_obj(raw)

    if not isinstance(obj, dict):
        # fallback minimal result
        return {
            "category": state["category"],
            "severity_guess": "P2",
            "hypotheses": [{"cause": "Model did not return valid JSON", "confidence": 0.2, "evidence": []}],
            "runbook": ["Collect more logs/stacktrace and retry", "Identify service, env, and time window"],
            "suggested_fix": ["Retry with more context", "Ensure model returns JSON"],
            "questions_for_user": ["Can you paste the full error and 20-30 surrounding log lines?"],
            "slack_summary": f"{state['category'].upper()} incident triage: need more context."
        }

    # Force category to match routing decision
    obj["category"] = state["category"]
    # Provide defaults if missing keys
    obj.setdefault("severity_guess", "P2")
    obj.setdefault("hypotheses", [])
    obj.setdefault("runbook", [])
    obj.setdefault("suggested_fix", [])
    obj.setdefault("questions_for_user", [])
    obj.setdefault("slack_summary", "")
    return obj  # type: ignore[return-value]

def node_generate_kafka(state: IncidentState):
    return {"result": _generate_with(prompts.KAFKA_PROMPT, state)}

def node_generate_database(state: IncidentState):
    return {"result": _generate_with(prompts.DATABASE_PROMPT, state)}

def node_generate_auth(state: IncidentState):
    return {"result": _generate_with(prompts.AUTH_PROMPT, state)}

def node_generate_network(state: IncidentState):
    return {"result": _generate_with(prompts.NETWORK_PROMPT, state)}

def node_generate_memory(state: IncidentState):
    return {"result": _generate_with(prompts.MEMORY_PROMPT, state)}

def node_generate_config(state: IncidentState):
    return {"result": _generate_with(prompts.CONFIG_PROMPT, state)}

def node_generate_generic(state: IncidentState):
    return {"result": _generate_with(prompts.GENERIC_PROMPT, state)}

def node_verify(state: IncidentState):
    res = state.get("result")
    if not res:
        return {}

    questions = res.get("questions_for_user", [])
    hyps = res.get("hypotheses", [])

    # Guardrail: hypotheses must cite evidence
    for h in hyps:
        ev = h.get("evidence") or []
        if not ev:
            # demote confidence and ask for info
            h["confidence"] = min(float(h.get("confidence", 0.3)), 0.35)
            questions.append("Need more evidence from logs/metrics to support root cause. Please share more context.")

        # clamp confidence
        try:
            h["confidence"] = max(0.0, min(1.0, float(h.get("confidence", 0.3))))
        except Exception:
            h["confidence"] = 0.3

        # cap evidence count
        if isinstance(ev, list) and len(ev) > 4:
            h["evidence"] = ev[:4]

    # ensure runbook is not empty
    if not res.get("runbook"):
        res["runbook"] = ["Identify impacted service/env", "Collect full stack trace + recent deploy info", "Check relevant dashboards/logs"]

    # de-dupe questions
    deduped = []
    seen = set()
    for q in questions:
        k = str(q).strip().lower()
        if k and k not in seen:
            seen.add(k)
            deduped.append(str(q).strip())
    res["questions_for_user"] = deduped[:6]

    # slack summary fallback
    if not res.get("slack_summary"):
        res["slack_summary"] = f"{res.get('severity_guess','P2')} {state.get('category','unknown')} incident triage generated."

    return {"result": res}

def route_from_category(state: IncidentState) -> str:
    cat = state.get("category", "unknown")
    if cat == "kafka":
        return "gen_kafka"
    if cat == "database":
        return "gen_database"
    if cat == "auth":
        return "gen_auth"
    if cat == "network":
        return "gen_network"
    if cat == "memory":
        return "gen_memory"
    if cat == "config":
        return "gen_config"
    return "gen_generic"

def build_graph():
    g = StateGraph(IncidentState)
    g.add_node("parse", node_parse)
    g.add_node("classify", node_classify)

    g.add_node("gen_kafka", node_generate_kafka)
    g.add_node("gen_database", node_generate_database)
    g.add_node("gen_auth", node_generate_auth)
    g.add_node("gen_network", node_generate_network)
    g.add_node("gen_memory", node_generate_memory)
    g.add_node("gen_config", node_generate_config)
    g.add_node("gen_generic", node_generate_generic)

    g.add_node("verify", node_verify)

    g.set_entry_point("parse")
    g.add_edge("parse", "classify")

    g.add_conditional_edges(
        "classify",
        route_from_category,
        {
            "gen_kafka": "gen_kafka",
            "gen_database": "gen_database",
            "gen_auth": "gen_auth",
            "gen_network": "gen_network",
            "gen_memory": "gen_memory",
            "gen_config": "gen_config",
            "gen_generic": "gen_generic",
        }
    )

    for n in ["gen_kafka","gen_database","gen_auth","gen_network","gen_memory","gen_config","gen_generic"]:
        g.add_edge(n, "verify")

    g.add_edge("verify", END)
    return g.compile()

_graph = build_graph()

def triage(text: str) -> TriageResult:
    state: IncidentState = {"text": text, "parsed": {}, "category": "unknown", "result": None}
    out = _graph.invoke(state)
    return out["result"]  # type: ignore[return-value]
