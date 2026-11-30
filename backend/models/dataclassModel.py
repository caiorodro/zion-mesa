from dataclasses import asdict
import json


class DataclassModel:
    def model_dump(self):
        return asdict(self)

    def model_dump_json(self):
        return json.dumps(self.model_dump(), ensure_ascii=False, default=str)

    def dict(self):
        return self.model_dump()
