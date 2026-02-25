import argparse

from preqc.qc_runner import run_pre_qc


def main():
    parser = argparse.ArgumentParser(
        description="Pre-QC: CT 데이터 품질 검사"
    )
    parser.add_argument(
        "--input", required=True,
        help="CT 케이스들이 들어있는 상위 폴더 경로"
    )
    parser.add_argument(
        "--output", default="./preqc_result.xlsx",
        help="결과 엑셀 파일 경로 (기본값: ./preqc_result.xlsx)"
    )
    parser.add_argument(
        "--config", default=None,
        help="QC 기준값 설정 파일 경로 (기본값: config/qc_thresholds.json)"
    )

    args = parser.parse_args()
    run_pre_qc(args.input, args.output, config_path=args.config)


if __name__ == "__main__":
    main()
