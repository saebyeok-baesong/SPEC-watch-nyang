# Watch냥 문서 모음 (SPEC)

**밤새 지켜보고, 아침에 보고서 한 장으로 말합니다.**

보안·장애 로그를 모아 보고서 초안을 만들고, 사람이 검토·승인한 뒤 전달하는 서비스 Watch냥의 공통 기준 문서를 한곳에 모았습니다. 풀스택·인프라·보안 세 팀이 함께 보는 레포입니다.

> 문서 버전 v1.3 · 최종 수정 2026-12-26

## 보고서 한 편이 전달되기까지

| 01 로그 수집 | 02 초안 작성 | 03 검토와 승인 | 04 전달 |
| --- | --- | --- | --- |
| 서비스와 보안 도구가 남긴 로그·장애 알림을 통합 API로 모아 저장합니다. | AI가 전날 로그를 요약하고, 문장마다 원본 로그 ID나 장애 번호를 근거로 붙입니다. | 담당자가 근거를 확인해 수정하고, 승인자가 승인하거나 반려합니다. 원문은 권한과 조회 기록이 있을 때만 봅니다. | 승인된 보고서만 정해진 수신자에게 전달합니다. 자동 전달은 없습니다. |

보고서는 두 종류입니다. 하루 한 번 종합하는 **일일 종합 보고서**와, 장애가 났을 때 발행하는 **긴급 장애 조치 보고서**입니다. 와치냥은 분석·추천·알림까지만 하고, 코드 수정과 롤백은 사람이 합니다. 자세한 흐름은 [docs/report-flow.md](docs/report-flow.md)에 있습니다.

## 문서 찾기

| 궁금한 내용 | 기준 문서 |
| --- | --- |
| 레포가 왜 나뉘었고 누가 맡나요? | [0001 레포 구조](adr/0001-repo-structure.md) · 아래 레포 표 |
| 로그는 어떤 형식으로 보내나요? | [공통 이벤트 형식 1.0](contracts/common-event-format.md) · [log-shipping](contracts/log-shipping.md) · [OTLP](contracts/service-otlp.md) |
| 매무새 이벤트는 어디로 보내나요? | [service-ingest](contracts/service-ingest.md) · [0006](adr/0006-service-events-to-ingest-api.md) |
| 장애 알림은 어떻게 받나요? | [alertmanager-webhook](contracts/alertmanager-webhook.md) · [장애 통계](contracts/incident-metrics.md) |
| 배포 이미지와 롤백은 어떻게 다루나요? | [images-yaml](contracts/images-yaml.md) · [0003 이미지 PR 자동 병합](adr/0003-image-pr-automerge.md) |
| 보안 스캔 결과는 어디로 올리나요? | [security-scan-upload](contracts/security-scan-upload.md) |
| 테스트용 예시 데이터는? | [fixtures/](fixtures/) |
| 문서는 어떻게 관리하나요? | [docs/document-management.md](docs/document-management.md) |

## 분야별 산출물

| [풀스택](docs/fullstack.md) | [인프라](docs/infra.md) | [보안](docs/security.md) |
| :---: | :---: | :---: |
| 대시보드, 로그 목록·상세, 보고서 검토·승인·전달 | 로그 수집, 장애 분석·알림, 배포·운영 | 로그 형식, 마스킹, 공격 검증 |

기획서, 와이어프레임, 회의록, 중간발표 자료는 아직 이 저장소에 없습니다.

### 풀스택 최종 산출물

1. [서비스 요구사항 정의서](deliverables/fullstack/01-service-requirements.md) — 일일·긴급 보고 절차, 역할별 권한, 보고서 양식과 데이터 모델
2. [서비스 코드 저장소 안내서](deliverables/fullstack/02-repository-guide.md) — GitHub 저장소 주소, 환경 설정, 실행 및 테스트 방법
3. [API 명세서](deliverables/fullstack/03-api-specification.md) — 엔드포인트별 요청·응답 예시, 권한 조건, 보고서 상태 전이와 오류 코드

