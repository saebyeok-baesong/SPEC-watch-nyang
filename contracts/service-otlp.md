# 매무새 로그, 트레이스, 지표 → 통합 API (OTLP)

- 상태: 초안. [adr 0008](../adr/0008-otlp-telemetry.md)
- 보내는 쪽: SERVICE api (OpenTelemetry SDK). web 은 이번 계약에 넣지 않는다
- 받는 쪽: OPS ops-api(통합 API), 그 뒤의 ops DB, Loki, Prometheus, INFRA 경보 규칙
- 바꿀 때: fullstack, infra, security 함께 리뷰

매무새 api 가 OTel SDK 로 로그, 트레이스, 지표를 통합 API 에 보낸다. 통합 API 는 받은 것을 ops DB 에 먼저 쓰고, 그다음 지표는 Prometheus, 로그는 Loki 로 보낸다. 와치냥이 매무새를 직접 긁어 가는 수집은 두지 않는다.

이 계약이 바꾸지 않는 것:

- 보안, 감사 이벤트와 처리하지 못한 예외(`POST /api/v1/events`, 공통 이벤트 형식 1.0)는 [service-ingest.md](service-ingest.md) 그대로다.
- 경보 이름, Alertmanager 웹훅 형식([alertmanager-webhook.md](alertmanager-webhook.md)), OPS 가 경보 대상과 롤백 대상을 찾는 라벨 `app`, `container`, `pod` 는 그대로다.

## 주소와 인증

| 항목 | 값 |
| --- | --- |
| 주소 | `http://ops-api.watchnyang.svc.cluster.local:8000/otlp`. 신호별로 `/otlp/v1/logs`, `/otlp/v1/traces`, `/otlp/v1/metrics` |
| 프로토콜 | OTLP/HTTP. 본문은 protobuf(`Content-Type: application/x-protobuf`). gzip(`Content-Encoding: gzip`) 을 받는다. OTLP JSON 은 받지 않는다(415) |
| 네트워크 | ops-api NetworkPolicy 가 `maemusae` namespace 의 api Pod 만 허용한다. 지금과 같다 |
| 인증 | `Authorization: Bearer <토큰>`. [service-ingest.md](service-ingest.md) 의 매무새 토큰(`MAEMUSAE_TOKEN`, `OPS_INGEST_TOKEN`)과 같은 값 |
| 크기 | 요청 하나는 압축 풀기 전 4 MiB 까지. 넘으면 413 |

매무새 api 환경 변수(SDK 표준 이름):

| 이름 | 값 |
| --- | --- |
| `OTEL_SERVICE_NAME` | `maemusae-api` |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | `http://ops-api.watchnyang.svc.cluster.local:8000/otlp` |
| `OTEL_EXPORTER_OTLP_PROTOCOL` | `http/protobuf` |
| `OTEL_EXPORTER_OTLP_HEADERS` | `Authorization=Bearer%20<토큰>` |
| `OTEL_EXPORTER_OTLP_TIMEOUT` | `10` (초). Python SDK 는 이 값을 초로 읽고, 재시도까지 합친 시간으로 쓴다 |
| `OTEL_RESOURCE_ATTRIBUTES` | 아래 "리소스 속성". INFRA `gitops/maemusae` 가 채운다. Pod 이름은 Downward API |
| `OTEL_LOGS_EXPORTER` | 보안팀이 마스킹을 확인하기 전에는 `none`, 그 뒤 `otlp` |
| `OTEL_SEMCONV_STABILITY_OPT_IN` | `http`. 새 이름 규칙이다. 없으면 계측이 옛 이름(`http.server.duration` 밀리초, `http.status_code`)을 써서 아래 지표와 경보 식이 맞지 않는다. 매무새는 코드에서 기본값으로 둔다 |
| `OTEL_BLRP_SCHEDULE_DELAY` | `1000`. 로그는 1초마다 |
| `OTEL_BSP_SCHEDULE_DELAY` | `5000`. 트레이스는 5초마다 |
| `OTEL_METRIC_EXPORT_INTERVAL` | `15000`. 지표는 15초마다 |
| `OTEL_TRACES_SAMPLER` | `parentbased_traceidratio` |
| `OTEL_TRACES_SAMPLER_ARG` | `1.0`. 처음엔 모두 보낸다. 표본은 SDK 가 아니라 통합 API 가 저장할 때 고른다("저장") |

## 리소스 속성

