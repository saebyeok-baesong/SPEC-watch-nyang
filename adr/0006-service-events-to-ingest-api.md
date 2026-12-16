# 0006 매무새는 이벤트를 통합 API 로 보내고 와치냥이 판단한다

- 상태: 제안
- 날짜: 2026-12-15

## 배경

지금 매무새 장애와 보안 사건은 두 곳에서 판단한다.

| 무엇 | 지금 판단하는 곳 | 문제 |
| --- | --- | --- |
| 처리하지 못한 예외, 5xx 비율 | Loki 규칙 `MaemusaeUnhandledException`, `MaemusaeHighErrorRate` 가 매무새 원본 로그 줄(`logger=app.error`, `app.access`)을 센다 | 매무새 로그 형식(필드 이름, 로거 이름)이 바뀌면 경보가 오류 없이 빈다. 와치냥이 판단한 기록이 ops DB 에 남지 않는다 |
| 보안 사건 | 매무새 `open_incident` 가 서비스 안에서 사건을 연다 | 감시 대상이 스스로 사건을 판단한다. 와치냥 Web, 보고서는 와치냥 기록만 읽는다 |

OPS #13 은 보안 사건을 와치냥이 연다고 정하고, 매무새 이벤트를 Loki 에서 읽어 오는 중계 경로를 골랐다. Loki 는 줄을 저장하고 조회만 하므로 통합 API 가 Loki 를 주기적으로 읽어야 하고, 읽는 간격만큼 늦고, 놓친 줄을 다시 채우는 코드가 따로 필요하다.

통합 API(ops-api `POST /api/v1/events`)는 이미 공통 이벤트 형식 1.0 을 받아 검사하고 저장한다. 지금은 와치냥 서비스 3개만 받는다.

## 결정

매무새 api 가 통합 API 를 직접 호출해 이벤트와 1분 요약을 보낸다. 와치냥은 이 호출로 받은 것만으로 장애와 보안 사건을 판단한다. 와치냥이 매무새 쪽에서 판단 재료를 가져오는 수집기는 없다. 계약은 [contracts/service-ingest.md](../contracts/service-ingest.md) 에 둔다.

```mermaid
flowchart LR
    subgraph M[매무새]
      API[api]
      AL[Alloy]
    end
    subgraph W[와치냥]
      OPS[통합 API<br/>ops-api]
      DB[(ops DB<br/>sec_event, inf_service_event)]
      PROM[Prometheus]
      LOKI[Loki]
      AM[Alertmanager]
    end
    API -->|이벤트, 1분 요약 POST| OPS
    OPS --> DB
    OPS -->|/metrics 카운터| PROM
    PROM --> AM --> OPS
    API -.->|보조: stdout 원본 로그<br/>판단에 쓰지 않음| AL -->|push| LOKI
    OPS -->|장애 근거 조회| LOKI
```

