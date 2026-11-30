from __future__ import annotations

import json
from pathlib import Path
from typing import List


class HistoryService:
    def __init__(self, history_file: Path):
        self.history_file = history_file
        self.history_file.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> List[str]:
        if not self.history_file.exists():
            return []
        with self.history_file.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
            return [str(item) for item in data if str(item).strip()]

    def append_items(self, descriptions: List[str], limit: int = 15) -> List[str]:
        existing = self.load()
        merged = [item for item in descriptions if item.strip()] + existing

        seen = set()
        unique_ordered = []
        for item in merged:
            key = item.lower().strip()
            if key in seen:
                continue
            seen.add(key)
            unique_ordered.append(item)

        result = unique_ordered[:limit]
        with self.history_file.open("w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
        return result
