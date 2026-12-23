"""Paging for Slide list answers: when a page is too big, keep whole rows and say which offset continues."""
import json
from typing import Any

from . import generated as G


def shape(op: dict, kw: dict, data: Any) -> str | None:
    if not (isinstance(data, dict) and isinstance(data.get("data"), list)) or op["method"] != "GET":
        return None
    rows = data["data"]
    text = G.render(data, frozenset(p["py"] for p in op["params"]), strict=op["cls"] != "read" or not G.DROP_STRICT_ONLY)
    if not text.startswith('{"truncated"') or len(rows) < 2:
        return None
    start = int(kw.get("offset") or 0)
    k = len(rows)
    while k > 1:
        k //= 2
        part = {**data, "data": rows[:k]}
        out = G.render(part, frozenset(p["py"] for p in op["params"]), strict=True)
        if not out.startswith('{"truncated"') and len(out) <= G.MAX_CHARS:
            body = json.loads(out)
            body["_truncated"] = (f"Only the first {k} of {len(rows)} rows of this page fit. "
                                  f"Continue with offset={start + k} (use limit={k} or less).")
            return json.dumps(body, ensure_ascii=False, separators=(",", ":"))
    return None
