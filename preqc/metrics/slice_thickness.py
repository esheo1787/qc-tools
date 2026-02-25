from typing import Dict, Tuple


def compute_slice_thickness(
    spacing: Tuple[float, float, float],
    thresholds: Dict
) -> Dict[str, object]:
    """
    spacing: (sx, sy, sz)
    thresholds["slice_thickness"] 사용
    """
    sx, sy, sz = spacing
    st_cfg = thresholds.get("slice_thickness", {})
    ok_max = st_cfg.get("ok_max", 2.5)
    warn_max = st_cfg.get("warn_max", 3.0)

    result = {
        "slice_thickness_mm": float(sz),
        "slice_thickness_flag": "OK"
    }

    if sz <= ok_max:
        result["slice_thickness_flag"] = "OK"
    elif sz <= warn_max:
        result["slice_thickness_flag"] = "WARN"
    else:
        result["slice_thickness_flag"] = "BAD"

    return result