1. 매무새 api 는 보안, 감사 이벤트와 처리하지 못한 예외(`app.exception.unhandled`)를 건별로, 요청 수와 5xx 수를 1분 요약으로 통합 API 에 보낸다. Loki 중계나 보충은 없다.
2. 통합 API 는 받은 이벤트를 category 에 따라 `sec_event`(보안), `inf_service_event`(인프라)에 저장하고, 저장하면서 카운터를 올린다.
3. 한 이벤트로 판단되는 보안 규칙(A-01, A-03, W-01)은 통합 API 가 받는 순간 사건을 연다(OPS #23). 건수로 판단하는 규칙은 통합 API 카운터를 Prometheus 규칙이 본다.
4. `MaemusaeUnhandledException`, `MaemusaeHighErrorRate` 는 이름을 그대로 두고 Loki 규칙에서 통합 API 지표를 보는 Prometheus 규칙으로 바꾼다. 옛 규칙은 함께 두지 않고 바로 바꾼다.
5. 매무새 `open_incident` 는 없앤다. SERVICE 에는 이슈로 요청한다.
6. Alloy 는 판단 경로가 아니다. 매무새 api 가 stdout 에 쓰는 원본 로그를 Loki 에 보관해 두는 보조 경로로만 남는다. 경보 규칙은 이 로그를 읽지 않는다. 사람이 검색하거나, 장애가 열린 뒤 OPS 가 근거(스택트레이스 `exc_info`)를 찾아볼 때만 쓴다. 스택트레이스는 이벤트에 넣지 않는다.
7. Pod 상태, OOM, 준비 상태 경보(`MaemusaeApiNotReady`, `KubePodCrashLooping`, `KubePodOOMKilled`, `MaemusaeNoAvailableReplicas`, `MaemusaeMemoryNearLimit`)는 지금처럼 지표로 본다.

OPS #13 과 비교하면 경로만 바뀐다. Loki 중계 대신 직접 호출이다. 보안 사건을 와치냥이 연다는 #13 의 결정은 그대로다.

## 이유

- 판단하는 쪽이 자기 기록으로 판단한다. 경보가 난 근거 이벤트가 ops DB 에 남아 와치냥 Web, 보고서가 같은 기록을 읽는다.
- 매무새 로그 형식이 아니라 공통 이벤트 형식 1.0 이 계약이 된다. 스키마가 이미 있고 통합 API 가 받을 때 검사하므로, 형식이 틀리면 조용히 비지 않고 거절 지표(`ingest_rejected_total`)에 잡힌다.
- 통합 API 는 저장하는 순간 건수를 안다. 카운터를 `/metrics` 로 내면 Prometheus 가 RDS 를 읽지 않고도 판단한다.
- Loki 를 주기적으로 읽는 코드, 놓친 줄을 다시 채우는 코드가 필요 없다.

### adr 0002 에서 고르지 않았던 안을 고른 이유

[0002](0002-observability-separation.md) 는 "매무새가 와치냥 API 로 로그를 POST 한다"를 두 가지 이유로 고르지 않았다. 이번 결정은 이벤트에 한해 이 안을 고른다.

| 0002 의 이유 | 이번 판단 |
| --- | --- |
| 포크인 SERVICE 코드를 고쳐야 한다 | 받아들인다. 보안 이벤트는 이미 SERVICE `record_event` 가 공통 형식으로 만들고 있어, 보내는 코드 한 곳과 예외 처리기, 1분 집계만 더한다. 로그 형식 자체는 바꾸지 않는다 |
| 와치냥이 내려가 있으면 로그를 잃는다 | 판단에 쓰는 이벤트와 1분 요약은 그동안 잃는다. 받아들인다(아래 결과). 근거용 원본 로그는 보조 경로(Alloy → Loki)가 다시 보내 남는다 |

경보 중 매무새가 살아 있어야 나는 것은 이벤트 경로로 옮기지 않는다. Pod 상태, 준비 상태 탐침은 지표로 남겨 매무새가 죽어 이벤트가 멈춘 것을 잡는다.

## 고르지 않은 안

| 안 | 고르지 않은 이유 |
| --- | --- |
| Loki 중계(OPS #13 처음 안): 통합 API 가 Loki 에서 매무새 이벤트 줄을 읽는다 | 읽는 간격만큼 늦다. 놓친 줄을 다시 채우는 코드가 필요하다. 줄 형식이 바뀌면 중계가 조용히 빈다 |
| 직접 호출과 Loki 보충을 함께 | 두 경로가 같은 이벤트를 넣어 중복 제거가 필요하고, 어느 쪽이 기준인지 흐려진다 |
| Alloy 가 이벤트를 통합 API 로 보낸다 | 재전송 버퍼는 생기지만, Alloy 가 로그 줄에서 이벤트를 골라 공통 형식으로 바꾸는 파이프라인이 필요하다. 형식이 틀려도 보내는 쪽에서 알 수 없다 |
| Loki 규칙을 그대로 두고 보안만 옮긴다 | 인프라 경보가 계속 매무새 로그 형식에 기댄다. 와치냥 기록과 경보 근거가 갈린다 |
| Prometheus 가 ops DB 를 읽는다(SQL exporter) | 수집할 때마다 작은 RDS 에 집계 쿼리가 돈다. 통합 API 가 이미 건수를 안다 |
| 매무새 `/metrics` 의 `http_requests_total` 로 5xx 비율을 본다 | 매무새 지표 이름과 라벨에 기댄다. 1분 요약은 와치냥이 받는 숫자라 같은 입구와 같은 인증으로 다룬다 |

## 결과

- SERVICE: 통합 API 로 보내는 코드, 처리하지 못한 예외를 이벤트로 바꾸는 처리기, 1분 요약 집계를 더한다. `open_incident` 를 없앤다. 이슈로 요청한다.
- OPS: `Caller` 에 `maemusae` 를 더하고 `POST /api/v1/events` 가 매무새 토큰을 받는다. `POST /api/v1/ingest/http-summary` 를 새로 만든다. `sec_event`, `inf_service_event` 테이블, 지표 4개를 더한다.
- INFRA: 매무새 토큰(Secrets Manager `watchnyang/maemusae-ingest-token`), ops-api NetworkPolicy 에 매무새 api Pod 허용, 경보 규칙 교체.
- 이 레포: [contracts/log-shipping.md](../contracts/log-shipping.md) 의 Loki 규칙 설명을 고친다. 원본 로그는 근거와 검색용으로 그대로 보낸다.

### 받아들인 위험

- 통합 API 가 멈춘 동안 매무새 이벤트는 잃는다. 재전송 버퍼는 없다.
- 매무새가 전송 코드를 배포하기 전까지 예외 급증, 5xx 비율 경보가 비어 있다. 옛 Loki 규칙을 함께 두지 않고 바로 바꾸기 때문이다.
- 매무새가 죽으면 이벤트도 멈춘다. 이때는 Pod 상태, 준비 상태 지표 경보가 잡는다.
