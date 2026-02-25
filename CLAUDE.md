# qc-tools

## 프로젝트 목적
CT 데이터 품질 검사(Pre-QC) + 세그멘테이션 결과 검증(Auto-QC) CLI 도구.
웹 시스템(qc-management-system)과는 별도 레포로 관리.

## 프로젝트 구조
```
qc-tools/
├── preqc/                # Pre-QC: CT 데이터 품질 검사
│   ├── main.py           #   QC 실행 엔트리포인트 (argparse CLI)
│   ├── qc_runner.py      #   QC 파이프라인 본체
│   ├── batch_rename.py   #   케이스 폴더 일괄 리네이밍
│   ├── api_uploader.py   #   Pre-QC 결과 API 업로드
│   ├── metrics/          #   측정 모듈 (noise, contrast, slice_thickness, vascular_visibility)
│   └── exporters/        #   결과 출력 (excel, json)
├── autoqc/               # Auto-QC: 세그멘테이션 결과 검증 (미구현)
├── common/               # 공유 모듈
│   └── volume_loader.py  #   CT 볼륨 로딩 (SimpleITK 기반)
├── config/               # 설정 파일
│   └── qc_thresholds.json
├── CLAUDE.md
└── requirements.txt
```

## 실행 방법
```bash
# Pre-QC 실행
python -m preqc.main --input /path/to/cases --output ./result.xlsx
python -m preqc.main --input /path/to/cases --config ./my_thresholds.json

# 케이스 폴더 일괄 리네이밍
python -m preqc.batch_rename --input /path/to/cases --prefix CASE --start 1

# Pre-QC 결과 API 업로드
python -m preqc.api_uploader --input /path/to/cases --api-url http://localhost:8000
python -m preqc.api_uploader --input /path/to/cases --api-url http://localhost:8000 --dry-run
```

## 현재 상태

### Pre-QC (preqc/)
- **완료**: qc_runner 본체, metrics 4종, exporters 2종, CLI argparse, batch_rename, api_uploader
- **TODO**: API 업로드 실제 엔드포인트 확정 (현재 POST /api/cases/preqc)

### Auto-QC (autoqc/)
- **미구현**: 빈 패키지 상태. 세그멘테이션 결과 검증 로직 추후 구현 예정.

## 코딩 규칙
- Python 3.10+
- import: 패키지 간 참조는 절대 경로 (`from common.volume_loader import ...`), 패키지 내부는 절대 경로 (`from preqc.metrics.noise_metric import ...`)
- config 경로: `config/qc_thresholds.json` (프로젝트 루트 기준)
- 의존성: SimpleITK, numpy, pandas, openpyxl
