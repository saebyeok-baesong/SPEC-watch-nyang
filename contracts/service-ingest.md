# 매무새 이벤트 → 통합 API

- 보내는 쪽: SERVICE api (보안, 감사 이벤트, 처리하지 못한 예외, 1분 요약)
- 받는 쪽: OPS ops-api(통합 API)와 그 지표를 보는 INFRA 경보 규칙(`gitops/monitoring/alert-rules.yaml`)
- 기준 파일: 이벤트 형식은 [공통 이벤트 형식 1.0](common-event-format.md), 예시 [`fixtures/events/valid/application-exception-unhandled.json`](../fixtures/events/valid/application-exception-unhandled.json)
- 바꿀 때: fullstack, infra, security 함께 리뷰. 결정 배경은 [adr 0006](../adr/0006-service-events-to-ingest-api.md)

매무새 api 가 통합 API 를 직접 호출해 이벤트와 1분 요약을 보낸다. 와치냥은 이 호출로 받은 기록과 카운터로만 장애와 보안 사건을 판단한다.

매무새 원본 로그(stdout)를 Alloy 가 Loki 에 보관하는 경로([log-shipping.md](log-shipping.md))는 판단에 쓰지 않는 보조 경로다. 사람이 검색하거나 장애가 열린 뒤 근거를 찾아볼 때만 쓴다. 이 계약의 호출을 대신하지 않는다. 아래를 바꾸면 경보가 오류 없이 조용히 빈다. 바꾸기 전에 이 문서를 먼저 고친다.

## 주소와 인증

| 항목 | 값 |
| --- | --- |
| 주소 | `http://ops-api.watchnyang.svc.cluster.local:8000`. 클러스터 안에서만 부른다 |
| 네트워크 | ops-api NetworkPolicy 가 `maemusae` namespace 의 api Pod 만 허용한다 |
| 인증 | `Authorization: Bearer <토큰>`. 매무새 전용 토큰 하나 |
| 토큰 원천 | Secrets Manager `watchnyang/maemusae-ingest-token`. ops-api 에는 `MAEMUSAE_TOKEN`(OPS 설정 `maemusae_token`), 매무새 api 에는 `OPS_INGEST_TOKEN` 으로 같은 값이 들어간다 |
| 호출자 | OPS `Caller` 의 `maemusae`. 이 토큰으로 들어온 이벤트와 요약의 `service` 는 반드시 `maemusae-api` 다 |

매무새 api 환경 변수:

| 이름 | 값 |
| --- | --- |
| `OPS_INGEST_URL` | `http://ops-api.watchnyang.svc.cluster.local:8000` |
| `OPS_INGEST_TOKEN` | 위 토큰 |

## 1. 이벤트: `POST /api/v1/events`

와치냥 서비스가 쓰는 엔드포인트와 본문을 그대로 쓴다.

- 본문은 `EventBatch` 다. 항목마다 `event` 에 공통 이벤트 하나를 넣는다. 한 번에 최대 500건이고, 하나라도 형식이 틀리면 전부 거절한다(400, 틀린 항목 번호와 칸 이름).
- 각 이벤트는 공통 이벤트 형식 1.0 을 통과해야 한다. 스키마는 바꾸지 않는다.
- `maemusae` 는 항목에 `origin` 을 붙일 수 없다. 대신 보내기는 worker 만 한다.
- 같은 `event_id` 는 한 번만 저장한다. 다시 보내도 중복으로 세지 않는다.

```
POST /api/v1/events
Authorization: Bearer <maemusae 토큰>
Content-Type: application/json

{"events": [{"event": <공통 이벤트>}, {"event": <공통 이벤트>}]}
```

보내는 이벤트:

| event_name | category | 언제 | 핵심 필드 |
| --- | --- | --- | --- |
| `auth.login_failed`, `auth.refresh_reused` 등 SERVICE `record_event` 가 내는 보안 이벤트 | `security`, `audit` | 지금 감사 이벤트를 남기는 곳 그대로 | `security.*` |
| `app.exception.unhandled` | `application` | 처리하지 못한 예외 하나마다 | 아래 표 |

`app.exception.unhandled` 의 값:

| 필드 | 값 |
| --- | --- |
| `service` | `maemusae-api` |
| `source` | `application` |
| `category` | `application` |
| `level` | `ERROR` |
| `outcome` | `failure` |
| `request_id` | 요청 ID. 없으면 `null` |
| `error.code` | 예외 클래스 이름을 대문자_밑줄로(`KeyError` → `KEY_ERROR`) |
| `infra.target.namespace` | `maemusae` |
| `infra.target.app` | `api` |
| `infra.target.container` | `api` |
| `infra.target.pod` | Pod 이름 |
| 나머지 | `null`. `security` 의 값과 `infra` 의 다른 묶음은 모두 `null` 이다 |

스택트레이스와 예외 메시지는 이벤트에 넣지 않는다. 스키마에 칸이 없다. 장애가 열린 뒤 OPS 가 근거를 찾을 때는 보조 경로로 보관된 원본 로그(Loki 의 `exc_info`)를 조회한다.

`event` 하나의 전체 예시(스키마 통과, `tools/check_contracts.py` 가 검사한다):

```json
{
  "schema_version": "1.0",
  "event_id": "7d2e4a91-6c3b-4f08-8e15-2b9a0c7f4d63",
  "timestamp": "2026-12-15T05:11:42.318Z",
  "tenant_id": "watchnyang-default",
  "service": "maemusae-api",
  "environment": "production",
  "source": "application",
  "category": "application",
  "event_name": "app.exception.unhandled",
  "level": "ERROR",
  "outcome": "failure",
  "request_id": "9f1c2d7e4b6a",
  "incident_id": null,
  "actor": {
    "ref": null
  },
  "error": {
    "code": "KEY_ERROR"
  },
  "security": {
    "rule_id": null,
    "subject_ref": null,
    "ip_ref": null,
    "session_ref": null,
    "resource_type": null,
    "resource_ref": null,
    "failed_count": null,
    "lock_threshold": null,
    "revoked_count": null
  },
  "infra": {
    "alert": {
      "name": null,
      "fingerprint": null,
      "severity": null,
      "status": null,
      "group_size": null,
      "deduplicated": null
    },
    "target": {
      "cluster": null,
      "namespace": "maemusae",
      "app": "api",
      "container": "api",
      "pod": "api-7c9d4b-x2k8q"
    },
    "deploy": {
      "image": null,
      "previous": null,
      "commit": null,
      "deployed_at": null,
      "by_rollback": null
    },
    "ai": {
      "node": null,
      "model": null,
      "tokens_in": null,
      "tokens_out": null,
      "usd_micros": null,
      "cache_hit": null,
      "llm_call_id": null,
      "doc_count": null,
      "spent_usd_micros": null
    },
    "evidence": {
      "has_stacktrace": null
    },
    "action": {
      "type": null,
      "result": null,
      "pr": null
    },
    "elapsed_sec": null,
    "reason_code": null,
    "report_hash": null
  },
  "privacy": {
    "policy_version": "2.0",
    "key_version": "v1",
    "status": "sanitized",
    "methods": [
      "field_policy",
      "hmac"
    ]
  }
}
```

## 2. 1분 요약: `POST /api/v1/ingest/http-summary`

5xx 비율을 판단할 요청 수와 5xx 수다. 이벤트가 아니라 숫자이고, 통합 API 는 DB 에 저장하지 않고 카운터만 올린다.

```
POST /api/v1/ingest/http-summary
Authorization: Bearer <maemusae 토큰>
Content-Type: application/json

{"service": "maemusae-api", "window_end": "2026-12-15T05:12:00.000Z", "window_sec": 60, "requests": 1234, "server_errors": 5}
```