세 신호 모두 같은 리소스 속성을 붙인다. 하나라도 없으면 그 리소스 묶음을 거절한다(아래 "받는 쪽 규칙").

| 속성 | 값 | 와치냥이 쓰는 곳 |
| --- | --- | --- |
| `service.name` | `maemusae-api`. 토큰의 서비스와 같아야 한다 | 공통 이벤트의 `service` 와 같은 값. DB 조회 키 |
| `service.instance.id` | Pod 이름 | DB 조회 키 |
| `service.version` | INFRA `images.yaml` 의 이미지 digest 앞 12자. 이미지에 커밋 SHA 가 없어서다 | 배포 직후 장애인지 볼 때 |
| `deployment.environment.name` | `production`, `staging`, `development` 중 하나. 공통 이벤트의 `environment` 와 같은 규칙 | |
| `k8s.namespace.name` | `maemusae` | 경보 라벨 `namespace` |
| `k8s.pod.name` | Pod 이름 | 경보 라벨 `pod` |
| `k8s.container.name` | `api`. 앱 이름과 같다 | 경보 라벨 `app`, `container`. OPS 는 이 이름으로 `images.yaml` 의 롤백 대상을 찾는다 |
| `k8s.cluster.name` | `maemusae` | 경보 라벨 `cluster` |

## 로그

| 칸 | 규칙 |
| --- | --- |
| `timeUnixNano` | 로그를 남긴 시각 |
| `severityText`, `severityNumber` | Python 로깅 레벨. `ERROR` 는 17, `WARNING` 은 13, `INFO` 는 9 |
| `body` | 메시지 문자열. 마스킹을 거친 값 |
| `traceId`, `spanId` | 요청 안에서 남긴 로그면 SDK 가 붙인다 |
| scope 이름 | 로거 이름. 지금처럼 `app.error`(처리하지 못한 예외), `app.access`(접근 로그), 그 밖은 로거 이름 그대로 |

로그 속성:

| 속성 | 지금 JSON 로그([log-shipping.md](log-shipping.md)) | 값 |
| --- | --- | --- |
| `request_id` | `request_id` | 요청 ID. 없으면 넣지 않는다 |
| `exception.type` | 없음 | 예외 클래스 이름 |
| `exception.message` | 없음 | 예외 메시지. 마스킹을 거친 값 |
| `exception.stacktrace` | `exc_info` | 스택트레이스 문자열 |
| `http.request.method` | `method` | `app.access` 에만 |
| `url.path` | `path` | `app.access` 에만. 마스킹을 거친 값. 쿼리 문자열은 넣지 않는다 |
| `http.response.status_code` | `status` | `app.access` 에만 |
| `duration_ms` | `duration_ms` | `app.access` 에만 |

접근 로그는 트레이스의 서버 span 과 내용이 겹친다. 트레이스를 모두 보내는 동안에는 `app.access` 로그를 보내지 않는다.

## 트레이스

자동 계측(`opentelemetry-instrumentation-fastapi`, `-sqlalchemy`, `-httpx`)이 만드는 span 을 그대로 보낸다. 직접 만드는 span 은 이 계약에서 정하지 않는다.

- 서버 span 의 이름은 `<METHOD> <route>`(예: `GET /orders`)이고 `http.route` 를 붙인다. 경로 값(`/orders/123`)이 아니라 경로 틀(`/orders/{id}`)이다.
- 실패한 요청은 `status.code` 가 `ERROR`(2) 다. 처리하지 못한 예외는 span 이벤트 `exception` 으로 `exception.type`, `exception.message`, `exception.stacktrace` 를 붙인다.
- span 속성에 넣지 않는 것: 요청, 응답 헤더(`http.request.header.*`), 쿼리 문자열(`url.query`), SQL 의 바인딩 값(`db.statement` 는 자리표시자 그대로만), 요청 본문.
- `request_id` 를 서버 span 속성으로도 붙여 로그와 트레이스, 공통 이벤트를 잇는다.

## 지표

자동 계측 지표와 런타임 지표를 보낸다. 시간성은 누적(cumulative)이다.

| 이름 | 종류 | 속성 | 쓰는 곳 |
| --- | --- | --- | --- |
| `http.server.request.duration` | Histogram, 초 | `http.request.method`, `http.route`, `http.response.status_code` | 요청 수, 5xx 비율, 지연 시간. 일일 보고의 운영 지표 |
| `http.server.active_requests` | UpDownCounter | `http.request.method` | 사람이 Grafana 에서 본다 |
| `process.runtime.*` | SDK 기본값 | | 사람이 Grafana 에서 본다 |

