# 0002 매무새와 와치냥 분리, Alloy 로 로그와 지표 보내기

- 상태: 제안
- 날짜: 2026-12-04
- 바뀐 부분: 매무새 이벤트와 예외, 5xx 비율 경보는 [0006](0006-service-events-to-ingest-api.md) 이 바꿨다. 판단에 쓰는 이벤트와 1분 요약은 매무새 api 가 통합 API 를 직접 호출해 보낸다. 이 문서의 Alloy 로그 경로는 판단에 쓰지 않는 보조 경로(보관, 검색, 장애 근거)로만 남는다. Pod 상태와 준비 상태 지표는 이 문서대로다

## 배경

매무새(SERVICE api, web)와 와치냥(OPS 장애 대응 봇과 관측 스택 Loki, Prometheus, Alertmanager)이 같은 클러스터, 같은 노드에 있다. 매무새 노드가 죽으면 그 장애를 알릴 봇도 함께 죽을 수 있다. 와치냥은 매무새를 감시하고 롤백하는 쪽이라 매무새 장애가 번지지 않아야 한다.

와치냥이 매무새에 기대는 곳은 다음과 같다.

| 기대는 곳 | 지금 | 분리할 때 문제 |
| --- | --- | --- |
| 감지 | Loki ruler 와 Prometheus 가 들어오는 로그와 지표를 평가해 Alertmanager 로 보낸다 | 로그와 지표가 늦게 들어오면 감지도 늦다 |
| 장애 근거 | OPS 가 경보를 받은 뒤 Loki 에 경보 시각 5분 전부터를 `query_range` 로 묻는다 | Loki 가 조회할 수 있는 형태로 들어와야 한다 |
| Pod 이벤트 | OPS api 가 `maemusae` namespace 의 `events` 를 Kubernetes API 로 읽는다 | 클러스터를 나누면 다른 클러스터의 API 권한이 필요하다 |
| 롤백 | INFRA `images.yaml` 을 고치는 PR | 이미 클러스터와 상관없다 |

## 결정

매무새 쪽에는 수집기 Alloy 만 둔다. Alloy 가 로그, 지표, Pod 이벤트를 와치냥으로 push 한다. 매무새 코드는 바꾸지 않는다. 두 시스템이 지킬 약속은 [contracts/log-shipping.md](../contracts/log-shipping.md) 에 둔다.

```mermaid
flowchart LR
    subgraph M[매무새]
      APP[api, web<br/>stdout/stderr JSON 로그] --> AL[Alloy]
      EV[Pod 이벤트] --> AL
      MET[api /metrics<br/>kube-state-metrics<br/>/health/ready 탐침] --> AL
    end
    subgraph W[와치냥]
      LOKI[Loki] -->|ruler| AM[Alertmanager]
      PROM[Prometheus] --> AM
      AM --> OPS[OPS]
      OPS -->|근거 조회| LOKI
      LOKI --> S3[(S3 와치냥 전용 버킷)]
    end
    AL -->|Loki push API| LOKI
    AL -->|remote_write| PROM
    OPS -->|롤백 PR| INFRA[(INFRA images.yaml)]
```

| 보내는 것 | 매무새 쪽 | 와치냥 쪽 |
| --- | --- | --- |
| 앱 로그 | Alloy DaemonSet 이 노드의 컨테이너 로그 파일을 읽는다 | Loki push API |
| 지표 | Alloy 가 api `/metrics` 와 kube-state-metrics 를 수집한다 | Prometheus remote write 수신 |
| 준비 상태 | Alloy 내장 blackbox 가 api `/health/ready` 를 탐침한다 | Prometheus |
| Pod 이벤트 | Alloy 한 개짜리 Deployment 가 `maemusae` namespace 이벤트를 읽는다 | Loki |

- 로그 파일은 노드마다 읽어야 해서 DaemonSet 으로 둔다. 이벤트와 지표는 여러 개가 수집하면 겹쳐서 한 개짜리 Deployment 로 둔다.
- 와치냥이 잠깐 내려가면 Alloy 가 다시 보낸다. 클러스터를 매일 내릴 때 아직 보내지 못한 데이터는 함께 사라진다.
- S3 는 Loki 의 장기 보관소로만 쓴다. Loki 저장소는 매무새 데이터(`mms/`)와 섞인 `maemusae-private` 버킷에서 와치냥 전용 버킷으로 옮긴다.

## 단계

| 단계 | 내용 |
| --- | --- |
| 1 | 클러스터는 하나로 둔다. Alloy 를 설치해 로그와 지표가 Alloy 를 거쳐 들어오게 한다. `incident`, `monitoring` namespace 를 platform 노드로 옮기고 NetworkPolicy 로 막는다. Loki 저장소를 와치냥 전용 버킷으로 나눈다 |
| 2 | 와치냥을 별도 클러스터로 옮긴다. Alloy 가 보내는 주소만 내부 NLB 로 바꾼다 |

1단계부터 Alloy 를 거치게 해서 2단계에서 바뀌는 것이 주소 하나뿐이게 한다.

## 고르지 않은 안

| 안 | 고르지 않은 이유 |
| --- | --- |
| 수집기가 S3 에 바로 올린다 | Loki 는 자기가 만든 청크만 읽어서 S3 의 로그 원본을 조회하지 못한다. 몇 분 단위로 묶여 올라가 감지가 늦다 |
| 매무새가 와치냥 API 로 로그를 POST 한다 | 포크인 SERVICE 코드를 고쳐야 한다(adr 0001). 와치냥이 내려가 있으면 로그를 잃는다 |
| 매무새가 쌓아 둔 CloudWatch 나 S3 를 읽는다 | 앱 로그는 Loki 로만 가고 CloudWatch 에는 없다 |
| 로그는 Fluent Bit, 지표는 따로 | 수집기가 둘이 된다. Alloy 는 로그, 지표, 이벤트를 한 설정으로 다룬다 |

## 결과

- SERVICE: 코드 변경 없음. 로그 형식, `/metrics`, `/health/ready` 가 계약이 된다.
- OPS: Pod 이벤트를 Kubernetes API 대신 Loki 에서 읽게 바꾼다(`app/sources/kube.py`). `docs/alerting.md` 의 "api 는 Prometheus 지표를 내보내지 않는다"를 고친다. api 는 `/metrics` 를 낸다.
- INFRA: Alloy 두 개, Loki push 수신과 인증, Prometheus remote write 수신, 와치냥 전용 버킷과 Loki 역할 정책.
- 와치냥이 통째로 내려가면 매무새 경보도 멈춘다. RDS 경보에서 SNS, Lambda 를 거쳐 Discord 로 가는 경로는 클러스터 밖에 있어 그대로 남긴다.