### 인프라 최종 산출물

1. [인프라 구성 코드 저장소](https://github.com/saebyeok-baesong/INFRA-watch-nyang) — Terraform, Kubernetes 배포(GitOps), CI/CD, 모니터링·알림 설정과 README. Dockerfile은 [매무새](https://github.com/saebyeok-baesong/SERVICE-maemusae), [와치냥 웹](https://github.com/saebyeok-baesong/SERVICE-watch-nyang), [OPS](https://github.com/saebyeok-baesong/OPS-watch-nyang) 저장소에 있습니다
2. [AI 서비스 통합 관측 대시보드](deliverables/infra/01-observability-dashboard.md) — 관측 지표와 알림 17종, 대시보드 화면, 부하 시험과 알림 검증 결과
3. [운영 및 장애 대응 보고서](deliverables/infra/02-operations-incident-report.md) — 배포·운영 절차, 장애 재현과 원인 분석, 승인형 롤백, 개선 결과와 한계

## 개발과 협업

- 코드는 아래 레포에서 개발하고, 세 팀에 영향이 있는 결정은 이 레포 `adr/`에 번호를 붙여 남깁니다.
- 계약 검사: `python tools/check_contracts.py` (CI `contracts.yml`이 같은 명령을 돕니다)
- API 키, 토큰, 비밀번호, 실제 로그 원문은 문서와 커밋에 넣지 않습니다.

## 레포와 폴더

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
- [이벤트와 로그 줄 읽기 → 와치냥 웹](contracts/events-logs-read.md) (초안)
- [HTTP 지표 요약 → 와치냥 웹](contracts/metrics-summary.md) (초안)
- [매무새 로그와 지표 → 와치냥](contracts/log-shipping.md)
- [보안, 인프라 공통 이벤트 형식 1.0](contracts/common-event-format.md)
- [매무새 이벤트 → 통합 API](contracts/service-ingest.md)
- [매무새 로그, 트레이스, 지표 → 통합 API (OTLP)](contracts/service-otlp.md) (초안)
- [이미지 정의 파일 `images.yaml`](contracts/images-yaml.md)
- [보안 스캔 결과 S3 업로드](contracts/security-scan-upload.md)

<details>
<summary><strong>문서 관리 기준</strong></summary>

- 모든 문서 맨 위에 문서 버전을, 맨 아래에 변경 이력 표(날짜, 수정·보완·변경 구분, 계기)를 둡니다. 고칠 때마다 버전을 올립니다.
- 확정되지 않은 내용은 지어내지 않고 "추후 업데이트" 또는 "(제안)", "(초안)"으로 표시합니다.
- 결정을 바꿀 때는 기존 ADR을 지우지 않고 새 ADR로 대체합니다.
- 자세한 내용은 [docs/document-management.md](docs/document-management.md)를 보세요.

</details>

<details>
<summary><strong>README 변경 이력 · v1.3</strong></summary>

| 버전 | 날짜 | 구분 | 변경 내용 |
| --- | --- | --- | --- |
| 1.3 | 2026-12-26 | 보완 | 인프라 최종 산출물에 코드 저장소 주소를 추가하고, 맨 위 버전 표기를 변경 이력과 맞췄다. |
| 1.2 | 2026-12-25 | 보완 | 인프라 최종 산출물 2종의 링크를 추가했다. |
| 1.1 | 2026-12-24 | 보완 | 메인 README에서 풀스택 최종 산출물 3종을 바로 열 수 있도록 링크를 추가하고 요구사항 정의서의 등록 여부를 바로잡았다. |
| 1.0 | 2026-12-23 | 보완 | 보고서 흐름, 문서 찾기 표, 분야별 산출물, 문서 관리 기준을 첫 화면에 추가. 기존 레포·결정·계약 목록은 유지 |

</details>