`/health`, `/health/ready`, `/metrics` 요청은 지표와 트레이스에서 뺀다(`OTEL_PYTHON_FASTAPI_EXCLUDED_URLS`).

## 받는 쪽 규칙 (통합 API)

1. 토큰을 확인한다. 틀리면 401.
2. 리소스 속성을 확인한다. `service.name` 이 토큰의 서비스와 다르거나 필수 속성이 없는 리소스 묶음은 저장하지 않는다. 나머지는 저장하고, 응답의 `partial_success` 에 버린 건수와 사유를 적는다(OTLP 표준). 버린 건수는 지표 `ingest_rejected_total{service, reason}` 에 더한다.
3. 마스킹을 한 번 더 한다. 로그 `body`, `exception.message`, `url.path`, span 상태 메시지에서 토큰, 이메일, 전화번호 모양을 가린다. 매무새 `redact_pii` 와 같은 규칙이고, 규칙을 바꿀 때는 두 곳을 함께 바꾼다.
4. 한 트랜잭션으로 ops DB 에 쓴다(아래 "저장"). 쓰고 나서 200 을 준다.
5. DB 에 쓰지 못하면 503 을 준다. SDK 는 429, 502, 503, 504 에 다시 보낸다.

## 저장 (ops DB)

요청 하나는 기록 수만큼의 행(`inf_telemetry`)이 되고, 로그와 지표는 넘길 원본 한 행(`inf_telemetry_batch`)도 된다. 두 표 모두 `infra_incident` 스키마에 둔다. `inf_telemetry` 는 `received_at` 날짜(UTC)로 나눈다. `inf_telemetry_batch` 는 넘기면 지우는 대기열이라 나누지 않는다.

```sql
CREATE TABLE infra_incident.inf_telemetry_batch (
  batch_id    bigserial PRIMARY KEY,
  signal      text NOT NULL,          -- logs | metrics. 트레이스는 넘기지 않는다
  payload     bytea NOT NULL,         -- 받은 protobuf 그대로(마스킹 뒤)
  received_at timestamptz NOT NULL DEFAULT now(),
  tries       int NOT NULL DEFAULT 0,
  last_error  text
);

CREATE TABLE infra_incident.inf_telemetry (
  telemetry_id bigserial,
  type        text NOT NULL,          -- log | span | metric
  time        timestamptz NOT NULL,   -- 로그는 기록 시각, span 은 시작 시각, 지표는 구간 끝 시각
  received_at timestamptz NOT NULL DEFAULT now(),
  data        jsonb NOT NULL,         -- 기록 하나 통째
  PRIMARY KEY (telemetry_id, received_at)
) PARTITION BY RANGE (received_at);

CREATE INDEX ON infra_incident.inf_telemetry ((data->>'service'), (data->>'instance'), type, time);
CREATE INDEX ON infra_incident.inf_telemetry ((data->>'trace_id')) WHERE data ? 'trace_id';
```

`data` 의 모양:

```json
{"service": "maemusae-api", "instance": "api-7c9d4b-x2k8q", "container": "api", "scope": "app.error",
 "severity": "ERROR", "body": "주문 조회 실패",
 "attrs": {"request_id": "9f1c2d7e4b6a", "exception.type": "KeyError", "exception.stacktrace": "..."},
 "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736", "span_id": "00f067aa0ba902b7"}
```

```json
{"service": "maemusae-api", "instance": "api-7c9d4b-x2k8q", "container": "api",
 "scope": "opentelemetry.instrumentation.fastapi", "name": "GET /orders/{id}", "kind": "server",
 "end": "2026-12-21T05:00:02.900Z", "duration_ms": 900, "status": "error", "status_message": "주문 조회 실패",
 "attrs": {"http.route": "/orders/{id}", "http.response.status_code": 500, "request_id": "9f1c2d7e4b6a"},
 "events": [{"name": "exception", "time": "2026-12-21T05:00:02.800Z", "attrs": {"exception.type": "KeyError", "exception.message": "..."}}],
 "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736", "span_id": "00f067aa0ba902b7", "parent_span_id": null}
```

```json
{"service": "maemusae-api", "instance": "api-7c9d4b-x2k8q", "container": "api",
 "scope": "opentelemetry.instrumentation.fastapi", "name": "http.server.request.duration", "unit": "s",
 "kind": "histogram", "start": "2026-12-21T04:55:00Z",
 "attrs": {"http.route": "/orders/{id}", "http.response.status_code": 500},
 "count": 120, "sum": 31.2, "buckets": [80, 30, 10], "bounds": [0.1, 0.5]}
```

