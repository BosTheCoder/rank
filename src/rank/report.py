from __future__ import annotations

from pathlib import Path

from .aggregate import rank_items

_SCORE_FIELDS = ["bucket", "score", "elo", "tier", "rank", "note"]


def _detail_line(entry: dict) -> str:
    parts = []
    for f in _SCORE_FIELDS:
        if f in entry and entry[f] is not None:
            val = entry[f]
            if f == "elo":
                val = round(float(val))
            parts.append(f"{f}: {val}")
    return " · ".join(parts)


def build_report(items: dict[str, dict], mode: str, meta: dict) -> str:
    ordered = rank_items(items, mode, meta)
    lines = ["# Rank report", "", f"Mode: **{mode}** — {len(ordered)} items ranked.", ""]
    for n, (item_id, entry) in enumerate(ordered, start=1):
        label = entry.get("caption") or item_id
        lines.append(f"{n}. ![]({item_id}) **{label}**")
        detail = _detail_line(entry)
        if detail:
            lines.append(f"   {detail}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def write_report(path: Path, items: dict[str, dict], mode: str, meta: dict) -> None:
    Path(path).write_text(build_report(items, mode, meta), encoding="utf-8")
