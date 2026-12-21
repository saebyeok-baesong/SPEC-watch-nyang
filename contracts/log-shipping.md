# 매무새 로그와 지표 → 와치냥

- 보내는 쪽: SERVICE api, web (stdout/stderr, `/metrics`, `/health/ready`), INFRA 의 Alloy
- 받는 쪽: 와치냥 Loki, Prometheus, OPS
- 바꿀 때: fullstack, infra 함께 리뷰

배경은 [adr 0002](../adr/0002-observability-separation.md) 에 있다. 아래를 바꾸면 장애 근거와 준비 상태 감지가 오류 없이 조용히 빈다.

와치냥이 판단에 쓰는 것(보안 이벤트, 처리하지 못한 예외, 5xx 비율)은 매무새 api 가 통합 API 를 직접 호출해 보낸다([service-ingest.md](service-ingest.md), [adr 0006](../adr/0006-service-events-to-ingest-api.md)). 이 문서의 로그 경로는 판단에 쓰지 않는 보조 경로다. 원본 로그를 Loki 에 보관해 사람이 검색하고, 장애가 열린 뒤 OPS 가 근거를 찾아볼 때만 쓴다. 경보 규칙 `MaemusaeUnhandledException`, `MaemusaeHighErrorRate` 는 이 로그를 읽지 않고 통합 API 지표를 본다. 바꾸기 전에 이 문서를 먼저 고친다.

매무새 api 의 로그, 트레이스, 지표는 OTLP 로 통합 API 에 보내는 쪽으로 옮긴다([service-otlp.md](service-otlp.md), [adr 0008](../adr/0008-otlp-telemetry.md)). 옮기는 동안 이 문서의 stdout 경로를 함께 운영하고, OTLP 로그가 안정되면 매무새 앱 컨테이너의 stdout 수집을 끈다. Pod 이벤트 수집은 이 문서대로 남는다.

## 로그 한 줄

api 는 stdout 이나 stderr 에 한 줄에 JSON 하나를 쓴다(`backend/app/core/logging.py`, 지금은 `StreamHandler` 기본값인 stderr). Alloy 는 kubelet 이 남긴 컨테이너 로그 파일을 읽으므로 두 스트림을 모두 수집하고, 컨테이너 안에 파일로 쓴 로그는 수집하지 않는다. 스택트레이스도 `exc_info` 한 필드에 담는다. Alloy 는 이 줄을 감싸거나 고치지 않고 그대로 Loki 에 넣는다.

| 필드 | 값 | 쓰는 곳 |
| --- | --- | --- |
| `logger` | `app.error`: 처리하지 못한 예외. `app.access`: 접근 로그 | OPS 장애 근거, 사람이 Grafana 에서 검색 |
| `exc_info` | 스택트레이스 문자열 | OPS 장애 근거, 원인 분석 |
| `request_id` | 요청 ID, 없으면 `-` | OPS 장애 근거 |
| `status` | 응답 코드 숫자. `app.access` 에만 | 사람이 Grafana 에서 검색 |
| `time`, `level`, `message`, `method`, `path`, `duration_ms` | | 사람이 Grafana 에서 본다 |

## Loki 라벨

Alloy 가 붙인다. OPS 조회가 이 이름을 그대로 쓴다.

| 라벨 | 값 |
| --- | --- |
| `cluster` | `maemusae` |
| `namespace` | `maemusae` |
| `pod` | Pod 이름 |
| `container` | 컨테이너 이름. 앱 이름(`api`, `web`)과 같다. OPS 는 이 이름으로 `images.yaml` 의 롤백 대상을 찾는다 |
| `job` | Pod 이벤트는 `kube-events`. 앱 로그에는 붙이지 않는다 |

## 지표와 준비 상태

| 경로 | 약속 |
| --- | --- |
| api `/metrics` | 8000 포트, `/api` 밖에 둔다. 밖으로 열지 않는다. Alloy 가 클러스터 안에서 수집한다 |
| api `/health/ready` | DB 에 `SELECT 1`. 실패하면 `MaemusaeApiNotReady` 경보가 간다. Alloy blackbox 탐침의 job 이름은 `api-ready` |

경보 규칙에 지표 이름을 쓰게 되면 그 이름을 이 표에 더한다.

## 로그에 남기지 않는 것

로그는 와치냥으로 넘어가 14일 보관된다. 장애가 나면 스택트레이스 일부가 LLM 분석과 Discord 메시지에도 실린다.

- 토큰, 비밀번호, 키, 복호화한 개인정보는 로그와 예외 메시지에 넣지 않는다.
- `PiiRedactFilter` 는 `message` 와 `path` 만 가린다. `exc_info` 는 가리지 않으니 예외 메시지에 개인정보를 넣지 않는다.
