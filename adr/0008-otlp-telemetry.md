# 0008 매무새 로그, 트레이스, 지표는 OTLP 로 통합 API 에 보내고 DB 에 먼저 쓴다

- 상태: 제안
- 날짜: 2026-12-21

## 배경

[adr 0006](0006-service-events-to-ingest-api.md) 으로 매무새는 이벤트와 1분 요약을 통합 API 에 보낸다. 판단에 쓰는 숫자는 이것뿐이고, 원본 로그는 Alloy 가 stdout 을 읽어 Loki 에 둔다.

남은 문제:

| 문제 | 지금 |
| --- | --- |
| 근거가 사라진다 | Loki 는 14일, Prometheus 는 7일 뒤 지운다. 와치냥 웹은 보고서를 만들 때 당시 근거를 웹 DB 에 스냅숏으로 남기기로 했다. 그 전에 근거가 와치냥 안에 남아 있어야 한다 |
| 요청 하나를 따라갈 수 없다 | 트레이스가 없다. 장애 분석은 스택트레이스와 로그 줄 수까지만 본다 |
| 형식을 직접 정한다 | 1분 요약처럼 필드를 늘릴 때마다 SPEC 계약, 매무새 코드, OPS 파서를 같이 고친다 |

두 안을 검토했다. 직접 정한 JSON 으로 로그와 지표를 받는 안(0007 초안)과, OTel SDK 로 OTLP 를 받아 DB 에 먼저 쓰는 안(팀원 제안, 2026-12-18)이다. 0007 은 근거를 Loki 에 두어 14일 뒤 사라지고 트레이스가 없다.

## 결정

매무새 api 는 OTel SDK 로 로그, 트레이스, 지표를 OTLP/HTTP 로 통합 API 에 보낸다. 통합 API 는 받은 것을 ops DB(`inf_telemetry_batch`, `inf_telemetry`)에 먼저 쓰고 지표는 Prometheus OTLP 수신기, 로그는 Loki push API 로 보낸다. 계약은 [contracts/service-otlp.md](../contracts/service-otlp.md) 에 둔다.

```mermaid
flowchart LR
    API[매무새 api<br/>OTel SDK] -->|OTLP/HTTP| OPS[통합 API]
    API -->|공통 이벤트 POST| OPS
    OPS --> DB[(ops DB<br/>inf_telemetry)]
    OPS -->|OTLP 지표| PROM[Prometheus]
    OPS -->|JSON 줄| LOKI[Loki]
    PROM --> AM[Alertmanager] --> OPS
    DB -->|경보 근거| OPS
    DB -->|읽기 API| WEB[와치냥 웹]
```

지키는 것:

- 공통 이벤트 형식 1.0 과 `POST /api/v1/events` 는 그대로다. 보안, 감사 이벤트는 가명 규칙이 붙은 우리 계약이라 OTLP 로 옮기지 않는다.
- 경보 이름과 라벨 `app`, `container`, `pod` 는 그대로다. 리소스 속성 `k8s.container.name` 을 이 라벨로 올린다. 그래서 OPS 의 경보 분류와 롤백 대상 찾기가 바뀌지 않는다.
- Loki 줄은 지금 JSON 로그 모양으로 다시 만든다.

## 고른 이유

- 자동 계측으로 트레이스와 요청 지표가 나온다. 매무새가 숫자를 손으로 세지 않는다.
- 로그에 `trace_id` 가 붙어 예외 로그, 요청 경로, 느린 DB 호출을 한 번에 따라간다.
- DB 에 먼저 쓰므로 Loki, Prometheus 보존 기간과 상관없이 근거가 남는다.
- Prometheus 가 OTLP 를 그대로 받는다. 나중에 Tempo 를 붙여도 매무새 코드는 그대로다.

## 받아들이는 것

- RDS 에 행이 쌓인다. 2026-12-21 측정으로 매무새 요청은 22분에 19건(하루 약 1,200건)이라 지금은 작다. 늘면 통합 API 가 저장할 트레이스를 고른다(오류, 느린 트레이스는 모두, 나머지는 일부). 보관은 30일이다.
- 통합 API 가 protobuf 를 풀고 DB 에 쓰는 코드를 새로 갖는다.
- 옮기는 동안 1분 요약과 OTLP 지표가 함께 있다. 계약의 "옮기는 순서" 대로 하나씩 지운다.
- 매무새는 OTel 로그와 span 에도 stdout 과 같은 마스킹 규칙을 건다(SERVICE #33). 통합 API 가 받은 뒤 같은 규칙으로 한 번 더 거른다. 보안팀이 규칙을 확인하기 전에는 로그를 보내지 않는다.

## 0007 초안

커밋하지 않은 초안(`docs/direct-push-telemetry` 브랜치)은 이 결정으로 채택하지 않는다.
