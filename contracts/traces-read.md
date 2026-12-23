# 트레이스 읽기 → 와치냥 웹

- 상태: 초안
- 보내는 쪽: OPS ops-api(통합 API)
- 받는 쪽: SERVICE-watch-nyang 의 긴급 보고서, 일일 보고서, 장애 상세 화면
- 기준 파일: 스키마 [`incident-traces`](schemas/incident-traces.schema.json), [`trace`](schemas/trace.schema.json), [`daily-traces`](schemas/daily-traces.schema.json), 예시 [`fixtures/traces`](../fixtures/traces)
- 바꿀 때: fullstack, infra, security 함께 리뷰

매무새 api 가 OTLP 로 보낸 트레이스([service-otlp.md](service-otlp.md))는 통합 API 가 `inf_telemetry` 에 30일 보관한다. 웹은 Prometheus, Loki, DB 에 직접 붙지 않고 이 주소로만 읽는다. 보고서에 넣은 값은 웹 DB 에 따로 남긴다. 30일이 지나면 여기서 다시 읽을 수 없다.

## 주소

모두 `Authorization: Bearer <fullstack 토큰>` 이다. 다른 토큰은 401 이다.

| 주소 | 내용 | 쓰는 곳 |
| --- | --- | --- |
| `GET /api/v1/incidents/{incident_id}/traces?limit=10` | 장애 구간의 서버 span 수, 오류 요청과 느린 요청 상위 `limit` 개 | 긴급 보고서 "어떤 요청이 실패했나" |
| `GET /api/v1/traces/{trace_id}` | 요청 하나의 span 전체 | 긴급 보고서 근거, 장애 상세 화면 |
| `GET /api/v1/reports/daily/{day}/traces?service=maemusae-api` | 그날(한국 날짜) 경로별 요청 수, 5xx, p95 | 일일 보고서 |

| 응답 | 뜻 |
| --- | --- |
| 200 | 아래 본문. 데이터가 없어도 200 이다(트레이스 한 건 조회는 빼고) |
| 401 | 토큰이 틀렸다 |
| 404 | 그런 장애가 없다. 그런 트레이스가 없다(형식이 틀린 `trace_id` 도). 모르는 `service` 다 |
| 422 | `limit` 이 1~50 밖이다. `day` 가 날짜가 아니다 |

오류 본문은 통합 API 의 다른 주소와 같은 `{"detail": ...}` 다. 시각은 모두 UTC, 밀리초, `Z` 다. 화면이 한국 시각으로 바꾼다. 나중에 필드가 늘 수 있으므로 화면은 모르는 필드를 무시한다.

## 장애 구간의 트레이스

구간은 [incident-metrics.md](incident-metrics.md) 의 `incident` 와 같다. 경보 시작 5분 전부터 해소 시각(해소 전이면 지금)까지, 24시간을 넘지 않는다.

```json
{
  "incident_id": "a44dd4a906cf",
  "service": "maemusae-api",
  "start": "2026-12-21T06:47:30.000Z",
  "end": "2026-12-21T07:02:30.000Z",
  "expired": false,
  "server_spans": 1335,
  "error_spans": 2,
  "errors": [
    {"trace_id": "4bf92f3577b34da6a3ce929d0e0e4736", "span_id": "00f067aa0ba902b7", "request_id": "9f1c2d7e4b6a4f0e8d3c2b1a09f8e7d6",
     "name": "GET /api/orders/{order_id}", "method": "GET", "route": "/api/orders/{order_id}", "status_code": 500,
     "start": "2026-12-21T06:58:12.345Z", "duration_ms": 812.4, "error": true, "status_message": null}
  ],
  "slowest": []
}
```

| 필드 | 규칙 |
| --- | --- |
| `service` | 트레이스를 보내는 대상의 장애만 값이 있다. 지금은 매무새 api(`maemusae-api`)뿐이다. 그 밖(매무새 web, Pod 장애)은 `null` 이고 `server_spans`, `error_spans` 도 `null`, 두 목록은 빈 배열이다 |
| `expired` | 구간 시작이 30일보다 오래돼 원본이 지워졌다(일부만 남았을 수도 있다). `true` 면 숫자는 0, 목록은 빈 배열이고, 화면은 "보관 기간 지남" 으로 보여 준다. "요청 없음" 과 구분한다 |
| `server_spans` | 구간에 시작한 서버 span(받은 요청) 수 |
| `error_spans` | 그중 응답 코드 500 이상이거나 상태가 `error` 인 수 |
| `errors` | 오류 span 을 최근 것부터 `limit` 개 |
| `slowest` | 모든 서버 span 을 오래 걸린 것부터 `limit` 개. 오류 span 이 다시 나올 수 있다 |

목록의 span 한 줄:

| 필드 | 규칙 |
| --- | --- |
| `trace_id`, `span_id` | 소문자 16진수 32자, 16자. `trace_id` 로 아래 트레이스 한 건을 읽는다 |
| `request_id` | 매무새 접근 로그, 공통 이벤트의 요청 ID 와 같다. 없으면 `null` |
| `name` | span 이름 |
| `method`, `route`, `status_code` | `http.request.method`, `http.route`, `http.response.status_code`. 경로가 맞지 않은 요청(404)은 `route` 가 `null` 이다. `route` 는 `/api/orders/{order_id}` 처럼 틀 이름이라 값이 들어가지 않는다 |
| `duration_ms` | 걸린 시간(밀리초, 소수 셋째 자리까지) |
| `error` | `status_code >= 500` 이거나 상태가 `error` |
| `status_message` | 상태 메시지. 마스킹을 거쳤다 |

