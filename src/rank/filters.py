from __future__ import annotations

ALLOWED_FIELDS = {"bucket", "score", "elo", "tier", "rank"}
_OPS = [">=", "<=", "=", ">", "<"]


def _coerce(raw: str):
    try:
        return int(raw)
    except ValueError:
        try:
            return float(raw)
        except ValueError:
            return raw


def parse_filter(expr: str) -> tuple[str, str, object]:
    for op in _OPS:
        if op in expr:
            field, raw = expr.split(op, 1)
            field = field.strip()
            if field not in ALLOWED_FIELDS:
                raise ValueError(f"Unknown filter field: {field!r}")
            return field, op, _coerce(raw.strip())
    raise ValueError(f"Malformed filter expression: {expr!r}")


def _match(value, op: str, target) -> bool:
    if value is None:
        return False
    if op == "=":
        return str(value) == str(target)
    # numeric comparisons
    try:
        v = float(value)
        t = float(target)
    except (TypeError, ValueError):
        return False
    return {
        ">=": v >= t,
        "<=": v <= t,
        ">": v > t,
        "<": v < t,
    }[op]


def apply_filter(items: dict[str, dict], expr: str | None) -> list[str]:
    if expr is None:
        return [k for k, v in items.items() if not v.get("missing")]
    field, op, target = parse_filter(expr)
    out = []
    for k, v in items.items():
        if v.get("missing"):
            continue
        if _match(v.get(field), op, target):
            out.append(k)
    return out
