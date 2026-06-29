from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Item:
    id: str
    renderer: str
    payload: dict
    caption: str | None = None
    meta: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "renderer": self.renderer,
            "payload": self.payload,
            "caption": self.caption,
            "meta": self.meta,
        }
