# HTTP 지표 요약 → 와치냥 웹

- 상태: 초안
- 보내는 쪽: OPS ops-api(통합 API)
- 받는 쪽: SERVICE-watch-nyang 의 운영 지표 화면, 일일 보고서
- 기준 파일: 스키마 [`metrics-summary`](schemas/metrics-summary.schema.json), 예시 [`fixtures/reads/metrics-summary`](../fixtures/reads/metrics-summary)
- 바꿀 때: fullstack, infra 함께 리뷰

매무새 api 가 OTLP 로 보낸 지표 `http.server.request.duration`([service-otlp.md](service-otlp.md))으로 구간별 요청 수, 5xx 수, 5xx 비율, 응답 시간 p50·p95, 경로·응답 코드별 요청 수를 돌려준다. 계산은 통합 API 가 하고 웹은 받은 값을 보여 주거나 웹 DB 에 남긴다. 웹은 DB 와 Prometheus 에 직접 붙지 않는다.

## 요청

```
GET /api/v1/metrics/summary?service=maemusae-api&start=2026-12-21T15:00:00Z&end=2026-12-22T15:00:00Z&step=3600
Authorization: Bearer <fullstack 토큰>
```

| 조건 | 규칙 |
| --- | --- |
| `service` | 기본 `maemusae-api`. 지금은 이것뿐이다 |
| `start`, `end` | 꼭 넣는다. 시간대를 붙인다(`Z` 또는 `+09:00`). `start` 는 포함, `end` 는 포함하지 않는다. 구간은 31일까지 |
| `step` | 칸 길이(초). `60`, `300`, `3600`, `86400` 중 하나. 기본 `3600`. 칸은 1440개까지 |

| 응답 | 뜻 |
| --- | --- |
| 200 | 아래 본문. 데이터가 없어도 200 이다 |
| 401 | 토큰이 틀렸다 |
| 404 | 모르는 `service` 다 |
| 422 | `start`, `end` 가 없거나 시간대가 없다. `start` 가 `end` 보다 늦거나 같다. 31일이나 1440칸을 넘는다. `step` 이 위 값이 아니다 |

오류 본문은 `{"detail": ...}` 다. 응답 시각은 모두 UTC, 밀리초, `Z` 다. 나중에 필드가 늘 수 있으므로 화면은 모르는 필드를 무시한다.

## 본문

```json
{
  "service": "maemusae-api",
  "start": "2026-12-21T15:00:00.000Z",
  "end": "2026-12-22T15:00:00.000Z",
  "step_sec": 3600,
  "expired": false,
  "computed_at": "2026-12-22T15:10:00.000Z",
  "total":  {"start": "2026-12-21T15:00:00.000Z", "end": "2026-12-22T15:00:00.000Z", "requests": 52, "server_errors": 1, "error_rate": 0.0192, "p50_ms": 7.9, "p95_ms": 38.5},
  "series": [
    {"start": "2026-12-21T15:00:00.000Z", "end": "2026-12-21T16:00:00.000Z", "requests": 0, "server_errors": 0, "error_rate": null, "p50_ms": null, "p95_ms": null}
  ],
  "routes": [
    {"method": "POST", "route": "/api/auth/login", "status_code": 401, "requests": 9}
  ]
}
```

전체 예시는 [`valid/hours.json`](../fixtures/reads/metrics-summary/valid/hours.json) 이다.

| 필드 | 규칙 |
| --- | --- |
| `total` | 구간 전체. `series` 를 모두 더한 값과 같다 |
| `series` | `start` 부터 `step_sec` 간격, 오래된 것부터. 마지막 칸은 짧을 수 있다 |
| `routes` | 구간 전체의 `method`, `route`, `status_code` 별 요청 수. 요청이 많은 것부터 최대 200줄. 0건인 줄은 없다. 경로가 맞지 않은 요청(404)은 `route` 가 `null` 이다 |
| `expired` | `start` 가 30일보다 오래돼 원본이 일부나 전부 지워졌다 |
| `computed_at` | 계산한 시각. 저장하지 않고 부를 때마다 계산한다 |

### 숫자

[incident-metrics.md](incident-metrics.md) 와 같은 규칙이다.

| 상태 | `requests` | `server_errors` | `error_rate` | `p50_ms`, `p95_ms` | 화면 |
| --- | --- | --- | --- | --- | --- |
| 데이터 없음 | `null` | `null` | `null` | `null` | "데이터 없음" |
| 요청 0건 | `0` | `0` | `null` | `null` | "요청 없음" |
| 요청 있음 | 1 이상 | 0 이상, `requests` 이하 | 0 ~ 1 | 0 이상 | 비율과 건수 |

