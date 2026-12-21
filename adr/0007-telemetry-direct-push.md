# 0007 매무새는 로그와 지표도 통합 API 로 보내고, 와치냥은 받은 기록으로만 판단한다

- 상태: 초안
- 날짜: 2026-12-17
- 고치는 결정: [0006](0006-service-events-to-ingest-api.md) 의 4, 6번. 0006 의 1, 2, 3, 5번(보안 이벤트 직접 전송, 저장, 단건 규칙, `open_incident` 제거)은 그대로다

## 배경

0006 은 보안 이벤트와 처리하지 못한 예외, 1분 요약을 통합 API 로 받게 했다. 그래도 두 군데가 매무새 쪽에 남아 있다.

| 무엇 | 0006 | 남는 문제 |
| --- | --- | --- |
| 원본 로그 | Alloy DaemonSet 이 매무새 Pod stdout 을 읽어 Loki 로 보낸다 | 와치냥이 매무새 노드의 파일을 읽는다. 통합 API 가 모르는 로그가 Loki 에 따로 쌓인다 |
| 5xx 비율, 예외 건수 | 통합 API 메모리 카운터 | ops-api 가 재시작하면 0 부터 다시 센다. 받은 숫자가 DB 에 남지 않아 보고서가 다시 계산할 수 없다 |
| Loki 경보 | 쓰지 않는다 | 로그 내용으로 거는 경보를 둘 곳이 없다 |

와치냥은 타겟 서비스의 장애를 탐지하는 서비스다. 타겟이 무엇을 보냈는지, 와치냥이 무엇으로 판단했는지가 한 곳(통합 API 와 ops DB)에 남아야 한다.

## 결정

매무새 api 는 로그, 지표, 보안 이벤트를 모두 통합 API 로 push 한다. 통합 API 는 받은 것을 RDS 에 먼저 저장한다. 지표는 Prometheus 가 통합 API 에서 pull 하고, 로그는 통합 API 가 Alloy 로 push 해 Loki 에 넣는다. 경보는 Prometheus(숫자)와 Loki(로그 내용)가 나눠 건다. 계약은 [contracts/service-telemetry.md](../contracts/service-telemetry.md) 에 둔다.

```mermaid
flowchart LR
    subgraph M[매무새]
      API[api]
    end
    subgraph W[와치냥]
      OPS[통합 API<br/>ops-api]
      DB[(RDS ops DB)]
      AL[Alloy<br/>loki.source.api]
      LOKI[Loki]
      S3[(S3)]
      PROM[Prometheus]
      AM[Alertmanager]
      AI[AI 분석]
      DC[Discord]
    end
    API -->|보안 이벤트: 발생할 때| OPS
    API -->|로그: 10초마다| OPS
    API -->|지표: 1분마다| OPS
    OPS --> DB
    PROM -->|pull /metrics<br/>RDS 누계 테이블을 읽어 낸다| OPS
    OPS -->|저장한 로그 push| AL --> LOKI --> S3
    PROM -->|숫자 규칙| AM
    LOKI -->|ruler 로그 규칙| AM
    AM -->|인프라| OPS --> AI
    AM -->|보안 kind=security| DC
```

| 번호 | 내용 |
| --- | --- |
| 1 | 매무새가 보내는 것은 세 가지다. 보안, 감사 이벤트는 발생할 때 건별로. 로그는 10초마다 모아서. 지표는 1분마다 |
| 2 | 통합 API 는 받은 것을 RDS 에 먼저 저장한다. 저장에 실패하면 매무새에 5xx 를 돌려준다 |
| 3 | 지표는 저장하는 같은 트랜잭션에서 누계 테이블에 더한다. `/metrics` 는 이 누계를 읽어 Counter 로 낸다. 재시작해도 값이 이어진다 |
| 4 | Prometheus 는 ServiceMonitor 로 ops-api `/metrics` 를 직접 수집한다. Alloy 의 `ops_api` 수집은 없앤다(같은 지표가 두 번 들어간다) |
| 5 | 통합 API 는 저장한 로그를 Alloy `loki.source.api` 로 push 한다. 보내면 `shipped_at` 을 적는다. 실패한 것은 백그라운드 작업이 다시 보낸다 |
| 6 | Loki 는 받은 로그를 S3 에 14일 둔다. 로그 내용으로 판단하는 경보는 Loki ruler 가 건다 |
| 7 | 숫자로 판단하는 경보(5xx 비율, 건수 급증)는 Prometheus 가 건다. 같은 경보를 두 곳에 걸지 않는다 |
| 8 | 두 곳의 경보 모두 Alertmanager 를 거친다. 인프라 경보는 통합 API 웹훅을 거쳐 AI 분석으로, 보안 경보(`kind="security"`)는 Discord 로 간다 |
| 9 | 매무새 Pod stdout 을 읽는 Alloy DaemonSet(`alloy-logs`)은 매무새 대상에서 없앤다. 같은 로그가 Loki 에 두 번 쌓이지 않게 한다 |
| 10 | 매무새가 보내지 않으면 경보가 조용해진다. 마지막으로 받은 시각을 지표로 내고, 3분 넘게 끊기면 경보를 낸다 |

