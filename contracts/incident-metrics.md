# 장애 통계 → 와치냥 웹

- 상태: 초안
- 보내는 쪽: OPS ops-api(통합 API)
- 받는 쪽: SERVICE-watch-nyang 의 장애 상세 화면
- 기준 파일: 스키마 [`incident-metrics.schema.json`](schemas/incident-metrics.schema.json), 예시 [`fixtures/incident-metrics`](../fixtures/incident-metrics)
- 바꿀 때: fullstack, infra 함께 리뷰

장애 하나의 요청 수, 5xx 수, 5xx 비율을 장애 직전, 전날과 비교할 수 있게 돌려준다. 계산은 통합 API 가 하고 화면은 표시만 한다.

## 요청

```
GET /api/v1/incidents/{incident_id}/metrics
Authorization: Bearer <fullstack 토큰>
```

`incident_id` 는 `GET /api/v1/incidents` 가 주는 값 그대로다(예: `7f1d0a3e5b0c`). 화면에 보이는 번호(`INF-20261217-001`)가 아니다.

| 응답 | 뜻 |
| --- | --- |
| 200 | 아래 본문. 데이터가 없는 구간이 있어도 200 이다 |
| 401 | 토큰이 틀렸다 |
| 404 | 그런 장애가 없다 |
| 503 | 저장한 결과가 없는데 Prometheus 를 조회하지 못했다. "데이터 없음" 과 구분한다 |

오류 본문은 통합 API 의 다른 주소와 같은 `{"detail": "..."}` 다.

## 본문

```json
{
  "incident_id": "7f1d0a3e5b0c",
  "status": "final",
  "computed_at": "2026-12-17T05:23:00.000Z",
  "http": {
    "service": "maemusae-api",
    "incident":     {"start": "2026-12-17T05:05:00.000Z", "end": "2026-12-17T05:20:00.000Z", "requests": 300, "server_errors": 36, "error_rate": 0.12},
    "before":       {"start": "2026-12-17T04:05:00.000Z", "end": "2026-12-17T05:05:00.000Z", "requests": 1000, "server_errors": 2, "error_rate": 0.002},
    "previous_day": {"start": "2026-12-16T05:05:00.000Z", "end": "2026-12-16T05:20:00.000Z", "requests": null, "server_errors": null, "error_rate": null},
    "step_sec": 300,
    "series": [
      {"start": "2026-12-17T04:05:00.000Z", "end": "2026-12-17T04:10:00.000Z", "requests": 100, "server_errors": 0, "error_rate": 0.0}
    ]
  }
}
```

위 `series` 는 첫 칸만 적었다. 전체는 [`valid/final.json`](../fixtures/incident-metrics/valid/final.json) 에 있다.

| 필드 | 규칙 |
| --- | --- |
| `status` | `in_progress` 는 값이 더 바뀔 수 있다. `final` 은 저장한 결과이고 바뀌지 않는다 |
| `computed_at` | 값을 계산한 시각 |
| `http` | 요청 수를 받지 않는 대상(예: 매무새 web)의 장애면 `null`. 지금은 매무새 api 의 장애만 값이 있다 |
| `http.series` | `before` 시작부터 `incident` 끝까지 `step_sec` 간격. 오래된 것부터. 마지막 칸은 짧을 수 있다 |

시각은 모두 UTC, 밀리초, `Z` 다. 화면이 한국 시각으로 바꾼다. 나중에 필드가 늘 수 있으므로 화면은 모르는 필드를 무시한다.

### 구간

| 이름 | 시작 | 끝 |
| --- | --- | --- |
| `incident` | 경보 시작 5분 전 | 경보 해소 시각. 해소 전이면 계산한 시각. 시작부터 24시간을 넘지 않는다 |
| `before` | `incident` 시작 1시간 전 | `incident` 시작 |
| `previous_day` | `incident` 시작 24시간 전 | `incident` 끝 24시간 전 |

- 시작을 5분 당기는 이유는 5xx 경보가 지난 5분의 비율을 보기 때문이다. 오류는 경보보다 먼저 시작한다.
- 24시간에서 자르는 이유는 해소 알림을 받지 못한 장애가 끝없이 길어지지 않게 하기 위해서다.

### 숫자

| 상태 | `requests` | `server_errors` | `error_rate` | 화면 |
| --- | --- | --- | --- | --- |
| 데이터 없음 | `null` | `null` | `null` | "데이터 없음" |
| 요청 0건 | `0` | `0` | `null` | "요청 없음" |
| 요청 있음 | 1 이상 정수 | 0 이상 정수, `requests` 이하 | 0 ~ 1 | 비율과 건수 |

- `error_rate` 는 `server_errors / requests` 를 소수점 넷째 자리로 반올림한 값이다. 퍼센트가 아니다. `0.12` 는 12% 다.
- 클러스터가 꺼져 있던 시간은 데이터 없음이다. 0% 로 보여 주지 않는다.
- 화면은 비율 옆에 건수를 함께 보여 준다. 요청이 2건이면 1건만 실패해도 50% 다.
- 증감은 화면이 두 비율을 빼서 퍼센트포인트로 보여 준다. 응답에 따로 넣지 않는다.
- 요청은 통합 API 가 센 시각에 들어간다. 1분 요약으로 모아 오므로 실제보다 1, 2분 늦은 칸에 보일 수 있다.

## 보내는 쪽 규칙

- 구간이 끝나고 2분 뒤부터 `final` 로 계산해 ops DB 에 저장한다. 마지막 지표가 Prometheus 에 쌓일 시간을 둔다.
- 아무도 화면을 열지 않아도 저장한다. Prometheus 는 7일치만 보관해서 나중에는 계산할 수 없다.
- 건수는 카운터 표본의 차이를 더해 구한다. Prometheus `increase()` 는 쓰지 않는다. 표본이 1분에 하나라 5분 칸의 값을 1.25배까지 부풀리고, 칸 경계의 증가분을 빠뜨린다.
- 구한 `server_errors` 가 `requests` 보다 크면 `requests` 로 맞춘다.

### 숫자의 출처

지금은 1분 요약([service-ingest.md](service-ingest.md))으로 만든 `service_http_requests_total`, `service_http_server_errors_total` 이다. OTLP 지표로 옮기면 `http.server.request.duration` 의 요청 수와 응답 코드 500 이상의 수로 바꾼다. 출처가 바뀌어도 이 문서의 응답 형식은 바꾸지 않는다.

## 이번에 넣지 않는 것

p95 응답 시간. 지금 매무새의 응답 시간 구간은 0.1초, 0.5초, 1초뿐이라 값이 크게 어긋난다. 더 촘촘한 구간이 생기면 `http` 에 필드를 더한다.
