from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List


class CacheService:
    def __init__(self, cache_file: Path):
        self.cache_file = cache_file
        self.cache_file.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> Dict[str, Any]:
        if not self.cache_file.exists():
            return {"generated_at": "", "products": [], "optionals": []}

        with self.cache_file.open("r", encoding="utf-8-sig") as fh:
            return json.load(fh)

    def save(self, products: List[Dict[str, Any]], optionals: List[Dict[str, Any]]) -> None:
        payload = {
            "generated_at": datetime.now().isoformat(),
            "products": products,
            "optionals": optionals,
        }
        with self.cache_file.open("w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