매무새가 스스로 보낼 수 없는 것(Pod 상태, OOM, 준비 상태 탐침, Pod 이벤트)은 이 결정의 범위 밖이다. 지금처럼 클러스터 쪽에서 kube-state-metrics, blackbox, `kube-events` 로 본다.

## 이유

- 타겟이 보낸 것과 와치냥이 판단한 근거가 모두 ops DB 에 남는다. Web, 보고서, AI 분석이 같은 기록을 읽는다.
- 와치냥은 매무새 노드의 파일이나 매무새 지표 이름에 기대지 않는다. 계약은 통합 API 의 요청 형식 하나다.
- 지표 누계를 DB 에 두어 ops-api 재시작, 여러 대 구성과 상관없이 값이 맞다. 수집 때 읽는 것은 서비스마다 몇 줄짜리 누계 테이블이라 RDS 부담이 작다.
- Alloy 가 받는 입구가 되면 와치냥을 다른 클러스터로 옮길 때(0002 2단계) 통합 API 의 push 주소만 바뀐다.

## 고르지 않은 안

| 안 | 고르지 않은 이유 |
| --- | --- |
| Alloy 가 통합 API 를 주기적으로 불러 RDS 의 로그를 가져간다 | Alloy 에는 HTTP API 를 불러 로그를 가져오는 범용 소스가 없다. 어디까지 읽었는지 기억하는 코드가 따로 필요하다 |
| 통합 API 가 Loki 에 바로 push 한다 | 동작은 같다. Alloy 를 거치면 라벨 가공과 주소 교체를 Alloy 설정에서 할 수 있다 |
| `/metrics` 가 수집 때마다 원본 표본 테이블을 집계한다 | 보관 기간 정리로 행이 지워지면 누계가 줄어 Prometheus 가 리셋으로 오해한다. 수집마다 큰 테이블을 훑는다 |
| 0006 의 메모리 카운터를 그대로 쓴다 | 재시작하면 0 이 되고, 받은 숫자가 DB 에 남지 않는다 |
| 로그는 RDS 에 두지 않고 Loki 로만 보낸다 | 통합 API 가 받은 기록과 Loki 가 갈린다. Loki 로 보내지 못한 로그를 다시 보낼 근거가 없다 |
| 접근 로그(요청마다 한 줄)도 보낸다 | RDS 가 금방 커진다. 요청 수와 5xx 수는 지표로 충분하다 |

## 결과

- SERVICE: 로그(10초), 지표(1분), 보안 이벤트(발생할 때) 전송 코드. 이슈로 요청한다.
- OPS: `POST /api/v1/ingest/logs`, `POST /api/v1/ingest/metrics`. 테이블 `tel_log`, `tel_metric_sample`, `tel_metric_total`, `tel_event_total`. `/metrics` 를 DB 누계로 바꾼다. Alloy 로 로그 push 와 재전송 작업. 0006 의 `POST /api/v1/ingest/http-summary` 는 `metrics` 로 합친다.
- INFRA: ops-api ServiceMonitor, Alloy `ops_api` 수집 제거, Alloy `loki.source.api`(3500 포트, Service, NetworkPolicy), `alloy-logs` 의 매무새 대상 제거, 경보 규칙(Prometheus, Loki) 교체.
- 이 레포: [contracts/service-ingest.md](../contracts/service-ingest.md) 의 1분 요약, 지표, 경보 절을 새 계약으로 옮긴다. [contracts/log-shipping.md](../contracts/log-shipping.md) 는 Pod 이벤트와 클러스터 지표만 남긴다.

### 받아들이는 위험

- 통합 API 가 멈춘 동안 매무새가 보낸 로그, 지표, 이벤트는 잃는다. 매무새에 재전송 버퍼는 없다.
- 매무새가 죽으면 보낼 것도 없다. 끊김 경보와 Pod 상태 지표 경보가 잡는다.
- 로그가 RDS 를 거쳐 Loki 에 들어가므로 0006 보다 최대 수십 초 늦다.
- RDS 에 로그가 쌓인다. 보관 기간을 짧게 두고 매일 지운다.
