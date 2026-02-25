from typing import Dict
import numpy as np


def compute_noise_metrics(
    volume: np.ndarray,
    thresholds: Dict,
    num_patches: int = 50,
    patch_size: int = 16,
    random_seed: int = 42
) -> Dict[str, object]:
    """
    volume: (z, y, x)
    - v0: 특정 HU 영역 제한 없이 전체에서 랜덤 패치 추출
    - 나중에: 특정 z range / 특정 HU 범위로 개선 가능
    """
    rng = np.random.default_rng(random_seed)
    z, y, x = volume.shape

    half = patch_size // 2
    zs = rng.integers(low=half, high=max(z - half, half + 1), size=num_patches)
    ys = rng.integers(low=half, high=max(y - half, half + 1), size=num_patches)
    xs = rng.integers(low=half, high=max(x - half, half + 1), size=num_patches)

    sigmas = []
    for zz, yy, xx in zip(zs, ys, xs):
        patch = volume[
            zz - half: zz + half,
            yy - half: yy + half,
            xx - half: xx + half
        ]
        if patch.size == 0:
            continue
        sigmas.append(float(patch.std()))

    if len(sigmas) == 0:
        sigma_mean = float("nan")
    else:
        sigma_mean = float(np.mean(sigmas))

    noise_cfg = thresholds.get("noise", {})
    low_max = noise_cfg.get("low_max", 20.0)
    moderate_max = noise_cfg.get("moderate_max", 40.0)

    if np.isnan(sigma_mean):
        level = "UNKNOWN"
    elif sigma_mean <= low_max:
        level = "LOW"
    elif sigma_mean <= moderate_max:
        level = "MODERATE"
    else:
        level = "HIGH"

    return {
        "noise_sigma_mean": float(sigma_mean),
        "noise_level": level
    }
