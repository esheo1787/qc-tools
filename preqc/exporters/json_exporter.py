import json
import math
from typing import Any, Dict


def _to_jsonable(v: Any) -> Any:
    """NaN/inf 같은 값이 있어도 JSON으로 안전하게 저장되도록 변환"""
    if isinstance(v, float):
        if math.isnan(v) or math.isinf(v):
            return None
        return float(v)
    return v


def save_case_json(case_path: str, row: Dict[str, Any], filename: str = "preqc.json"):
    out = {k: _to_jsonable(v) for k, v in row.items()}
    json_path = f"{case_path}/{filename}".replace("\\", "/")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
