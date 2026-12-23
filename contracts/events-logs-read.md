# 이벤트와 로그 줄 읽기 → 와치냥 웹

- 상태: 초안. `GET /api/v1/logs` 는 보안팀이 웹에 보여 줘도 된다고 확인하기 전까지 열지 않는다
- 보내는 쪽: OPS ops-api(통합 API)
- 받는 쪽: SERVICE-watch-nyang 의 로그 화면, 보고서 근거
- 기준 파일: 스키마 [`events-page`](schemas/events-page.schema.json), [`logs-page`](schemas/logs-page.schema.json), 예시 [`fixtures/reads`](../fixtures/reads)
- 바꿀 때: fullstack, infra, security 함께 리뷰

통합 API 의 읽기 주소는 장애, 5xx 통계, 일일 보고, 트레이스만 준다. 이 문서는 시간 구간으로 원본 행을 읽는 주소 두 개를 더한다. 웹은 DB 와 Loki 에 직접 붙지 않는다.

| 주소 | 원본 | 여는 때 |
| --- | --- | --- |
| `GET /api/v1/events` | `sec_event`, `inf_service_event` | 이 계약을 합의하고 OPS 가 구현하면 |
| `GET /api/v1/logs` | `inf_telemetry` 의 `type = 'log'` | 아래 "로그 줄을 여는 순서"를 마치면. 그 전에는 주소가 없어 404 다 |

## 공통 규칙

- `Authorization: Bearer <fullstack 토큰>` 이다. 다른 토큰은 401 이다. 읽기만 한다.
- `start`, `end` 는 꼭 넣는다. `2026-12-21T15:00:00Z` 처럼 UTC 로 쓴다. `start` 는 포함하고 `end` 는 포함하지 않는다. 한국 날짜 하루는 웹이 UTC 로 바꿔 보낸다.
- 구간은 일이 일어난 시각(`event.timestamp`, `time`)으로 자른다. 받은 시각이 아니다.
- 최근 것부터 준다. 시각이 같으면 `event_id`, `log_id` 가 큰 것부터 준다.
- `limit` 은 1~200 이고 기본은 50 이다.
- 다음 쪽은 `next_cursor` 값을 `cursor` 에 넣고 나머지 조건은 그대로 두고 부른다. 마지막 쪽이면 `null` 이다. 값의 뜻은 정하지 않으므로 웹이 풀어 쓰지 않는다.
- 조건을 여러 개 넣으면 모두 맞는 행만 준다.
- 응답 시각은 모두 UTC, 밀리초, `Z` 다. 오류 본문은 `{"detail": ...}` 다. 나중에 필드가 늘 수 있으므로 화면은 모르는 필드를 무시한다. 스키마는 보내는 쪽 검사용이다.

| 응답 | 뜻 |
| --- | --- |
| 200 | 아래 본문. 맞는 행이 없어도 200 이고 목록이 빈 배열이다 |
| 401 | 토큰이 틀렸다 |
| 422 | `start`, `end` 가 없거나 시간대가 없다. `start` 가 `end` 보다 늦거나 같다. 구간이 상한보다 길다. `limit`, `cursor`, 조건 값의 형식이 틀렸다 |

쪽 번호 대신 커서를 쓴다. 저장에 실패한 이벤트는 나중에 다시 들어와서, 쪽 번호로 넘기면 같은 행이 두 번 나오거나 빠진다. 2026-12-23 운영 DB 에는 일어난 지 3일 뒤에 저장된 이벤트가 있다.

## `GET /api/v1/events`

| 조건 | 규칙 |
| --- | --- |
| `start`, `end` | 구간은 31일까지 |
| `category` | `security`, `audit`, `infrastructure`, `application`. 여러 번 쓸 수 있다. 없으면 모두 |
| `service` | `maemusae-api`, `external`, `watchnyang-ops-api` 등. 여러 번 쓸 수 있다. 모르는 이름이면 빈 목록이다 |
| `level` | `DEBUG`, `INFO`, `WARN`, `ERROR`, `FATAL`. 여러 번 쓸 수 있다 |
| `event_name` | 이름이 똑같은 것 |
| `incident_id` | `INC-YYYYMMDD-NNN`(보안 사건) 또는 `INF-YYYYMMDD-NNN`(인프라 장애). 번호 규칙은 [공통 이벤트 형식](common-event-format.md)과 같다. `GET /api/v1/incidents` 의 `incident_id`(16진수)가 아니라 `display_id` 다 |

```json
{
  "start": "2026-12-21T15:00:00.000Z",
  "end": "2026-12-22T15:00:00.000Z",
  "total": 1,
  "events": [
    {
      "received_at": "2026-12-22T04:50:31.120Z",
      "incident_ids": ["INC-20261222-001"],
      "event": {"schema_version": "1.0", "event_id": "3b0c2f6e-1d4a-4c8e-9a51-6f2e7d9b0c14", "...": "공통 이벤트 형식 1.0 전체"}
    }
  ],
  "next_cursor": null
}
```