## 트레이스 한 건

요청 하나가 거친 span 전체를 시작 시각 순서로 준다. 서버 span 하나와 그 아래 DB 질의(`sqlalchemy`), 외부 호출(`httpx`) span 이다.

```json
{
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
  "spans": [
    {"span_id": "00f067aa0ba902b7", "parent_span_id": null, "service": "maemusae-api",
     "name": "GET /api/orders/{order_id}", "kind": "server", "scope": "opentelemetry.instrumentation.fastapi",
     "start": "2026-12-21T06:58:12.345Z", "end": "2026-12-21T06:58:13.157Z", "duration_ms": 812.4,
     "status": "error", "status_message": null,
     "attrs": {"http.request.method": "GET", "http.route": "/api/orders/{order_id}", "http.response.status_code": 500, "request_id": "9f1c2d7e4b6a4f0e8d3c2b1a09f8e7d6"},
     "events": [{"name": "exception", "time": "2026-12-21T06:58:13.150Z", "attrs": {"exception.type": "KeyError", "exception.message": "'order'"}}]}
  ]
}
```

| 필드 | 규칙 |
| --- | --- |
| `kind` | `server`, `client`, `internal`, `producer`, `consumer`, `unspecified` |
| `status` | `unset`, `ok`, `error` |
| `attrs`, `events[].attrs` | 저장된 OTel 속성을 준다. 다만 접속자를 알아볼 수 있는 `client.address`(IP), `user_agent.original` 은 뺀다. 값은 문자열, 숫자, 참거짓, 배열이다. 키는 늘어날 수 있다 |

## 하루 경로별 요약

그날 한국 시각 0시부터 다음 날 0시까지 시작한 서버 span 을 `method`, `route` 별로 센다.

```json
{
  "date": "2026-12-21",
  "service": "maemusae-api",
  "start": "2026-12-20T15:00:00.000Z",
  "end": "2026-12-21T15:00:00.000Z",
  "expired": false,
  "server_spans": 1520,
  "error_spans": 2,
  "routes": [
    {"method": "GET", "route": "/api/auth/terms", "requests": 760, "server_errors": 0, "error_rate": 0.0, "p95_ms": 4.1, "max_ms": 31.2}
  ]
}
```

| 필드 | 규칙 |
| --- | --- |
| `server_spans`, `error_spans` | 장애 구간과 같은 뜻이다. 그날 전체를 센다 |
| `routes` | 요청이 많은 것부터 최대 50개. 51번째부터는 빼고 `server_spans` 에만 센다. 경로가 맞지 않은 요청(`route` 가 `null`)은 같은 `method` 끼리 한 줄로 센다 |
| `expired` | 그날 시작이 30일보다 오래됐다. 숫자는 0, `routes` 는 빈 배열이다 |
| `server_errors` | 응답 코드 500 이상. 상태만 `error` 인 것은 세지 않는다 |
| `error_rate` | `server_errors / requests` 를 소수점 넷째 자리로 반올림. 퍼센트가 아니다 |
| `p95_ms`, `max_ms` | 걸린 시간의 95번째 백분위수(연속 보간), 최댓값 |

5xx 비율의 공식 숫자는 [incident-metrics.md](incident-metrics.md) 와 1분 요약이다. 이 요약은 표본 없이 모든 요청을 세지만, 클러스터가 꺼져 있던 시간과 Pod 가 보내지 못하고 버린 span 은 빠진다.

## 보내는 쪽 규칙

- 원본은 `inf_telemetry` 의 `type = 'span'` 행이다. 받을 때 매무새와 통합 API 가 같은 규칙으로 두 번 가렸다(service-otlp.md "마스킹").
- 위 정렬대로 준다. 같은 값이면 span 목록은 `span_id` 순, 경로 목록은 `method`, `route` 순(`null` 은 뒤)이다.
- 응답을 만들 때 계산한다. 저장하지 않는다.

## 받는 쪽 규칙

- 트레이스 한 건의 `attrs` 는 원문에 가깝다(실제 경로 `url.path`, 질의 문자열 `url.query`, DB 질의문, 요청 ID). 화면에 보여 줄 때 권한을 확인하고 조회 기록을 남긴다(SERVICE-watch-nyang CLAUDE.md 원칙 3).
- 보고서에 근거로 넣을 때는 `trace_id`, `request_id` 를 함께 적는다.

## 이번에 넣지 않는 것

- 로그. 시간 구간으로 읽는 `GET /api/v1/logs` 를 [events-logs-read.md](events-logs-read.md) 에서 정한다. 보안팀이 마스킹을 확인한 뒤 연다.
- 지표 원본. 5xx 비율은 incident-metrics.md 로 읽는다.
- 트레이스 검색(경로, 시간 범위, 응답 코드로 찾기). 쓰임이 정해지면 더한다.
