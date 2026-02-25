import argparse
import json
import os


def build_rename_map(input_dir: str, prefix: str, start: int) -> list[dict]:
    """리네이밍 매핑 테이블 생성. 폴더만 대상."""
    entries = sorted(
        e for e in os.listdir(input_dir)
        if os.path.isdir(os.path.join(input_dir, e))
    )
    mapping = []
    for i, name in enumerate(entries, start=start):
        new_name = f"{prefix}_{i:03d}"
        mapping.append({"original": name, "renamed": new_name})
    return mapping


def print_mapping(mapping: list[dict]):
    print(f"\n{'원본':<40} → {'새 이름'}")
    print("-" * 60)
    for m in mapping:
        print(f"{m['original']:<40} → {m['renamed']}")
    print(f"\n총 {len(mapping)}개 폴더")


def execute_rename(input_dir: str, mapping: list[dict]):
    """실제 리네이밍 수행. 충돌 방지를 위해 임시 이름을 거쳐 2단계로 처리."""
    # 1단계: 원본 → 임시 이름 (충돌 방지)
    tmp_prefix = "__rename_tmp_"
    for m in mapping:
        src = os.path.join(input_dir, m["original"])
        tmp = os.path.join(input_dir, tmp_prefix + m["renamed"])
        os.rename(src, tmp)

    # 2단계: 임시 → 최종 이름
    for m in mapping:
        tmp = os.path.join(input_dir, tmp_prefix + m["renamed"])
        dst = os.path.join(input_dir, m["renamed"])
        os.rename(tmp, dst)


def save_rename_log(input_dir: str, mapping: list[dict]):
    log_path = os.path.join(input_dir, "rename_log.json")
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(mapping, f, ensure_ascii=False, indent=2)
    print(f"[batch_rename] 매핑 로그 저장: {log_path}")


def main():
    parser = argparse.ArgumentParser(
        description="케이스 폴더 일괄 리네이밍"
    )
    parser.add_argument(
        "--input", required=True,
        help="케이스 폴더들이 있는 상위 폴더 경로"
    )
    parser.add_argument(
        "--prefix", default="CASE",
        help="폴더명 접두사 (기본값: CASE)"
    )
    parser.add_argument(
        "--start", type=int, default=1,
        help="시작 번호 (기본값: 1)"
    )

    args = parser.parse_args()

    if not os.path.isdir(args.input):
        print(f"[ERROR] 폴더가 존재하지 않습니다: {args.input}")
        return

    mapping = build_rename_map(args.input, args.prefix, args.start)

    if not mapping:
        print("[batch_rename] 리네이밍할 폴더가 없습니다.")
        return

    print_mapping(mapping)

    confirm = input("\n위와 같이 리네이밍합니다. 진행하시겠습니까? (y/n): ").strip().lower()
    if confirm != "y":
        print("[batch_rename] 취소됨.")
        return

    execute_rename(args.input, mapping)
    save_rename_log(args.input, mapping)
    print(f"[batch_rename] 완료: {len(mapping)}개 폴더 리네이밍됨")


if __name__ == "__main__":
    main()
