"""Paging for Slide list answers: when a page is too big, keep whole rows and say which offset continues."""
import json
from typing import Any

from . import generated as G


def shape(op: dict, kw: dict, data: Any) -> str | None:
    if not isinstance(data, dict) or op["method"] != "GET":
        return None
    lists = [k for k, v in data.items() if isinstance(v, list) and v and all(isinstance(r, dict) for r in v)]
    if len(lists) != 1:
        return None
    key = lists[0]
    if not {"offset", "limit"} <= {p["py"] for p in op["params"]}:
        return None  # no way to ask for the next page: the normal cut note applies
    rows = data[key]
    text = G.render(data, frozenset(p["py"] for p in op["params"]), strict=op["cls"] != "read" or not G.DROP_STRICT_ONLY)
    if not text.startswith('{"truncated"') or len(rows) < 2:
        return None
    start = int(kw.get("offset") or 0)
    k = len(rows)
    while k > 1:
        k //= 2
        part = {**data, key: rows[:k]}
        out = G.render(part, frozenset(p["py"] for p in op["params"]), strict=True)
        if not out.startswith('{"truncated"') and len(out) <= G.MAX_CHARS:
            body = json.loads(out)
            body.pop("links", None)
            pg = body.get("pagination")
            if isinstance(pg, dict):
                pg.pop("next_offset", None)
                pg.pop("next", None)
            body["_truncated"] = (f"Only the first {k} of {len(rows)} rows of this page fit. "
                                  f"Continue with offset={start + k} (use limit={k} or less).")
            return json.dumps(body, ensure_ascii=False, separators=(",", ":"))
    return None
