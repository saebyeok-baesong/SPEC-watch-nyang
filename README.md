# SPEC-watch-nyang

새벽배송 팀의 공용 문서 레포입니다. 코드는 아래 다섯 레포에서 개발하고, 이 레포에는 세 팀(풀스택, 인프라, 보안)이 함께 보는 기준 자료를 둡니다.

| 레포 | 담당 | 내용 |
| --- | --- | --- |
| [SERVICE-maemusae](https://github.com/saebyeok-baesong/SERVICE-maemusae) | 풀스택 | 매무새 서비스, 감시 대상 (SNACKCUP/maemusae 포크, Next.js + FastAPI). namespace `maemusae` |
| [SERVICE-watch-nyang](https://github.com/saebyeok-baesong/SERVICE-watch-nyang) | 풀스택 | 와치냥 웹. 일일 보고서와 장애 조치 보고서를 보여 주고 승인받는 화면 (Next.js + FastAPI) |
| [OPS-watch-nyang](https://github.com/saebyeok-baesong/OPS-watch-nyang) | 인프라 (보안 공동) | AI 장애 대응 자동화 (webhook, LangGraph 워커, 승인) |
| [INFRA-watch-nyang](https://github.com/saebyeok-baesong/INFRA-watch-nyang) | 인프라 (보안 공동) | Terraform, GitOps(Argo CD), IAM |
| [SECURITY-watch-nyang](https://github.com/saebyeok-baesong/SECURITY-watch-nyang) | 보안 | LLM 가드레일과 레드팀 시험 |
| SPEC-watch-nyang | 세 팀 공동 | 이 레포 |

매무새(감시 대상 서비스)와 와치냥(감시, 보고 플랫폼)은 별개 서비스입니다. 같은 EKS 클러스터에서 namespace(`maemusae`, `watchnyang`)로 나눕니다([0002](adr/0002-observability-separation.md)). 2026-12-11에 매무새 레포 이름을 `SERVICE-watch-nyang`에서 `SERVICE-maemusae`로 바꿨고, 지금의 `SERVICE-watch-nyang`은 그 뒤에 새로 만든 와치냥 웹 레포입니다. 그 전에 적은 `SERVICE-watch-nyang` 링크는 매무새를 가리킨 것입니다.

## 들어 있는 것

| 경로 | 내용 |
| --- | --- |
| `adr/` | 설계 결정 기록. 세 팀에 영향이 있는 결정은 여기에 번호를 붙여 남깁니다 |
| `contracts/` | 레포 사이의 계약 (`images.yaml` 형식, 보안 스캔 S3 업로드, 알림 payload, 공통 이벤트 형식, 매무새 이벤트 수신) |
| `fixtures/` | 여러 레포가 테스트에 함께 쓰는 예시 데이터 |
| `tools/` | 계약 자체 검사(`python tools/check_contracts.py`). CI `contracts.yml` 이 같은 명령을 돈다 |

## 결정 기록

- [0001 레포 구조와 팀별 소유](adr/0001-repo-structure.md)
- [0002 매무새와 와치냥 분리, Alloy 로 로그와 지표 보내기](adr/0002-observability-separation.md)
- [0003 이미지 PR 자동 병합](adr/0003-image-pr-automerge.md)
- [0004 보안, 인프라 이벤트의 공통 형식](adr/0004-common-event-format.md) (제안)
- [0006 매무새는 이벤트를 통합 API 로 보내고 와치냥이 판단한다](adr/0006-service-events-to-ingest-api.md) (제안)
- [0008 매무새 로그, 트레이스, 지표는 OTLP 로 통합 API 에 보내고 DB 에 먼저 쓴다](adr/0008-otlp-telemetry.md) (제안)

## 계약

- [Alertmanager 경보 → OPS 장애 대응 봇](contracts/alertmanager-webhook.md)
- [장애 통계 → 와치냥 웹](contracts/incident-metrics.md) (초안)
- [트레이스 읽기 → 와치냥 웹](contracts/traces-read.md) (초안)
- [매무새 로그와 지표 → 와치냥](contracts/log-shipping.md)
- [보안, 인프라 공통 이벤트 형식 1.0](contracts/common-event-format.md)
- [매무새 이벤트 → 통합 API](contracts/service-ingest.md)
- [매무새 로그, 트레이스, 지표 → 통합 API (OTLP)](contracts/service-otlp.md) (초안)
- [이미지 정의 파일 `images.yaml`](contracts/images-yaml.md)
- [보안 스캔 결과 S3 업로드](contracts/security-scan-upload.md)
