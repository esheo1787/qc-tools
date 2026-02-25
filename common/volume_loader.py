import os
from typing import Tuple
import SimpleITK as sitk
import numpy as np


def _find_volume_file(case_path: str) -> str:
    """
    안전한 자동 탐색 규칙:
    - .nrrd / .nii / .nii.gz 만 대상
    - 여러 개면 파일 크기 가장 큰 것 선택
    """
    candidates = []

    for fname in os.listdir(case_path):
        lname = fname.lower()
        if lname.endswith((".nrrd", ".nii", ".nii.gz")):
            full_path = os.path.join(case_path, fname)
            if os.path.isfile(full_path):
                size = os.path.getsize(full_path)
                candidates.append((size, full_path))

    if not candidates:
        raise FileNotFoundError(f"No volume file found in {case_path}")

    # 가장 큰 파일 선택
    candidates.sort(reverse=True, key=lambda x: x[0])
    selected = candidates[0][1]

    return selected


def load_volume(case_path: str) -> Tuple[np.ndarray, Tuple[float, float, float]]:
    """
    CT 볼륨 로딩
    return:
      - volume: (z, y, x)
      - spacing: (sx, sy, sz)
    """
    vol_path = _find_volume_file(case_path)

    image = sitk.ReadImage(vol_path)
    array = sitk.GetArrayFromImage(image)
    spacing = image.GetSpacing()

    return array.astype(np.float32), spacing
