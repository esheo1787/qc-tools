from typing import Dict, Tuple
import numpy as np


def _normalize(x: float, lo: float, hi: float) -> float:
    """lo~hi를 0~1로 정규화 (clip 포함)"""
    if np.isnan(x):
        return float("nan")
    if hi <= lo:
        return 0.0
    return float(np.clip((x - lo) / (hi - lo), 0.0, 1.0))


def compute_vascular_visibility(
    volume: np.ndarray,
    thresholds: Dict,
    vessel_hu_range: Tuple[int, int] = (150, 400),
    z_fraction: Tuple[float, float] = (0.35, 0.65),
    sample_slices: int = 16,
) -> Dict[str, object]:
    """
    Raw CT만으로 혈관 '보임성'을 0~5 점수로 산출하는 v0.1

    구성 요소(모두 라벨 없이 가능):
    1) vessel_voxel_ratio: [150~400HU] 구간의 voxel 비율 (조영 혈관량 proxy)
    2) edge_strength: Sobel 유사(중앙차분) 기반 gradient magnitude (혈관 경계 선명도 proxy)

    최종:
    visibility_score_0_5 = 5 * (0.6 * edge_norm + 0.4 * ratio_norm)
    """

    z, y, x = volume.shape

    # 1) 분석할 z 범위 (몸통 중앙부 위주)
    z_start = int(z * z_fraction[0])
    z_end = int(z * z_fraction[1])
    z_start = max(z_start, 1)
    z_end = min(z_end, z - 1)
    if z_end <= z_start:
        z_start, z_end = 1, z - 1

    # 슬라이스 샘플링 (전체 다 돌리면 느릴 수 있어서 샘플)
    if sample_slices <= 0:
        slice_indices = np.arange(z_start, z_end)
    else:
        slice_indices = np.linspace(z_start, z_end - 1, num=min(sample_slices, max(1, z_end - z_start)), dtype=int)

    subvol = volume[slice_indices]  # (k, y, x)

    # 2) vessel voxel ratio (조영 혈관량 proxy)
    vmin, vmax = vessel_hu_range
    vessel_mask = (subvol >= vmin) & (subvol <= vmax)
    vessel_voxel_ratio = float(vessel_mask.mean())  # 0~1

    # 3) edge strength (혈관 경계 선명도 proxy)
    # 중앙차분으로 gradient magnitude 근사 (Sobel 없이 numpy만 사용)
    # dx, dy는 (k, y-2, x-2) 공통 shape로 맞춤
    core = subvol[:, 1:-1, 1:-1].astype(np.float32)
    dx = (subvol[:, 1:-1, 2:] - subvol[:, 1:-1, :-2]).astype(np.float32) * 0.5
    dy = (subvol[:, 2:, 1:-1] - subvol[:, :-2, 1:-1]).astype(np.float32) * 0.5
    grad_mag = np.sqrt(dx * dx + dy * dy)

    # 너무 밝은 뼈/금속 영향 줄이기: core HU가 너무 큰 곳(예: > 700) 제외
    bone_mask = core > 700
    if bone_mask.any():
        grad_mag = np.where(bone_mask, np.nan, grad_mag)

    # edge_strength: robust하게 중앙값 사용
    edge_strength = float(np.nanmedian(grad_mag))

    # 4) 정규화 범위 (v0.1 고정값: 이후 데이터 보고 튜닝)
    vis_cfg = thresholds.get("vascular_visibility", {})
    ratio_lo = float(vis_cfg.get("ratio_lo", 0.003))
    ratio_hi = float(vis_cfg.get("ratio_hi", 0.020))
    edge_lo = float(vis_cfg.get("edge_lo", 10.0))
    edge_hi = float(vis_cfg.get("edge_hi", 60.0))

    ratio_norm = _normalize(vessel_voxel_ratio, ratio_lo, ratio_hi)
    edge_norm = _normalize(edge_strength, edge_lo, edge_hi)

    if np.isnan(ratio_norm) or np.isnan(edge_norm):
        visibility_score = float("nan")
        level = "UNKNOWN"
    else:
        visibility_score = float(5.0 * (0.6 * edge_norm + 0.4 * ratio_norm))

        # 5) 레벨링 (v0.1)
        if visibility_score >= 4.0:
            level = "EXCELLENT"
        elif visibility_score >= 3.0:
            level = "USABLE"
        elif visibility_score >= 2.0:
            level = "BORDERLINE"
        else:
            level = "POOR"

    return {
        "vessel_voxel_ratio": vessel_voxel_ratio,
        "edge_strength": edge_strength,
        "vascular_visibility_score_0_5": visibility_score,
        "vascular_visibility_level": level,
    }
