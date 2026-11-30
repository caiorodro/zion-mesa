from __future__ import annotations

from dataclasses import asdict


class DataclassModel:
    def to_dict(self) -> dict:
        return asdict(self)