| 필드 | 규칙 |
| --- | --- |
| `service` | 토큰의 서비스와 같아야 한다(`maemusae-api`) |
| `window_end` | 집계 구간이 끝난 시각. UTC, 밀리초, `Z` |
| `window_sec` | 집계 구간 길이(초). 1 ~ 300. 보통 60 |
| `requests` | 구간 안에 끝난 요청 수. 0 이상 정수 |
| `server_errors` | 그중 응답 코드가 5xx 인 수. 0 이상 정수, `requests` 이하 |

- 맞으면 `202 {"accepted": true}`, 틀리면 422.
- `/health`, `/health/ready`, `/metrics` 요청은 세지 않는다.
- 요청이 없던 구간도 `requests: 0` 으로 보낸다.

## 보내는 쪽 규칙

이벤트 전송이 매무새 사용자 요청을 막거나 실패시키면 안 된다.

- 사용자 요청 처리 안에서 기다리지 않는다. 큐에 넣고 백그라운드에서 보낸다.
- 요청 하나의 제한 시간은 짧게 둔다(2초).
- 전송이 실패하거나 시간이 지나도 사용자 응답은 바뀌지 않는다. 실패는 매무새 로그에 경고 한 줄로 남기고 버린다. 다시 보내지 않는다.
- 예외 이벤트는 모아서 보낸다. 짧은 간격(예: 1초) 또는 건수가 차면 한 `EventBatch` 로 보낸다. 한 번에 500건을 넘지 않는다.
- 큐에는 상한을 둔다. 가득 차면 새 이벤트를 버린다. 메모리가 늘어 api 가 죽으면 안 된다.
- 1분 요약은 Pod 마다 따로 보낸다. 통합 API 가 카운터로 더하므로 Pod 끼리 합치지 않는다.
- 보안 이벤트는 지금처럼 DB(`sec_audit_log`)에 먼저 쓴 뒤 같은 payload 를 보낸다. 전송 실패가 로그인 처리나 감사 로그 기록을 실패시키지 않는다.

## 3. 저장 (ops DB)

