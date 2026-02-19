import json
import re
from typing import Any, Dict, Optional

_JSON_RE = re.compile(r"\{.*\}", re.DOTALL)

def extract_json_obj(text: str) -> Optional[Dict[str, Any]]:
    """Best-effort JSON object extraction from LLM output."""
    m = _JSON_RE.search(text)
    if not m:
        return None
    candidate = m.group(0).strip()
    try:
        return json.loads(candidate)
    except Exception:
        # Try a small repair: replace smart quotes, remove trailing commas
        repaired = candidate.replace("“", '"').replace("”", '"').replace("’", "'")
        repaired = re.sub(r",\s*([}\]])", r"\1", repaired)
        try:
            return json.loads(repaired)
        except Exception:
            return None
