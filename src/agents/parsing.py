"""
Robust extraction of an agent's JSON summary.

The old approach (text.rfind("{") .. rfind("}")) grabbed the *innermost*
trailing object — e.g. a nested {"confirmed": true} inside a larger summary —
which parses fine but lacks the keys the caller needs. This scans every
balanced JSON object and prefers the last one carrying the required keys.
"""
import json
import re


def extract_agent_json(text: str, required_keys: tuple[str, ...] = ()) -> dict | None:
    """Return the last balanced JSON object in `text` containing all
    `required_keys`; fall back to the last parseable object, else None."""
    candidates: list[dict] = []
    for match in re.finditer(r"\{", text):
        start = match.start()
        depth = 0
        for i in range(start, len(text)):
            ch = text[i]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        obj = json.loads(text[start:i + 1])
                        if isinstance(obj, dict):
                            candidates.append(obj)
                    except Exception:
                        pass
                    break
    for obj in reversed(candidates):
        if all(k in obj for k in required_keys):
            return obj
    return candidates[-1] if candidates else None