- 데이터 없음은 그 칸에 표본이 하나도 없다는 뜻이다. 클러스터가 꺼졌거나 매무새가 보내지 못했다. 0% 로 보여 주지 않는다.
- `server_errors` 는 응답 코드 500 이상이다. 401, 404 같은 4xx 는 넣지 않는다.
- `error_rate` 는 `server_errors / requests` 를 소수점 넷째 자리로 반올림한 값이다. 퍼센트가 아니다.
- `p50_ms`, `p95_ms` 는 응답 시간 구간 개수로 어림한 값이다(구간 안은 직선 보간). 매무새 구간 경계는 5, 10, 25, 50, 75, 100, 250, 500, 750ms, 1, 2.5, 5, 7.5, 10초다. 10초를 넘으면 10000 으로 준다.

### 웹이 꺼내 쓰는 값

| 화면 값 | 꺼내는 곳 |
| --- | --- |
| 전체 요청 수 | `total.requests` |
| 서버 오류 건수, 비율 | `total.server_errors`, `total.error_rate` |
| 로그인 실패 건수 | `routes` 에서 `POST /api/auth/login` 이고 `status_code` 가 401 인 줄의 `requests`. 없으면 0건 |
| 로그인 시도 | `routes` 에서 `POST /api/auth/login` 인 줄을 모두 더한 값. 422(입력 형식 오류)는 빼도 된다 |
| 시간대별 그래프 | `series` |

로그인 공격 탐지(연속 실패)는 이 주소가 아니라 `GET /api/v1/events?event_name=auth.login_failed`([events-logs-read.md](events-logs-read.md))다. 매무새는 실패 한 건마다 이벤트를 보내지 않는다.

### 부르는 주기

| 쓰임 | 언제 | 조건 |
| --- | --- | --- |
| 일일 보고(전날) | 매일 00:10 KST 한 번 | 전날 00:00~24:00 KST, `step=3600` 또는 `86400` |
| 운영 화면 | 1분마다, 웹 백엔드가 한 번 받아 여러 사용자에게 나눈다 | 최근 1시간 `step=60`, 최근 24시간 `step=300` |

- 00:10 에 부르는 이유는 마지막 표본(15초 주기)이 저장될 시간을 두기 위해서다.
- 원본은 30일 보관이라 그 안에서는 다시 불러도 같은 값이 나온다. 일일 보고 값은 웹 DB 에 남긴다.
- WAF 가 IP 하나에 5분 300회로 막는다. 웹의 다른 조회와 함께 센다. 사용자마다 부르지 않는다.

## 보내는 쪽 규칙

- 원본은 `inf_telemetry` 의 `type = 'metric'`, `name = 'http.server.request.duration'` 행이다. 매무새가 15초마다 계열(Pod, 메서드, 경로, 응답 코드)마다 한 행씩 보낸다. 값은 계열이 생긴 뒤의 누적이다.
- 계열은 `instance`, `attrs`, `start` 로 가른다. Pod 가 다시 뜨면 새 계열이다.
- 칸의 요청 수는 칸 안 표본과 바로 앞 표본의 차이를 더한 값이다. 차이는 뒤 표본 시각의 칸에 넣는다. 그래서 칸 경계에서 15초까지 어긋날 수 있다.
- 구간 앞 1시간의 표본을 함께 읽어 계열마다 구간 직전 표본을 첫 차이의 기준으로 쓴다. 앞 표본이 없으면 계열의 `start` 가 구간 안일 때만 0 에서 시작한 것으로 본다. 아니면 첫 표본을 기준으로만 쓴다.
- 이어진 두 구간의 값을 더하면 두 구간을 한 번에 부른 값과 같다. 일일 값 7개를 더하면 한 주 값이다.
- 누적값이 줄면 다시 시작한 것으로 보고 뒤 값을 그대로 더한다.
- 응답을 만들 때 계산한다. 저장하지 않는다.

## 이번에 넣지 않는 것

- 다른 지표(`db.client.connection.count` 등). 쓰임이 정해지면 더한다.
- 트레이스 검색. 경로별 요청 수와 5xx 는 이 주소와 [traces-read.md](traces-read.md) 의 하루 경로별 요약으로 본다.