- gauge, sum 지표는 `count`, `sum`, `buckets`, `bounds` 대신 `value` 하나를 둔다.
- 처음엔 받은 span 을 모두 저장한다. 양이 늘면 오류이거나 느린 트레이스는 모두, 나머지는 `trace_id` 로 정한 일부만 저장하도록 바꾼다. SDK 의 표본 비율은 1.0 으로 둔다. SDK 가 표본을 고르면 요청이 끝나기 전에 정해서 오류 트레이스도 같은 비율로 버려진다.
- `inf_telemetry_batch` 행은 넘기면 지운다("와치냥 안에서 넘기는 모양").
- `inf_telemetry` 는 날짜별 파티션을 30일 뒤 통째로 지운다. 파티션은 소유자 계정의 CronJob(`python -m app.db partitions`)이 하루 한 번 3일 앞까지 만들고 지난 것을 지운다. 와치냥 웹은 보고서를 만들 때 근거를 웹 DB 에 스냅숏으로 떠 가므로 그보다 길게 둔다. 고치거나 지우는 권한은 파티션 정리 작업만 갖는다.

## 와치냥 안에서 넘기는 모양

ops-api 안의 스레드가 `inf_telemetry_batch` 를 넘기고 지운다. 5xx, 429, 연결 실패는 `tries` 만큼 30초씩 늦춰 20번까지 다시 보내고, 4xx 는 다시 보내도 같아 바로 버린다. 받는 쪽이 멈추면 그 신호는 그 차례에 더 보내지 않는다. 행을 잠근 채 기다리면 ops-api 의 DB 연결을 오래 잡기 때문이다. 결과는 지표 `ingest_telemetry_forwarded_total{signal, outcome}` 로 센다. Tempo 를 두기 전까지 트레이스는 DB 에만 남는다. Alloy 는 거치지 않는다. Prometheus 가 OTLP 를 직접 받고, Loki 줄은 어차피 ops-api 가 다시 만들어야 해서다.

### Loki

ops-api 가 Loki push API(`/loki/api/v1/push`)로 보낸다. 라벨은 지금과 같다. 줄은 지금 JSON 로그 모양으로 다시 만든다. 그래서 OPS 의 Loki 조회와 사람의 Grafana 검색이 바뀌지 않는다. 매무새 stdout 수집과 함께 도는 동안에는 같은 줄이 두 번 들어가므로 넘기지 않는다(ops-api `OTLP_LOGS_TO_LOKI=false`, DB 에는 남는다). stdout 수집을 끌 때 켠다.

| 라벨 | 값 |
| --- | --- |
| `cluster` | `k8s.cluster.name` |
| `namespace` | `k8s.namespace.name` |
| `container` | `k8s.container.name` |
| `pod` | `k8s.pod.name` |

```
{"time":"2026-12-21T05:00:03.100Z","level":"ERROR","logger":"app.error","message":"주문 조회 실패","request_id":"9f1c2d7e4b6a","exc_info":"...","trace_id":"4bf92f35..."}
```

### Prometheus

ops-api 가 Prometheus OTLP 수신기(`/api/v1/otlp/v1/metrics`)로 보낸다. Prometheus 가 이름을 바꾼다. 점은 밑줄, 단위는 접미사가 된다. ops-api 가 리소스 속성 `k8s.namespace.name`, `k8s.container.name`, `k8s.pod.name` 값을 `namespace`, `container`, `pod` 이름으로 더하고, Prometheus 가 이 셋을 라벨로 올린다(`otlp.promoteResourceAttributes`). `job` 은 `service.name`(`maemusae-api`), `instance` 는 `service.instance.id`(Pod 이름)다. 나머지 리소스 속성은 `target_info` 에 남는다.

```
http_server_request_duration_seconds_count{job="maemusae-api", namespace="maemusae", container="api", pod="api-7c9d4b-x2k8q", http_route="/orders/{id}", http_response_status_code="500"} 120
```

늦게 다시 보낸 값이 거절되지 않게 Prometheus `tsdb.outOfOrderTimeWindow` 는 2시간이다.

## 경보와 근거 조회

경보 이름과 라벨(`app`, `container`, `pod`)은 바꾸지 않는다. 규칙의 식만 OTLP 지표로 옮긴다.

