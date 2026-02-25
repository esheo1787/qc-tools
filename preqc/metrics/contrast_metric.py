from typing import Dict
import numpy as np


def compute_contrast_metrics(
    volume: np.ndarray,
    thresholds: Dict,
    vessel_hu_range=(150, 400),
    soft_hu_range=(30, 80),
    z_fraction=(0.3, 0.7)
) -> Dict[str, object]:
    """
    volume: (z, y, x)
    - z_fraction: 가운데 부분 z만 사용 (예: 30%~70%)
    """
    z, _, _ = volume.shape
    z_start = int(z * z_fraction[0])
    z_end = int(z * z_fraction[1])
    z_start = max(z_start, 0)
    z_end = min(z_end, z)

    subvol = volume[z_start:z_end]

    v_min, v_max = vessel_hu_range
    s_min, s_max = soft_hu_range

    vessel_mask = (subvol >= v_min) & (subvol <= v_max)
    soft_mask = (subvol >= s_min) & (subvol <= s_max)

    vessel_vals = subvol[vessel_mask]
    soft_vals = subvol[soft_mask]

    if vessel_vals.size == 0:
        vessel_mean = float("nan")
    else:
        vessel_mean = float(vessel_vals.mean())

    if soft_vals.size == 0:
        soft_mean = float("nan")
    else:
        soft_mean = float(soft_vals.mean())

    if np.isnan(vessel_mean) or np.isnan(soft_mean):
        delta_hu = float("nan")
    else:
        delta_hu = float(vessel_mean - soft_mean)

    contrast_cfg = thresholds.get("contrast", {})
    good_min = contrast_cfg.get("good_min_delta", 80.0)
    borderline_min = contrast_cfg.get("borderline_min_delta", 50.0)

    if np.isnan(delta_hu):
        flag = "UNKNOWN"
    elif delta_hu >= good_min:
        flag = "GOOD"
    elif delta_hu >= borderline_min:
        flag = "BORDERLINE"
    else:
        flag = "POOR"

    return {
        "vessel_like_mean_hu": float(vessel_mean),
        "soft_tissue_mean_hu": float(soft_mean),
        "delta_hu": float(delta_hu),
        "contrast_flag": flag
    }
