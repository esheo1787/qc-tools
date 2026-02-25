import argparse
import json
import os
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError


_PROJECT_ROOT = Path(__file__).resolve().parent.parent

# TODO: 웹 시스템(qc-management-system) 엔드포인트 확정 후 수정
_DEFAULT_ENDPOINT = "/api/cases/preqc"


def load_api_base_url() -> str | None:
    """config/qc_thresholds.json에서 api_base_url 읽기"""
    config_path = _PROJECT_ROOT / "config" / "qc_thresholds.json"
    if not config_path.exists():
        return None
    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    return cfg.get("api_base_url")


def read_preqc_json(case_path: str) -> dict | None:
    """케이스 폴더에서 preqc.json 읽기"""
    json_path = os.path.join(case_path, "preqc.json")
    if not os.path.isfile(json_path):
        return None
    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)


def post_json(url: str, data: dict, timeout: int = 30) -> dict:
    """urllib로 JSON POST 전송"""
    body = json.dumps(data, ensure_ascii=False).encode("utf-8")
    req = Request(url, data=body, method="POST")
    req.add_header("Content-Type", "application/json; charset=utf-8")

    with urlopen(req, timeout=timeout) as resp:
        resp_body = resp.read().decode("utf-8")
        return {"status": resp.status, "body": resp_body}


def run_upload(input_dir: str, api_url: str, dry_run: bool = False):
    endpoint = api_url.rstrip("/") + _DEFAULT_ENDPOINT

    cases = sorted(
        e for e in os.listdir(input_dir)
        if os.path.isdir(os.path.join(input_dir, e))
    )

    success = 0
    skipped = 0
    errors = []

    for case_id in cases:
        case_path = os.path.join(input_dir, case_id)
        data = read_preqc_json(case_path)

        if data is None:
            print(f"  [SKIP] {case_id}: preqc.json 없음")
            skipped += 1
            continue

        if dry_run:
            print(f"  [DRY-RUN] {case_id}: {json.dumps(data, ensure_ascii=False)[:120]}...")
            success += 1
            continue

        try:
            resp = post_json(endpoint, data)
            print(f"  [OK] {case_id}: HTTP {resp['status']}")
            success += 1
        except HTTPError as e:
            msg = f"HTTP {e.code}: {e.reason}"
            print(f"  [FAIL] {case_id}: {msg}")
            errors.append({"case_id": case_id, "error": msg})
        except (URLError, OSError) as e:
            msg = str(e)
            print(f"  [FAIL] {case_id}: {msg}")
            errors.append({"case_id": case_id, "error": msg})

    # 요약
    print(f"\n{'[DRY-RUN] ' if dry_run else ''}업로드 완료: "
          f"성공 {success} / 스킵 {skipped} / 실패 {len(errors)} (총 {len(cases)})")

    # 실패 건 로그 저장
    if errors:
        err_path = os.path.join(input_dir, "upload_errors.json")
        with open(err_path, "w", encoding="utf-8") as f:
            json.dump(errors, f, ensure_ascii=False, indent=2)
        print(f"실패 상세: {err_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Pre-QC 결과를 웹 시스템에 업로드"
    )
    parser.add_argument(
        "--input", required=True,
        help="케이스 폴더들이 있는 상위 폴더 경로"
    )
    parser.add_argument(
        "--api-url", default=None,
        help="웹 시스템 API base URL (기본값: config 내 api_base_url)"
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="실제 전송 없이 전송할 데이터만 출력"
    )

    args = parser.parse_args()

    api_url = args.api_url or load_api_base_url()
    if not api_url:
        print("[ERROR] --api-url을 지정하거나 config/qc_thresholds.json에 api_base_url을 설정하세요.")
        return

    if not os.path.isdir(args.input):
        print(f"[ERROR] 폴더가 존재하지 않습니다: {args.input}")
        return

    print(f"[api_uploader] 대상: {args.input}")
    print(f"[api_uploader] 엔드포인트: {api_url.rstrip('/')}{_DEFAULT_ENDPOINT}")
    if args.dry_run:
        print("[api_uploader] DRY-RUN 모드\n")
    else:
        print()

    run_upload(args.input, api_url, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