| 필드 | 규칙 |
| --- | --- |
| `total` | 조건에 맞는 전체 행 수. 쪽과 상관없다. 쪽을 넘기는 사이 이벤트가 들어오면 바뀔 수 있다 |
| `events[].event` | 저장한 [공통 이벤트 형식 1.0](common-event-format.md) 그대로. 키를 빼거나 더하지 않는다 |
| `events[].received_at` | 통합 API 가 저장한 시각 |
| `events[].incident_ids` | 이 이벤트가 속한 장애(`event.incident_id`)와 이 이벤트로 만든 보안 사건. 없으면 빈 배열이고 많아야 2개다. `event.incident_id` 만 보면 안 된다. 보안 이벤트는 사건보다 먼저 저장되므로 그 값이 `null` 이다 |

## `GET /api/v1/logs`

매무새 api 가 OTLP 로 보낸 로그 줄이다. 매무새 web 로그, Pod 로그, 와치냥 자신의 로그는 여기 없다.

| 조건 | 규칙 |
| --- | --- |
| `start`, `end` | 구간은 24시간까지 |
| `service` | 하나만. 기본 `maemusae-api`. 모르는 이름이면 404 |
| `severity` | `DEBUG`, `INFO`, `WARN`, `ERROR`, `CRITICAL`. 여러 번 쓸 수 있다. 가장 높은 등급은 이벤트의 `level` 에서 `FATAL`, 여기서 `CRITICAL` 이다 |
| `request_id`, `trace_id` | 값이 똑같은 것. 이벤트, 트레이스와 잇는다 |

```json
{
  "service": "maemusae-api",
  "start": "2026-12-22T04:00:00.000Z",
  "end": "2026-12-22T05:00:00.000Z",
  "expired": false,
  "logs": [
    {"log_id": "184467", "time": "2026-12-22T04:12:30.120Z", "severity": "ERROR", "logger": "app.error",
     "container": "api", "body": "처리하지 못한 예외", "request_id": "9f1c2d7e4b6a4f0e8d3c2b1a09f8e7d6",
     "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736", "span_id": "00f067aa0ba902b7",
     "attrs": {"exception.type": "KeyError", "exception.message": "'order'"}}
  ],
  "next_cursor": null
}
```

| 필드 | 규칙 |
| --- | --- |
| `log_id` | 로그 줄 번호. 보고서 근거에 적는 값이다. 문자열로 다룬다 |
| `severity` | 매무새의 OTel SDK 가 보낸 `severityText` 그대로. SDK 가 Python 의 `WARNING` 을 `WARN` 으로 바꾼다 |
| `logger` | 로거 이름(OTLP scope). `app.error`, `app.access` 등 |
| `body` | 마스킹을 거친 메시지. 메시지가 없으면 `null` |
| `request_id`, `trace_id`, `span_id` | 없으면 `null` |
| `attrs` | 나머지 로그 속성. `request_id` 는 위로 올리고 뺀다. `client.address`, `user_agent.original` 도 뺀다 |
| `expired` | `start` 가 30일보다 오래됐다. 지난 파티션은 지워지므로 앞부분이 빠졌거나 비어 있다 |

`total` 은 주지 않는다. 로그 줄은 많아서 부를 때마다 세지 않는다.

### 로그 줄을 여는 순서

로그 줄은 2026-12-22 부터 DB 에 저장한다(INFRA #136). 그때 보안팀이 확인한 것은 저장이다. 웹 사용자에게 보여 주는 것은 따로 확인한다.

INFRA #136 에 적힌, 가드레일 `fast` 가 가리지 않는 값은 다음과 같다.

- 이름, 주소, IP
- `{"password": "값"}` 모양의 비밀번호, 앞에 Bearer 가 없는 JWT, 쿠키
- `-` 없는 주민등록번호와 카드번호

1. 보안팀이 위 값이 남을 수 있는 `body`, `exception.message`, `exception.stacktrace` 를 웹에 줘도 되는지 정한다. 더 가리거나 빼야 하면 이 계약에 적는다.
2. OPS 가 정한 대로 가리고 주소를 연다.

## 받는 쪽 규칙

- fullstack 토큰은 웹 서버에만 둔다. 통합 API 는 토큰만 확인하고 어떤 사용자가 보는지는 모른다.
- 웹 서버가 사용자 권한을 확인하고 조회 기록을 남긴 뒤 보여 준다. 보안 담당에게만 보일 것은 웹이 `category` 로 나눈다.
- 보고서에 넣은 행은 그때 내용을 `event_id` 나 `log_id` 와 함께 웹 DB 에 남긴다. 로그 줄은 30일 뒤 다시 읽을 수 없다.
- 지난 구간에도 나중에 이벤트가 더 들어올 수 있다. 보고서에는 조회한 시각을 적는다.

## 이번에 넣지 않는 것

- 글자 검색(`q`). 위 조건으로 부족한 화면이 정해지면 더한다.
- 한 건 조회(`/events/{event_id}`). 목록이 이미 전체 내용을 준다.
- Loki 에만 있는 Pod 로그와 매무새 web 로그.
- 가명을 원래 값으로 되돌리는 기능. 통합 API 는 원문을 받지 않는다.
