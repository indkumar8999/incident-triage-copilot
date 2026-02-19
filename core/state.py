from typing import TypedDict, List, Dict, Any, Optional

class Hypothesis(TypedDict):
    cause: str
    confidence: float
    evidence: List[str]

class TriageResult(TypedDict):
    category: str
    severity_guess: str
    hypotheses: List[Hypothesis]
    runbook: List[str]
    suggested_fix: List[str]
    questions_for_user: List[str]
    slack_summary: str

class IncidentState(TypedDict):
    text: str
    parsed: Dict[str, Any]
    category: str
    result: Optional[TriageResult]
