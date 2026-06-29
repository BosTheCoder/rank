from __future__ import annotations

import csv
import json
from pathlib import Path

import yaml

_CANDIDATES = ["captions.json", "captions.yaml", "captions.csv"]


def _parse(path: Path) -> dict[str, str]:
    suffix = path.suffix.lower()
    text = path.read_text(encoding="utf-8")
    if suffix == ".json":
        data = json.loads(text)
    elif suffix in (".yaml", ".yml"):
        data = yaml.safe_load(text)
    elif suffix == ".csv":
        data = {}
        reader = csv.reader(text.splitlines())
        for row in reader:
            if not row or len(row) < 2:
                continue
            key, val = row[0].strip(), row[1].strip()
            if key.lower() == "filename" and val.lower() == "caption":
                continue  # header row
            data[key] = val
        return data
    else:
        return {}
    if not isinstance(data, dict):
        raise ValueError("captions must be a mapping of filename -> caption")
    return {str(k): str(v) for k, v in data.items()}


def load_captions(
    folder: Path, explicit: Path | None = None
) -> tuple[dict[str, str], list[str]]:
    folder = Path(folder)
    warnings: list[str] = []

    paths: list[Path]
    if explicit is not None:
        paths = [Path(explicit)]
    else:
        paths = [folder / name for name in _CANDIDATES]

    for path in paths:
        if not path.exists():
            continue
        try:
            return _parse(path), warnings
        except Exception as exc:  # malformed -> warn, fall through
            warnings.append(f"Could not parse captions file {path.name}: {exc}")
            return {}, warnings
    return {}, warnings
