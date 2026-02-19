import re
from typing import Dict, Any, List

EXCEPTION_RE = re.compile(r"([a-zA-Z_][\w\.]*Exception|OutOfMemoryError|StackOverflowError)")
SERVICE_RE = re.compile(r"(?:service|svc|app|clientId|groupId)\s*[=:]\s*([a-zA-Z0-9\-_\.]+)", re.IGNORECASE)

def parse_incident(text: str) -> Dict[str, Any]:
    exc = None
    m = EXCEPTION_RE.search(text)
    if m:
        exc = m.group(1)

    service = None
    sm = SERVICE_RE.search(text)
    if sm:
        service = sm.group(1)

    lower = text.lower()
    hints: List[str] = []
    if any(x in lower for x in ["hikari", "jdbc", "sql", "deadlock", "relation does not exist", "too many connections"]):
        hints.append("database")
    if any(x in lower for x in ["kafka", "consumer", "producer", "rebalance", "lag", "offset", "broker"]):
        hints.append("kafka")
    if any(x in lower for x in ["401", "403", "oauth", "invalid_client", "jwt", "token", "saml"]):
        hints.append("auth")
    if any(x in lower for x in ["timeout", "socket", "connection reset", "dns", "refused", "gateway"]):
        hints.append("network")
    if any(x in lower for x in ["outofmemory", "gc overhead", "heap", "metaspace", "oom", "stack overflow"]):
        hints.append("memory")
    if any(x in lower for x in ["config", "property", "yaml", "env var", "misconfig", "feature flag"]):
        hints.append("config")

    return {
        "exception": exc,
        "service_hint": service,
        "hints": hints[:3],
    }