```yaml
- alert: MaemusaeHighErrorRate
  expr: |
    sum by (container) (increase(http_server_request_duration_seconds_count{namespace="maemusae", container="api", http_response_status_code=~"5.."}[5m]))
    / sum by (container) (increase(http_server_request_duration_seconds_count{namespace="maemusae", container="api"}[5m])) > 0.05
  for: 2m
  labels: { severity: warning, namespace: maemusae, app: api, container: api }
```

- `MaemusaeUnhandledException` 은 지금처럼 `ingest_events_total{event_name="app.exception.unhandled"}` 를 본다. 예외 이벤트는 이 계약과 상관없이 [service-ingest.md](service-ingest.md) 로 온다.
- 경보가 오면 OPS 는 `inf_telemetry` 에서 `container` 가 같은(Pod 라벨이 있으면 `instance` 도 같은) 행을 `startsAt` 10분 전부터 접수 시각까지 `time` 순으로 꺼내 근거로 쓴다. 규칙의 `annotations.lookback` 으로 경보마다 바꿀 수 있다.
- Pod 로그와 Pod 이벤트(재시작, OOM)는 매무새 프로세스가 보낼 수 없다. 지금처럼 Alloy 가 Kubernetes 에서 모은다.

## 보내는 쪽 규칙

[service-ingest.md](service-ingest.md) 의 규칙과 같다. 전송이 매무새 사용자 요청을 막거나 실패시키면 안 된다.

- SDK 의 Batch 처리기만 쓴다. 요청 처리 안에서 보내지 않는다.
- 큐 상한을 둔다(`OTEL_BLRP_MAX_QUEUE_SIZE`, `OTEL_BSP_MAX_QUEUE_SIZE` 2048). 가득 차면 버린다.
- 마스킹은 보내기 전에 한다. 지금 `PiiRedactFilter` 는 stdout 처리기에만 붙어 있고 메시지와 `path` 만 가린다. 스택트레이스는 가리지 않는다. OTel 로그 처리기에도 같은 필터를 붙이고, `redact_pii` 를 `exception.message`, `exception.stacktrace`, span 예외 이벤트, span 상태 메시지에도 적용한다. 통합 API 도 받은 뒤 같은 규칙으로 한 번 더 거른다("받는 쪽 규칙" 3).

## 옮기는 순서

1. 통합 API 가 OTLP 를 받아 DB 에 쓴다. 매무새는 지표와 트레이스부터 보낸다.
2. 마스킹을 보안팀이 확인한 뒤 로그를 보낸다.
3. OTLP 지표의 5xx 비율이 1분 요약과 일주일 동안 맞으면 `MaemusaeHighErrorRate` 식을 옮긴다. 그다음 `POST /api/v1/ingest/http-summary`, `service_http_*` 지표, `MaemusaeSummaryMissing` 경보를 한 번에 지운다.
4. OTLP 로그와 stdout 수집을 함께 운영한다. OTLP 로그가 안정되면 매무새 stdout 수집(`alloy-logs` 의 매무새 앱 컨테이너)을 끈다. Pod 이벤트 수집은 남긴다.

## 결정

2026-12-21 에 정한 것:

| 번호 | 정한 것 | 값 |
| --- | --- | --- |
| D1 | `inf_telemetry` 보관 기간 | 30일 |
| D4 | 근거 조회 시작 | `startsAt` 10분 전, `annotations.lookback` 으로 바꿈 |
| D5 | 매무새 stdout 수집 | OTLP 로그와 함께 운영하고, 안정되면 끈다. Pod 이벤트 수집은 남긴다 |
| D7 | 트레이스 저장소 | DB 에만. Tempo 는 나중 |
| D8 | 1분 요약을 지우는 시점 | OTLP 지표와 값을 맞춘 뒤 |
| D9 | 보내는 앱 | 매무새 api 만 |
| D6 | Prometheus 이름과 받는 방식 | 표준 변환 이름, `job=maemusae-api`, `instance` 는 Pod, `namespace`, `container`, `pod` 승격. Prometheus OTLP 수신기로 직접 보낸다 |
| D2 | 트레이스 표본과 접근 로그 | 트레이스 100%, 접근 로그는 보내지 않음. 양이 늘면 통합 API 가 오류, 느린 트레이스는 모두, 나머지는 일부만 저장 |
| D3 | 마스킹 | 매무새가 보내기 전에, 통합 API 가 받은 뒤 같은 규칙으로 한 번 더. 규칙은 보안팀이 확인한다 |
