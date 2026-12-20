"""Assemble explicit inventory fragments; no live inspection or enforcement."""
from .core import validate

_SECTIONS = ("agents", "tools", "rules")


def assemble(fragments):
    """Compose bounded versioned fragments, validating references in the whole.

    No collision resolution, implicit grants, or proof of runtime observation.
    Fragments are operator-supplied data, not authorization.
    """
    if not isinstance(fragments, (list, tuple)) or not 1 <= len(fragments) <= 16:
        raise ValueError("invalid fragment count")
    merged = {"schema_version": 1, **{section: [] for section in _SECTIONS}}
    for fragment in fragments:
        if (not isinstance(fragment, dict) or set(fragment) != {"schema_version", *_SECTIONS}
                or type(fragment["schema_version"]) is not int or fragment["schema_version"] != 1):
            raise ValueError("invalid fragment")
        for section in _SECTIONS:
            items = fragment[section]
            if not isinstance(items, list) or len(merged[section]) + len(items) > 10_000:
                raise ValueError("invalid fragment collection")
            merged[section].extend(items)
    if validate(merged):
        raise ValueError("assembled manifest invalid or conflicting")
    # Canonical ordering makes output independent of fragment order.
    return {"schema_version": 1,
            "agents": [dict(row) for row in sorted(merged["agents"], key=lambda x: x["id"])],
            "tools": [dict(row) for row in sorted(merged["tools"], key=lambda x: x["id"])],
            "rules": [dict(row) for row in sorted(merged["rules"], key=lambda x: (x["agent_id"], x["tool_id"], x["effect"]))]}