| 이벤트 category | 테이블 | 스키마 |
| --- | --- | --- |
| `security`, `audit` | `sec_event` | security 쪽(OPS #23 의 `sec_incident_*` 와 같은 곳) |
| `application`, `infrastructure` | `inf_service_event` | incident 쪽 |

두 테이블의 열은 같다.

| 열 | 타입 |
| --- | --- |
| `event_id` | `uuid` PK |
| `occurred_at` | `timestamptz`. 이벤트의 `timestamp` |
| `received_at` | `timestamptz default now()` |
| `service` | `text` |
| `event_name` | `text` |
| `level` | `text` |
| `incident_id` | `text null` |
| `payload` | `jsonb`. 이벤트 전체 |

- 인덱스 `(service, occurred_at)`.
- 같은 `event_id` 는 한 번만 저장한다(`ON CONFLICT DO NOTHING`).
- 한 이벤트로 판단되는 보안 규칙(A-01, A-03, W-01)은 받는 순간 사건을 연다(OPS #23).
- 보관 기간 정리는 다음 PR 에서 정한다.

## 4. 지표 (ops-api `/metrics`)

INFRA 경보 규칙이 이 이름에 기댄다. 이름이나 라벨을 바꾸면 이 문서와 규칙을 같은 때 고친다.

| 이름 | 종류 | 라벨 | 올리는 때 |
| --- | --- | --- | --- |
| `ingest_events_total` | Counter | `service`, `category`, `event_name` | 검사를 지나 새로 저장된 이벤트 1건마다. 중복은 세지 않는다 |
| `service_http_requests_total` | Counter | `service` | 1분 요약의 `requests` 만큼 |
| `service_http_server_errors_total` | Counter | `service` | 1분 요약의 `server_errors` 만큼 |
| `security_incidents_open` | Gauge | `service`, `severity` | 수집(scrape) 때 DB 에서 status 가 closed 아닌 사건 수를 센다. ops-api 가 재시작해도 맞다 |

ops-api 가 재시작하면 Counter 는 0 부터 다시 센다. 규칙은 `increase()` 로 보므로 리셋을 감안한다. ops-api Pod 가 여럿이면 규칙에서 `sum` 으로 합친다.

## 5. 경보 규칙 (INFRA `gitops/monitoring/alert-rules.yaml`)

알림 이름은 그대로 둔다. OPS `ALERT_KINDS` 와 inhibit 규칙이 이름에 기댄다. ops-api 지표의 `namespace` 는 `watchnyang` 이므로, [alertmanager-webhook.md](alertmanager-webhook.md) 의 라벨은 규칙에서 직접 붙인다.

| 알림 | 바뀌는 것 | 식 |
| --- | --- | --- |
| `MaemusaeUnhandledException` | Loki 규칙 → Prometheus 규칙 | 5분 동안 `app.exception.unhandled` 가 1건 이상 |
| `MaemusaeHighErrorRate` | Loki 규칙 → Prometheus 규칙 | 5분 동안 5xx 비율 5% 초과가 2분 이어짐 |
| `SecurityIncidentOpen` | 새로 | 닫히지 않은 P1, P2 보안 사건이 있음 |
| `SecurityLoginFailureSurge` | 새로 | 5분 동안 `auth.login_failed` 50건 초과 |

```yaml
- alert: MaemusaeUnhandledException
  expr: sum by (service) (increase(ingest_events_total{job="ops-api", service="maemusae-api", event_name="app.exception.unhandled"}[5m])) > 0
  labels: { severity: critical, namespace: maemusae, app: api, container: api }
- alert: MaemusaeHighErrorRate
  expr: |
    sum by (service) (increase(service_http_server_errors_total{job="ops-api", service="maemusae-api"}[5m]))
    / sum by (service) (increase(service_http_requests_total{job="ops-api", service="maemusae-api"}[5m])) > 0.05
  for: 2m
  labels: { severity: warning, namespace: maemusae, app: api, container: api }
- alert: SecurityIncidentOpen
  # 사건 등급(P1, P2)은 경보의 severity 라벨과 겹쳐 incident_severity 로 옮긴다
  expr: |
    max by (service, incident_severity) (
      label_replace(security_incidents_open{job="ops-api", severity=~"P1|P2"}, "incident_severity", "$1", "severity", "(.*)")
    ) > 0
  labels: { severity: critical, kind: security }
- alert: SecurityLoginFailureSurge
  expr: sum by (service) (increase(ingest_events_total{job="ops-api", event_name="auth.login_failed"}[5m])) > 50
  labels: { severity: warning, kind: security }
```

- 보안 경보(`kind="security"`)는 OPS 웹훅이 아니라 기존 Discord 경보 채널로 보낸다. 보안 전용 채널은 두지 않는다.
- Pod 상태, OOM, 준비 상태 경보(`MaemusaeApiNotReady`, `KubePodCrashLooping`, `KubePodOOMKilled`, `MaemusaeNoAvailableReplicas`, `MaemusaeMemoryNearLimit`)는 바꾸지 않는다. 매무새가 죽어 이벤트가 멈춘 것은 이 경보가 잡는다.

## 남는 위험

[adr 0006](../adr/0006-service-events-to-ingest-api.md) 에서 받아들였다.

- 통합 API 가 멈춘 동안 매무새 이벤트와 1분 요약은 잃는다. 재전송 버퍼는 없다.
- 매무새가 전송 코드를 배포하기 전까지 예외 급증, 5xx 비율 경보가 비어 있다.
- 매무새가 죽으면 이벤트도 멈춘다. 그때는 Pod 상태, 준비 상태 지표 경보가 잡는다.
