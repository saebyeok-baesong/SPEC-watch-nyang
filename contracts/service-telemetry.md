# 매무새 로그와 지표 → 통합 API

- 상태: 초안. [adr 0007](../adr/0007-telemetry-direct-push.md)
- 보내는 쪽: SERVICE api
- 받는 쪽: OPS ops-api(통합 API), 그 뒤의 Alloy, Loki, Prometheus, INFRA 경보 규칙
- 바꿀 때: fullstack, infra, security 함께 리뷰

보안, 감사 이벤트(`POST /api/v1/events`), 주소, 인증은 [service-ingest.md](service-ingest.md) 를 그대로 따른다. 이 문서는 로그와 지표를 받는 입구와, 받은 뒤 경보까지 가는 길을 정한다.

## 0. 무엇을 언제 보내는가

| 종류 | 주소 | 언제 | RDS |
| --- | --- | --- | --- |
| 보안, 감사 이벤트 | `POST /api/v1/events` | 발생할 때 건별 | `sec_event` |
| 로그 | `POST /api/v1/ingest/logs` | 10초마다, 또는 200줄이 모이면 | `tel_log` |
| 지표 | `POST /api/v1/ingest/metrics` | 1분마다 | `tel_metric_sample`, `tel_metric_total` |

보내는 쪽 규칙(사용자 요청을 막지 않는다, 제한 시간 2초, 큐 상한, 실패하면 경고 한 줄 남기고 버린다)은 [service-ingest.md](service-ingest.md#보내는-쪽-규칙) 와 같다. Pod 마다 따로 보낸다.

## 1. 로그: `POST /api/v1/ingest/logs`

```
POST /api/v1/ingest/logs
Authorization: Bearer <maemusae 토큰>
Content-Type: application/json

{
  "service": "maemusae-api",
  "pod": "api-7c9d4b-x2k8q",
  "logs": [
    {
      "log_id": "3b0f6f0e-2a8c-4d7e-9a51-6f2c1d0b8e44",
      "time": "2026-12-17T05:11:42.318Z",
      "level": "ERROR",
      "category": "application",
      "logger": "app.error",
      "message": "Unhandled exception",
      "request_id": "9f1c2d7e4b6a",
      "exc_info": "Traceback (most recent call last): ...",
      "attrs": {"method": "GET", "path": "/api/v1/items", "duration_ms": 12}
    }
  ]
}
```

| 필드 | 규칙 |
| --- | --- |
| `service` | 토큰의 서비스와 같아야 한다 |
| `pod` | 보낸 Pod 이름 |
| `logs` | 1 ~ 500줄 |
| `log_id` | 보내는 쪽이 만드는 UUID. 같은 값은 한 번만 저장한다 |
| `time` | 로그가 생긴 시각. UTC, 밀리초, `Z` |
| `level` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` |
| `category` | `application`, `infrastructure`, `security` |
| `logger` | 로거 이름. 처리하지 못한 예외는 `app.error` |
| `message` | 4 KiB 까지 |
| `request_id` | 없으면 `null` |
| `exc_info` | 스택트레이스. 없으면 `null`. 32 KiB 까지 |
| `attrs` | 그 밖의 값. 평평한 객체, 4 KiB 까지 |

- 맞으면 `202 {"accepted": <새로 저장한 줄 수>}`. 하나라도 틀리면 전부 거절한다(422, 틀린 줄 번호와 필드).
- 보내는 로그: `WARNING` 이상 전부, 그리고 처리하지 못한 예외. 접근 로그(`app.access`)는 보내지 않는다. 요청 수와 5xx 는 지표로 보낸다.
- 토큰, 비밀번호, 키, 복호화한 개인정보는 넣지 않는다. `exc_info` 는 가려지지 않으니 예외 메시지에 개인정보를 넣지 않는다([log-shipping.md](log-shipping.md#로그에-남기지-않는-것) 와 같다).

## 2. 지표: `POST /api/v1/ingest/metrics`

```
POST /api/v1/ingest/metrics
Authorization: Bearer <maemusae 토큰>
Content-Type: application/json

{
  "service": "maemusae-api",
  "pod": "api-7c9d4b-x2k8q",
  "window_end": "2026-12-17T05:12:00.000Z",
  "window_sec": 60,
  "samples": [
    {"name": "http_requests", "value": 1234},
    {"name": "http_server_errors", "value": 5}
  ]
}
```

| 필드 | 규칙 |
| --- | --- |
| `window_end` | 집계 구간이 끝난 시각. UTC, 밀리초, `Z` |
| `window_sec` | 1 ~ 300. 보통 60 |
| `samples[].name` | 아래 표에 있는 이름만 |
| `samples[].value` | 구간 안에 늘어난 수. 0 이상 정수 |

받는 이름:

| name | 뜻 | 규칙 |
| --- | --- | --- |
| `http_requests` | 구간 안에 끝난 요청 수. `/health`, `/health/ready`, `/metrics` 는 세지 않는다 | |
| `http_server_errors` | 그중 5xx 응답 수 | `http_requests` 이하 |

- 맞으면 `202 {"accepted": true}`, 틀리면 422.
- 요청이 없던 구간도 0 으로 보낸다. 끊김 경보가 이것으로 살아 있음을 안다.
- 같은 `(service, pod, name, window_end)` 는 한 번만 받는다. 다시 보내도 두 번 세지 않는다.
- 이름을 더하려면 이 표에 먼저 더한다. 지금은 늘어난 수(Counter)만 받는다.

## 3. 저장 (RDS ops DB)

| 테이블 | 열 | 키, 인덱스 | 보관 |
| --- | --- | --- | --- |
| `tel_log` | `log_id uuid`, `service`, `pod`, `occurred_at`, `received_at`, `level`, `category`, `logger`, `message`, `request_id`, `exc_info`, `attrs jsonb`, `shipped_at null` | PK `log_id`. `(service, occurred_at)`. `shipped_at IS NULL` 부분 인덱스 | 7일 |
| `tel_metric_sample` | `service`, `pod`, `name`, `window_end`, `window_sec`, `value`, `received_at` | PK `(service, pod, name, window_end)` | 30일 |
| `tel_metric_total` | `service`, `name`, `total bigint`, `updated_at` | PK `(service, name)` | 지우지 않는다 |
| `tel_event_total` | `service`, `category`, `event_name`, `total bigint` | PK `(service, category, event_name)` | 지우지 않는다 |

- 표본을 새로 저장한 같은 트랜잭션에서 `tel_metric_total.total` 에 더한다. 중복으로 저장되지 않은 표본은 더하지 않는다.
- 이벤트를 새로 저장한 같은 트랜잭션에서 `tel_event_total.total` 에 1 을 더한다.
- 보관 기간이 지난 `tel_log`, `tel_metric_sample` 은 매일 지운다. 누계 테이블은 지우지 않으므로 Counter 가 줄지 않는다.

## 4. 지표 (ops-api `/metrics`)

Prometheus 가 ServiceMonitor 로 직접 수집한다(job `ops-api`). 값은 모두 수집할 때 RDS 에서 읽는다. ops-api 가 여럿이면 모든 Pod 가 같은 값을 내므로 규칙은 `sum` 이 아니라 `max` 로 묶는다.

| 이름 | 종류 | 라벨 | 읽는 곳 |
| --- | --- | --- | --- |
| `service_http_requests_total` | Counter | `service` | `tel_metric_total` 의 `http_requests` |
| `service_http_server_errors_total` | Counter | `service` | `tel_metric_total` 의 `http_server_errors` |
| `ingest_events_total` | Counter | `service`, `category`, `event_name` | `tel_event_total` |
| `security_incidents_open` | Gauge | `service`, `severity` | 닫히지 않은 보안 사건 수(지금과 같다) |
| `telemetry_last_received_timestamp_seconds` | Gauge | `service`, `kind`(`logs`, `metrics`, `events`) | 종류마다 마지막 `received_at` |
| `telemetry_logs_unshipped` | Gauge | `service` | `shipped_at IS NULL` 이고 1분 넘게 지난 `tel_log` 수 |

`name` 이 `X` 인 표본은 `service_X_total` 로 낸다.

## 5. 로그 → Alloy → Loki

통합 API 는 `tel_log` 에 저장한 뒤 Alloy 로 push 하고, 성공하면 `shipped_at` 을 적는다. 실패한 줄은 30초마다 다시 보낸다.

```
POST http://alloy.<namespace>.svc.cluster.local:3500/loki/api/v1/push
{"streams": [{
  "stream": {"source": "ingest", "service": "maemusae-api", "category": "application", "level": "ERROR"},
  "values": [["<time 의 유닉스 나노초 문자열>", "<로그 한 줄 JSON>"]]
}]}
```

| 항목 | 값 |
| --- | --- |
| Loki 라벨 | `source="ingest"`, `service`, `category`, `level`. 이 넷만 쓴다 |
| 줄 내용 | `log_id`, `pod`, `logger`, `message`, `request_id`, `exc_info`, `attrs` 를 담은 JSON 한 줄 |
| 시각 | 로그의 `time`. 받은 시각이 아니다 |
| 다시 보낼 때 | Loki 는 같은 라벨 묶음 안에서 시각과 내용이 같은 줄을 한 번만 저장한다 |
| Alloy | `loki.source.api` 3500 포트 → `loki.write`. NetworkPolicy 는 ops-api Pod 만 허용 |
| 보관 | S3 `loki/` 14일 |

OPS 가 장애 근거를 찾을 때는 `{source="ingest", service="maemusae-api"} | json | request_id="..."` 처럼 조회한다.

## 6. 경보 규칙

숫자는 Prometheus, 로그 내용은 Loki 가 건다. 같은 알림을 두 곳에 두지 않는다. 알림 이름은 OPS `ALERT_KINDS` 와 inhibit 규칙이 기대므로 그대로 둔다. 라벨은 [alertmanager-webhook.md](alertmanager-webhook.md) 에 맞춰 규칙에서 붙인다.

| 알림 | 거는 곳 | 조건 |
| --- | --- | --- |
| `MaemusaeUnhandledException` | Loki | 5분 동안 `logger="app.error"` 줄이 1건 이상 |
| `MaemusaeHighErrorRate` | Prometheus | 5분 동안 5xx 비율 5% 초과가 2분 이어짐 |
| `MaemusaeTelemetryMissing` | Prometheus | 지표가 3분 넘게 들어오지 않음 |
| `OpsLogShipStuck` | Prometheus | Loki 로 보내지 못한 로그가 5분 넘게 남음 |
| `SecurityIncidentOpen` | Prometheus | 닫히지 않은 P1, P2 보안 사건이 있음 |
| `SecurityLoginFailureSurge` | Prometheus | 5분 동안 `auth.login_failed` 50건 초과 |

Loki 규칙:

```yaml
- alert: MaemusaeUnhandledException
  expr: |
    sum by (service) (
      count_over_time({source="ingest", service="maemusae-api"} | json | logger="app.error" [5m])
    ) > 0
  labels: { severity: critical, namespace: maemusae, app: api, container: api }
```

Prometheus 규칙:

```yaml
- alert: MaemusaeHighErrorRate
  expr: |
    max by (service) (increase(service_http_server_errors_total{job="ops-api", service="maemusae-api"}[5m]))
    / max by (service) (increase(service_http_requests_total{job="ops-api", service="maemusae-api"}[5m])) > 0.05
  for: 2m
  labels: { severity: warning, namespace: maemusae, app: api, container: api }
- alert: MaemusaeTelemetryMissing
  expr: |
    time() - max by (service) (telemetry_last_received_timestamp_seconds{job="ops-api", service="maemusae-api", kind="metrics"}) > 180
  labels: { severity: critical, namespace: maemusae, app: api, container: api }
- alert: OpsLogShipStuck
  expr: max by (service) (telemetry_logs_unshipped{job="ops-api"}) > 0
  for: 5m
  labels: { severity: warning }
- alert: SecurityIncidentOpen
  expr: |
    max by (service, incident_severity) (
      label_replace(security_incidents_open{job="ops-api", severity=~"P1|P2"}, "incident_severity", "$1", "severity", "(.*)")
    ) > 0
  labels: { severity: critical, kind: security }
- alert: SecurityLoginFailureSurge
  expr: max by (service) (increase(ingest_events_total{job="ops-api", event_name="auth.login_failed"}[5m])) > 50
  labels: { severity: warning, kind: security }
```

- 인프라 경보는 Alertmanager → 통합 API 웹훅 → AI 분석으로 간다. 보안 경보(`kind="security"`)는 Discord 로 간다.
- Pod 상태, OOM, 준비 상태 경보(`MaemusaeApiNotReady`, `KubePodCrashLooping`, `KubePodOOMKilled`, `MaemusaeNoAvailableReplicas`, `MaemusaeMemoryNearLimit`)는 바꾸지 않는다.

## 7. 감지까지 걸리는 시간 (대략)

| 경로 | 가장 늦을 때 |
| --- | --- |
| 로그 → Loki 경보 | 보내는 주기 10초 + Alloy, Loki 수 초 + ruler 평가 1분 ≈ 1분 20초 |
| 지표 → Prometheus 경보 | 보내는 주기 1분 + 수집 30초 + 평가 30초 + `for` 2분 ≈ 4분 |
| 보안 단건 규칙 | 받는 순간 사건을 연다 |
