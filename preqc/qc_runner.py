import os
import json
from pathlib import Path

import pandas as pd

from common.volume_loader import load_volume
from preqc.metrics.slice_thickness import compute_slice_thickness
from preqc.metrics.noise_metric import compute_noise_metrics
from preqc.metrics.contrast_metric import compute_contrast_metrics
from preqc.metrics.vascular_visibility import compute_vascular_visibility
from preqc.exporters.excel_exporter import save_to_excel
from preqc.exporters.json_exporter import save_case_json

_PROJECT_ROOT = Path(__file__).resolve().parent.parent


def load_thresholds(config_path: str = None) -> dict:
    """QC 기준값 로딩"""
    if config_path is None:
        config_path = _PROJECT_ROOT / "config" / "qc_thresholds.json"
    config_path = Path(config_path)
    if not config_path.exists():
        raise FileNotFoundError(f"QC config not found: {config_path}")
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)

def compute_difficulty_and_notes(row: dict) -> dict:
    """
    컷 없이 '난이도'만 태깅:
    - visibility_level 기반 기본 난이도
    - contrast가 좋은데 visibility가 낮으면 코멘트 부여
    """
    level = row.get("vascular_visibility_level", "UNKNOWN")
    contrast_flag = row.get("contrast_flag", "UNKNOWN")

    # 기본 매핑
    mapping = {
        "EXCELLENT": "EASY",
        "USABLE": "NORMAL",
        "BORDERLINE": "HARD",
        "POOR": "VERY_HARD",
    }
    difficulty = mapping.get(level, "HARD")  # UNKNOWN이면 일단 HARD로

    notes = []

    # 자동 코멘트 규칙들
    # 1) 조영은 충분하나 경계 흐림(= contrast는 GOOD인데 visibility가 낮음)
    if contrast_flag == "GOOD" and level in ("BORDERLINE", "POOR"):
        delta_hu = row.get("delta_hu", None)
        if isinstance(delta_hu, (int, float)) and delta_hu is not None:
            notes.append(f"수치상 조영(ΔHU≈{delta_hu:.0f})은 높으나, 동맥/정맥 구분 및 혈관 경계 분리가 어려움(가시성↓)")
        else:
            notes.append("수치상 조영은 높을 수 있으나, 동맥/정맥 구분 및 혈관 경계 분리가 어려움(가시성↓)")

    # 2) slice thickness가 좋지 않으면 난이도에 참고 코멘트
    st_flag = row.get("slice_thickness_flag", "")
    if st_flag in ("WARN", "BAD"):
        notes.append("슬라이스 두께가 두꺼워 미세 혈관 구분이 어려울 수 있음")

    # 3) 노이즈가 HIGH면 참고 코멘트
    if row.get("noise_level", "") == "HIGH":
        notes.append("노이즈가 높아 경계 판독이 어려울 수 있음")

    return {
        "difficulty": difficulty,
        "notes": " / ".join(notes) if notes else ""
    }

def safe_write_case_json(case_path: str, row: dict):
    """케이스 폴더에 preqc.json 저장 (실패해도 전체 실행은 계속)"""
    try:
        save_case_json(case_path, row, filename="preqc.json")
    except Exception as e:
        # 엑셀에도 남겨두면 추적 쉬움
        row["preqc_json_error"] = str(e)


def run_pre_qc(input_root: str, output_excel: str, config_path: str = None):
    """
    input_root 아래에 각 케이스 폴더(예: 001, 002, ...)가 있다고 가정합니다.
    각 폴더 안에는 volume.nrrd 또는 volume.nii.gz 등이 존재한다고 가정합니다.
    """
    thresholds = load_thresholds(config_path)
    results = []

    for case_id in sorted(os.listdir(input_root)):
        case_path = os.path.join(input_root, case_id)
        if not os.path.isdir(case_path):
            continue

        print(f"[Pre-QC] Processing case: {case_id}")

        row = {"ID": case_id}

        # 1) CT 로딩
        try:
            volume, spacing = load_volume(case_path)
            row["load_status"] = "OK"
        except FileNotFoundError as e:
            row["load_status"] = f"FILE_ERROR: {e}"
            results.append(row)
            continue
        except Exception as e:
            row["load_status"] = f"LOAD_ERROR: {e}"
            results.append(row)
            continue

        # 2) Slice thickness
        try:
            st_metrics = compute_slice_thickness(spacing, thresholds)
            row.update(st_metrics)
        except Exception as e:
            row["slice_thickness_error"] = str(e)

        # 3) Noise
        try:
            noise_metrics = compute_noise_metrics(volume, thresholds)
            row.update(noise_metrics)
        except Exception as e:
            row["noise_error"] = str(e)

        # 4) Contrast
        try:
            contrast_metrics = compute_contrast_metrics(volume, thresholds)
            row.update(contrast_metrics)
        except Exception as e:
            row["contrast_error"] = str(e)

        # 5) Vascular visibility
        try:
            vis_metrics = compute_vascular_visibility(volume, thresholds)
            row.update(vis_metrics)
        except Exception as e:
            row["vascular_visibility_error"] = str(e)

        # 6) 난이도 + 코멘트
        row.update(compute_difficulty_and_notes(row))

        # 7) 케이스 폴더에 preqc.json 저장
        safe_write_case_json(case_path, row)

        results.append(row)

    df = pd.DataFrame(results)
    save_to_excel(df, output_excel)
    print(f"[Pre-QC] 완료: {output_excel}")
