# 1. AI 서비스 통합 관측 대시보드

문서 버전 v1.6 · 2026-12-28

## 1. 대시보드 개요

| &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;항&#8288;목&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; | 내용 |
| --- | --- |
| 프로젝트명 | 와치냥(WatchNyang) |
| 팀명 | 새벽배송 |
| 관측 대상 | SERVICE(매무새 web·api), OPS(통합 API, worker, approvals, Redis, 가드레일 Pod), 와치냥 웹 시연 환경(Pod 로그·상태), EKS 노드그룹(app·ops·platform), RDS(`maemusae-service`·`watchnyang-ops`), Prometheus 볼륨 |
| 활용 도구 | Prometheus, Alertmanager, Grafana(kube-prometheus-stack), Loki(보조 로그 저장소), Alloy(수집기, `/health/ready` 탐침 포함), kube-state-metrics, node-exporter, OpenTelemetry SDK(매무새 api의 트레이스·지표), 와치냥 통합 API(`ops-api`: OTLP(로그·지표·트레이스를 보내는 표준 방식) 수신, 이벤트·1분 요약 집계), CloudWatch(RDS 경보, ALB·WAF 지표, 클러스터 밖 점검, Alertmanager 생존 신호). 2026-12-25 00:30에 확인한 값: Argo CD 앱 13개 모두 Synced·Healthy, `monitoring` 네임스페이스의 Pod 14개 모두 Running, Prometheus 수집 대상 22개 모두 UP |
| 대시보드 링크 | 외부에 열린 주소는 없다. 클러스터가 떠 있을 때 `eks.sh connect grafana`로 포트포워딩해 `http://localhost:13000`에 관리자 계정으로 접속한다. 시험 기간에는 2026-12-29 00:00까지 계속 가동하고, 그 뒤에는 평일 13:40~17:30에만 운영한다. 제공 대시보드: 직접 만든 5개("감시 대상 상태", "와치냥 파이프라인", "보안", "공통 기반 (AWS)", "OTLP 이전 비교 (임시)")와 kube-prometheus-stack 기본 대시보드 |

### 데이터 수집 경로

| 데이터 | 경로 | 쓰는 곳 |
| --- | --- | --- |
| 처리하지 못한 예외, 1분 요약(요청 수·5xx 수) | 매무새 api → 통합 API → 통합 API 지표 → Alloy → Prometheus | 5xx·예외·수신 끊김 알림 |
| 매무새 api 지표(OTLP, 15초마다) | OTel SDK → 통합 API → ops DB에 먼저 저장 → Prometheus OTLP 수신기 | 요청 수, 상태 코드, 지연 시간 분석 |
| 매무새 api 트레이스·로그(OTLP, 접근 로그는 제외) | OTel SDK → 통합 API → 가드레일이 민감 정보를 가림 → ops DB(30일 보관) | 장애 구간의 실패·느린 요청, 요청 한 건의 흐름, 하루 경로별 요약. 통합 API의 읽기 주소로 조회하며 Grafana에는 아직 표시하지 않는다 |
| 컨테이너 표준 출력 로그, Pod 이벤트 | Alloy → Loki(S3, 14일 보관) | 장애 근거 조회 |
| 준비 상태 탐침, Pod·Deployment 상태 | Alloy, kube-state-metrics → Prometheus | 준비 실패, Pod 0개, OOM 알림 |
| RDS, ALB, WAF 상태와 클러스터 밖 점검 | CloudWatch → Grafana | DB 포화, 입구 오류, 전체 장애 확인 |
| 클러스터 밖 시스템의 이벤트·1분 요약 | 외부 → ALB(등록한 IP만) → 통합 API | 외부 대상의 예외·5xx 알림 |

로그와 트레이스는 통합 API의 마스킹 규칙과 보안팀 가드레일을 차례로 거친 뒤 저장한다. 가드레일이 멈추면 가리지 않은 채 저장하지 않고 거절한다. 지표는 이 단계를 거치지 않아 가드레일이 멈춰도 5xx 판단은 계속된다.

## 2. 주요 관측 지표

| &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;관&#8288;측&#8288;&nbsp;&#8288;영&#8288;역&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; | 주요 지표 | 확인 목적 |
| --- | --- | --- |
| 서비스 상태 | api 5xx 비율, 처리하지 못한 예외(5분 창), 1분 요약 수신 시각, 준비 상태 탐침, 준비된 Pod 수, api 요청 수와 지연 시간 p95(요청 100건 중 95건이 이 시간 안에 끝남), 동시 요청 수, ALB 요청 수·응답 시간·5xx | 서비스 요청 처리 및 오류 발생 여부 확인. 사용자 에러·지연과 DB 연결 장애를 구분한다. 매무새가 멈춰 아무것도 보내지 못하는 경우도 찾는다 |
| 자원 사용량 | Pod 메모리(limit 대비), Pod 재시작·OOMKilled, 노드 CPU·메모리·디스크, RDS CPU·연결 수·남은 저장 공간. 보는 곳: RDS는 "공통 기반 (AWS)", 매무새 Pod 준비·재시작과 DB 연결은 "감시 대상 상태", Pod 메모리는 기본 대시보드 "Kubernetes / Compute Resources / Pod", 노드 CPU·메모리·디스크는 "Node Exporter / Nodes" | 서버 자원 상태 및 자원 부족 여부 확인. 상태를 가진 계층의 포화를 확인한다 |
| AI 서비스 | 장애 분석 처리 시간(p50, p95, 가장 오래 걸린 장애, 분석 완료 장애 수), 분석 대기·진행 큐, 분석 실패로 따로 둔 장애(DLQ, 처리에 실패한 작업을 따로 모아 둔 큐), 가드레일 판정(허용·차단), 장애당 LLM 비용(상한 0.5달러). LLM 비용은 Grafana 패널이 아니라 장애 조회 API에서 본다 | AI 장애 분석 단계의 상태 및 성능 확인 |
| 장애·알림 | 알림 17종(아래 "알림 17종" 표). 그 밖에 스택 기본 규칙(CrashLooping, NodeNotReady, TargetDown 등)과 CloudWatch 알람(RDS, 클러스터 밖 점검, Alertmanager 생존 신호) | 이상 상황 발생 및 탐지 여부 확인. Discord로 보내는 알림은 모두 통합 API의 `inf_alert`에도 이력으로 남는다(2026-12-24부터). 감시 체계 자체가 살아 있는지 확인한다(Alertmanager 생존 신호가 끊기면 CloudWatch가 알린다) |

**알림 17종**

| &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;구&#8288;분&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; | 알림 |
| --- | --- |
| 매무새 7종 | 5xx 비율(MaemusaeHighErrorRate), 처리하지 못한 예외(MaemusaeUnhandledException), 1분 요약 수신 끊김(MaemusaeSummaryMissing), 준비 상태 실패(MaemusaeApiNotReady), 준비된 Pod 0(MaemusaeNoAvailableReplicas), 메모리 한도 근접(MaemusaeMemoryNearLimit), OOMKilled(KubePodOOMKilled) |
| 보안 2종 | 열린 P1·P2 사건(SecurityIncidentOpen), 로그인 실패 급증(SecurityLoginFailureSurge) |
| 외부 2종 | 예외(ExternalUnhandledException), 5xx 비율(ExternalHighErrorRate) |
| 와치냥 6종 | 통합 API 중단(OpsApiDown), Redis 중단(OpsRedisDown), Loki 읽기 지연(OpsLokiSweepStale), 이벤트 거부(OpsEventRejected), 가드레일 응답 없음(OpsGuardrailUnavailable), 실패 큐(OpsDeadLetters) |

### 알림 기준 (어떤 값이 얼마나 이어지면 울리나)

규칙 원본은 INFRA 저장소의 [alert-rules.yaml](https://github.com/saebyeok-baesong/INFRA-watch-nyang/blob/main/gitops/monitoring/alert-rules.yaml)이다. 아래는 2026-12-27의 `main` 기준이다. "바로"는 조건을 만족하면 기다리지 않고 울린다는 뜻이다. 등급은 critical이 긴급, warning이 주의이다.

| 알림 | 울리는 값 | 이어지는 시간 | 등급 |
| --- | --- | --- | --- |
| MaemusaeUnhandledException | 매무새 api의 처리하지 못한 예외가 최근 5분에 0건 초과 | 바로 | critical |
| MaemusaeHighErrorRate | 매무새 api의 5xx 비율이 최근 5분에 5% 초과 | 2분 | warning |
| MaemusaeSummaryMissing | 마지막 1분 요약을 받은 뒤 300초 초과 | 바로 | warning |
| MaemusaeApiNotReady | 준비 상태 확인(`/health/ready`) 실패 | 15초 (회복 뒤 5분 동안 유지) | critical |
| MaemusaeNoAvailableReplicas | 매무새 Deployment에 준비된 Pod가 0개 | 1분 | critical |
| MaemusaeMemoryNearLimit | 컨테이너 메모리가 한도의 90% 초과 | 10분 | warning |
| KubePodOOMKilled | 최근 10분 안에 재시작했고 마지막 종료 이유가 메모리 초과(OOMKilled) | 바로 | warning |
| SecurityIncidentOpen | 닫히지 않은 P1·P2 보안 사건이 0건 초과 | 바로 | critical |
| SecurityLoginFailureSurge | 로그인 실패가 최근 5분에 50건 초과 | 바로 | warning |
| ExternalUnhandledException | 외부 시스템의 처리하지 못한 예외가 최근 5분에 0건 초과 | 바로 | critical |
| ExternalHighErrorRate | 외부 시스템의 5xx 비율이 최근 5분에 5% 초과 | 2분 | warning |
| OpsApiDown | 통합 API의 지표 수집 실패 또는 지표 없음 | 5분 | critical |
| OpsRedisDown | 통합 API가 Redis에 연결하지 못함 | 1분 | critical |
| OpsLokiSweepStale | worker가 Loki를 끝까지 읽은 지 300초 초과 또는 기록 없음 | 5분 | warning |
| OpsEventRejected | 형식이 틀려 거부한 이벤트가 최근 10분에 0건 초과 | 바로 | warning |
| OpsGuardrailUnavailable | 가드레일 호출 실패가 최근 5분에 5번 초과 | 1분 | warning |
| OpsDeadLetters | AI 분석에 실패해 따로 둔 장애가 0건 초과 | 5분 | warning |

### 최근 관측값 (2026-12-25 00:30 기준)

| 항목 | 값 |
| --- | --- |
| 노드 메모리 사용률 | app 32%, ops 52%, platform 44% |
| 노드 디스크 사용률 | app 57%, ops 79%, platform 47% |
| api Pod | CPU 최대 0.004코어, 메모리 133MiB(한도 1GiB의 13%). 12-24 하루 기준 |
| 준비 상태 탐침 | 12-22부터 12-24까지 성공률 100% |
| `watchnyang-ops` 남은 저장 공간 | 12-25 기준 17.4GB. 12-24까지 하루 0.15~0.18GB, 시험이 많았던 12-25에는 약 0.3GB 줄었다. 나흘 평균(하루 약 0.19GB)이면 30일 보관분은 약 6GB, 12-25 속도면 약 9GB이다 |
| 분석 대기 큐, 실패 큐 | 둘 다 0건 |
| 발생 중인 알림 | SecurityIncidentOpen 2건. 보안 시나리오 도구가 외부 서비스 이름으로 만든 P1·P2 사건이 아직 열려 있다 |

**관측 도구 Pod 상태** (`kubectl get pods -n monitoring`, 2026-12-26 00:26)

```
NAME                                                        READY   STATUS    RESTARTS   AGE
alertmanager-kube-prometheus-stack-alertmanager-0           2/2     Running   0          3d10h
alloy-67cb47dd88-h7dzv                                      2/2     Running   0          4d15h
alloy-logs-8j86m                                            2/2     Running   0          4d15h
alloy-logs-nrvn4                                            2/2     Running   0          4d15h
alloy-logs-vfjsc                                            2/2     Running   0          4d15h
kube-prometheus-stack-grafana-5b86d7bfc6-s8gnd              3/3     Running   0          4d14h
kube-prometheus-stack-kube-state-metrics-757dd85dcb-m4mxs   1/1     Running   0          4d14h
kube-prometheus-stack-operator-77755d748b-v4r87             1/1     Running   0          4d14h
kube-prometheus-stack-prometheus-node-exporter-6lwhf        1/1     Running   0          4d14h
kube-prometheus-stack-prometheus-node-exporter-ljfcw        1/1     Running   0          4d14h
kube-prometheus-stack-prometheus-node-exporter-pb4r7        1/1     Running   0          4d14h
loki-0                                                      1/1     Running   0          4d15h
loki-gateway-57d58d4c46-js6nf                               1/1     Running   0          4d15h
prometheus-kube-prometheus-stack-prometheus-0               2/2     Running   0          4d9h
```

14개가 모두 Running이고 재시작은 0번이다.

## 3. 대시보드 화면

**감시 대상 상태** (촬영 2026-12-26, 표시 구간 12-25 12:45~13:15)

![감시 대상 상태 전체 화면](assets/20261225-targets.png)

12:51 무렵의 요청 증가는 api Pod 강제 종료 시험, 13:03 무렵의 5xx 증가는 오류율 알림 시험이다. 강제 종료 때 ALB가 낸 5xx는 이 화면에 나타나지 않는다. "대상별 이벤트 수"는 구간 안에서 처음 생긴 이벤트를 0으로 표시하므로, 0이라고 해서 이벤트가 없었던 것은 아니다.

**와치냥 파이프라인** (촬영 2026-12-26, 표시 구간 12-25 12:45~13:15)

![와치냥 파이프라인 전체 화면](assets/20261225-ops.png)

13:07에 접수한 장애 `INF-20261225-001`의 처리 시간이 38초로 표시된다. 맨 아래 "의존성" 줄은 일부만 보인다.

**공통 기반 (AWS)** (촬영 2026-12-26, 표시 구간 12-25 12:45~13:15)

![공통 기반 AWS 화면](assets/20261225-aws.png)

### 주요 패널 설명

| 대시보드 | 패널 | 관측 내용 |
| --- | --- | --- |
| 감시 대상 상태 | 요청 수/초, 5xx 비율, p95 지연, 동시 요청 | 매무새 api의 요청량과 오류, 느려지는 시점을 확인한다. 5xx 비율에는 기준선 5%를 표시한다 |
| 감시 대상 상태 | DB 연결, 파드 준비 안 됨, 파드 재시작, 발생 중 경보 | 오류의 원인이 DB인지 Pod인지 좁힌다 |
| 와치냥 파이프라인 | 처리 시간 p50·p95·추이, 가장 오래 걸린 장애, 분석 완료 장애 수, 장애별 처리 시간 | 감지에서 분석 완료까지 걸린 시간을 확인한다 |
| 와치냥 파이프라인 | 받은·거부한 이벤트, 받은·넘긴 텔레메트리, 1분 요약 마지막 수신 뒤 경과 | 수집이 끊기거나 데이터가 버려지는지 확인한다. 1분 요약은 5분을 기준선으로 본다 |
| 와치냥 파이프라인 | 큐, dead letter, 의존성, 통합 API 수집 | 와치냥 자신이 정상인지 확인한다 |
| 보안 | 보안 이벤트, 열린 사건, 로그인 실패 추이, 가드레일 판정, kube-bench 결과 | 보안 이상과 설정 점검 결과를 확인한다. 로그인 실패는 5분 50건이 기준선이다 |
| Kubernetes / Compute Resources / Pod (기본 제공) | CPU Usage, Memory Usage | Pod의 CPU와 메모리를 예약한 양(requests), 한도(limits)와 비교한다 |
| Node Exporter / Nodes (기본 제공) | CPU Usage, Load Average, Memory Usage | 노드의 CPU와 메모리에 여유가 있는지 확인한다 |
| 공통 기반 (AWS) | RDS CPU·연결 수·남은 저장 공간 | DB 포화를 확인한다. 기준선은 CPU 80%, 연결 70, 남은 공간 2GiB이다 |
| 공통 기반 (AWS) | ALB 요청 수·응답 시간·5xx, WAF 허용·기록·차단, 클러스터 밖 점검 | 입구 문제와 앱 문제를 구분한다. ALB 자체 5xx는 연결할 Pod가 없을 때, 대상 5xx는 앱이 오류를 낼 때 는다 |

클러스터가 꺼진 시간에는 데이터가 없다. 이 구간은 값 0이 아니라 "데이터 없음"으로 읽는다.

### 패널 쿼리 (그래프가 무엇을 센 값인가)

주요 패널의 쿼리이다. 전체 쿼리는 INFRA 저장소의 대시보드 파일([감시 대상 상태](https://github.com/saebyeok-baesong/INFRA-watch-nyang/blob/main/gitops/monitoring/dashboard-targets.yaml), [와치냥 파이프라인](https://github.com/saebyeok-baesong/INFRA-watch-nyang/blob/main/gitops/monitoring/dashboard-ops.yaml), [보안](https://github.com/saebyeok-baesong/INFRA-watch-nyang/blob/main/gitops/monitoring/dashboard-security.yaml), [공통 기반 (AWS)](https://github.com/saebyeok-baesong/INFRA-watch-nyang/blob/main/gitops/monitoring/dashboard-aws.yaml))에 있다. `[5m]`은 최근 5분, `$__range`는 화면에서 고른 기간, `$service`는 화면에서 고른 대상이다.

**감시 대상 상태** (매무새 api가 OTLP로 보낸 지표)

| &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;패&#8288;널&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;무&#8288;엇&#8288;을&#8288;&nbsp;&#8288;센&#8288;&nbsp;&#8288;값&#8288;인&#8288;가&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; | 쿼리 |
| --- | --- | --- |
| 요청 수/초 | 최근 5분 평균으로 1초에 끝난 요청 수. 주소별로 나눔 | `sum by (http_route) (rate(http_server_request_duration_seconds_count{job="maemusae-api"}[5m]))` |
| 5xx 비율 | 최근 5분 요청 중 응답 코드가 500번대인 비율 | `(sum(rate(http_server_request_duration_seconds_count{job="maemusae-api", http_response_status_code=~"5.."}[5m])) or vector(0)) / sum(rate(http_server_request_duration_seconds_count{job="maemusae-api"}[5m]))` |
| p95 지연 | 최근 5분 요청 100건 중 95건이 이 시간 안에 끝남 | `histogram_quantile(0.95, sum by (le) (rate(http_server_request_duration_seconds_bucket{job="maemusae-api"}[5m])))` |
| 동시 요청 | 지금 처리하고 있는 요청 수 | `sum(http_server_active_requests{job="maemusae-api"})` |
| DB 연결 | api의 DB 연결 수. 상태별로 나눔 | `sum by (db_client_connection_state) (db_client_connection_count{job="maemusae-api"})` |
| 매무새 파드 재시작 | 고른 기간의 컨테이너 재시작 횟수. Pod별로 나눔 | `sum by (pod) (increase(kube_pod_container_status_restarts_total{namespace="maemusae"}[$__range])) > 0` |

**와치냥 파이프라인** (통합 API의 지표와 worker 로그)

| &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;패&#8288;널&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;무&#8288;엇&#8288;을&#8288;&nbsp;&#8288;센&#8288;&nbsp;&#8288;값&#8288;인&#8288;가&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; | 쿼리 |
| --- | --- | --- |
| 1분 요약 마지막 수신 뒤 경과 | 매무새의 1분 요약을 마지막으로 받은 뒤 지난 초 | `time() - max by (service) (service_http_summary_received_timestamp_seconds{job="ops-api"})` |
| 받은 이벤트 | 최근 1시간에 통합 API가 받은 이벤트 수 | `sum by (service) (increase(ingest_events_total{job="ops-api"}[1h]))` |
| 거부한 이벤트 | 최근 1시간에 거부한 이벤트 수. 이유별로 나눔 | `sum by (service, reason) (increase(ingest_rejected_total{job="ops-api"}[1h]))` |
| 큐 (대기) | AI 분석을 기다리는 장애 수 | `sum(ops_queue_waiting{job="ops-api"})` |
| dead letter | AI 분석에 실패해 따로 둔 장애 수 | `sum(ops_queue_dead_letters{job="ops-api"})` |

"처리 시간 p95"는 지표가 아니라 worker 로그로 계산한다. 분석이 끝난 장애마다 남는 `inf.incident.closed` 로그에서 걸린 시간(초)을 꺼내, 고른 기간의 95번째 백분위 값을 구한다.

```logql
quantile_over_time(0.95, {namespace="watchnyang"} |= `inf.incident.closed`
  | json event_name, incident_id, elapsed="infra.elapsed_sec"
  | event_name=`inf.incident.closed` | unwrap elapsed | __error__=`` [$__range]) by ()
```

**보안**

| &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;패&#8288;널&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;무&#8288;엇&#8288;을&#8288;&nbsp;&#8288;센&#8288;&nbsp;&#8288;값&#8288;인&#8288;가&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; | 쿼리 |
| --- | --- | --- |
| 심각도별 열린 보안 사건 | 아직 닫지 않은 보안 사건 수 | `sum by (service, severity) (security_incidents_open{job="ops-api", service=~"$service"})` |
| 로그인 실패 추이 | 최근 5분의 로그인 실패 수 | `sum by (service) (increase(ingest_events_total{job="ops-api", service=~"$service", event_name="auth.login_failed"}[5m]))` |

**공통 기반 (AWS)** (CloudWatch 지표라 쿼리 대신 지표 이름과 계산 방법을 적는다)

| &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;패&#8288;널&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;무&#8288;엇&#8288;을&#8288;&nbsp;&#8288;센&#8288;&nbsp;&#8288;값&#8288;인&#8288;가&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; | CloudWatch 지표 |
| --- | --- | --- |
| RDS CPU | DB 서버의 평균 CPU 사용률 | `AWS/RDS` `CPUUtilization` 평균 |
| RDS 연결 수 | DB에 연결된 수의 평균 | `AWS/RDS` `DatabaseConnections` 평균 |
| ALB 요청 수 | 입구 ALB가 받은 요청의 합 | `AWS/ApplicationELB` `RequestCount` 합계 |
| ALB 자체 5xx | 앱에 닿지 못해 ALB가 직접 낸 5xx의 합 | `AWS/ApplicationELB` `HTTPCode_ELB_5XX_Count` 합계 |
| ALB 대상 5xx | 앱이 낸 5xx의 합 | `AWS/ApplicationELB` `HTTPCode_Target_5XX_Count` 합계 |
| WAF 차단 | WAF가 막은 요청의 합. 전체와 규칙 2개를 따로 보여 준다 | `AWS/WAFV2` `BlockedRequests` 합계 |

**확대 화면** (촬영 2026-12-26, 표시 구간 12-25 12:45~13:15)

5xx 비율. 붉은 선이 알림 기준 5%이다.

![5xx 비율 확대](assets/20261225-5xx-ratio.png)

이 패널은 OTLP 지표로 계산하고 알림은 1분 요약으로 계산해 값이 다르다. 알림이 울린 13:06 무렵 패널은 약 81%, 알림 쪽 계산은 약 57%였다.

장애 처리 시간.

![장애 처리 시간 확대](assets/20261225-ops-time.png)

ALB 5xx. 왼쪽 점은 Pod 강제 종료 때 ALB가 낸 31건, 오른쪽은 오류율 시험에서 앱이 낸 31건(8건과 23건)이다.

![ALB 5xx 확대](assets/20261225-alb-5xx.png)

## 4. 관측 및 알림 검증 결과

**① 성능·자원 관측**

- 테스트 상황: 2026-12-21 15:48부터 16:05까지 17분 동안 매무새 api에 요청을 계속 보냈다. `/api/auth/terms`(200 응답)와 로그인하지 않은 `/api/users/me`(401 응답)에 모두 1,643건, 초당 약 1.6건이다. api Pod는 1개였다.
- 주요 관측 결과: 5xx는 0건이었고 응답 시간은 늘지 않았다. api CPU는 0.003코어에서 0.011코어로 올랐고, 요청이 끝난 뒤 원래 값으로 돌아왔다. 이 정도 요청량은 Pod 하나로 처리된다.

| 구분 | 요청 수 | 응답 시간 p50 | 응답 시간 p95 | 5xx | api CPU | api 메모리 |
| --- | --- | --- | --- | --- | --- | --- |
| 평소 (12-24 하루) | 77건 | 7.6ms | 117ms | 0건 | 최대 0.004코어 | 133MiB |
| 연속 요청 (12-21 15:48~16:05) | 1,643건 | 6.3ms | 7.7ms | 0건 | 최대 0.011코어 | 130MiB |

  평소에는 요청 수가 적어 느린 요청 몇 건이 p95를 끌어올린다. 같은 `/api/auth/terms`만 비교해도 평소 p95는 68ms(39건), 연속 요청 때는 8.8ms(823건)였다. 요청이 뜸할 때 더 느린 원인은 확인하지 않았다. 응답 시간은 api 접근 로그, CPU와 메모리는 Prometheus에서 읽었다.
- 결과 화면: 연속 요청 전후의 "감시 대상 상태" (촬영 2026-12-26, 표시 구간 12-21 15:30~16:20)

![연속 요청 전후의 감시 대상 상태](assets/20261221-targets-load.png)

"요청 수/초"는 약 0.9건으로, api 접근 로그의 약 1.6건보다 적다. `/api/users/me`만 늘고 같은 시간의 `/api/auth/terms`는 거의 나타나지 않는다. 이 화면이 쓰는 OTLP 지표가 요청을 적게 셌기 때문으로 보이며, 원인은 확인하지 않았다(5장 참고). 그래서 위의 12월 21일 표에 적은 수치는 접근 로그로 계산했다.

**단계별 부하 시험 (2026-12-25)**

- 테스트 상황: 18:40:29부터 18:50:30까지 공개 주소 `/api/auth/terms`에 동시 사용자를 5명에서 80명까지 늘리며 요청했다. 한 사람이 1초에 한 번씩, 단계마다 2분 동안 보냈다. 요청은 외부 PC 한 대에서 파이썬 스크립트로 보냈고 api Pod는 1개였다.
- 주요 관측 결과: 18,600건이 모두 200이었다. 초당 40건까지는 응답 시간이 거의 늘지 않았고, 초당 80건에서 p95가 올랐다. 그래도 5xx, Pod 재시작, 새로 울린 알림은 없었다.

| 동시 사용자 | 요청 수 | 초당 요청 | p50 (사용자) | p95 (사용자) | p95 (ALB) | 5xx | api CPU (최대) | api 메모리 (최대) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5 | 600 | 5 | 15ms | 24ms | 8ms | 0건 | 0.036코어 | 132MiB |
| 10 | 1,200 | 10 | 15ms | 26ms | 8ms | 0건 | 0.081코어 | 133MiB |
| 20 | 2,400 | 20 | 14ms | 27ms | 9ms | 0건 | 0.132코어 | 135MiB |
| 40 | 4,800 | 40 | 14ms | 34ms | 11ms | 0건 | 0.253코어 | 137MiB |
| 80 | 9,600 | 80 | 15ms | 93ms | 51~55ms | 0건 | 0.523코어 | 141MiB |

- 사용자 쪽 시간은 시험 PC에서 잰 값이라 인터넷 구간이 들어 있다. ALB 쪽은 CloudWatch의 1분 단위 값이고, CPU와 메모리는 `kubectl top`으로 약 10초마다 읽은 값이다. 측정값이 조금 늦게 바뀌어 단계가 바뀌는 순간에는 앞 단계의 값이 섞일 수 있다.
- 같은 때 매무새 DB의 CPU는 최대 10.3%였다. 초당 80건일 때 DB 연결 5개가 모두 사용 중인 순간이 한 번 기록됐다. 연결은 설정상 15개까지 늘어날 수 있어 연결 부족이라고 볼 근거는 부족하다. p95가 오른 원인은 확인하지 못했다.
- 한계: DB를 읽기만 하는 주소 하나로 한 번 시험했다. 초당 80건까지 5xx가 없어 처리 한계는 찾지 못했다. 로그인, 저장, AI 기능의 처리량은 이 결과로 알 수 없다.
- 결과 화면: 부하 시험 전후의 "감시 대상 상태" (촬영 2026-12-26, 표시 구간 12-25 18:35~18:55). "요청 수/초"는 몇 분을 평균 낸 값이라 최고점이 80보다 낮게 보인다.

![단계별 부하 시험 전후의 감시 대상 상태](assets/20261225-load-test.png)

같은 시간의 api Pod CPU와 메모리 (기본 대시보드 "Kubernetes / Compute Resources / Pod", 촬영 2026-12-26, 표시 구간 12-25 18:35~18:55). 한 화면에서 CPU와 메모리 패널만 이어 붙였다.

![부하 시험 때 api Pod의 CPU와 메모리](assets/20261225-api-cpu-memory.png)

CPU는 0.003코어에서 최대 약 0.33코어까지 올랐다가 시험이 끝난 뒤 내려갔다. 5분 평균이라 위 표의 최대 0.523코어보다 낮다. 가장 높을 때는 예약한 양(requests) 0.25코어를 넘었다. api에는 CPU 상한(limit)을 두지 않아 노드에 여유가 있으면 더 쓸 수 있다. 메모리는 132~140MiB로 거의 변하지 않았고 한도 1GiB의 약 14%였다.

같은 시간의 app 노드 CPU와 메모리 (기본 대시보드 "Node Exporter / Nodes", 촬영 2026-12-26, 표시 구간 12-25 18:35~18:55). 노드 주소가 나오는 윗줄은 잘라 냈다.

![부하 시험 때 app 노드의 CPU와 메모리](assets/20261225-app-node-cpu-memory.png)

노드 CPU는 약 4%에서 최대 약 28%까지 올랐고 메모리는 약 32%로 유지됐다. 초당 80건에서도 노드 자원에는 여유가 있었다.

**자동 확장(HPA)이 필요한 지점**

지금은 HPA(부하에 따라 Pod 수를 자동으로 늘리는 기능)를 쓰지 않는다. 위 시험의 CPU 값을 api가 예약한 양(requests) 0.25코어와 비교해, HPA가 있었다면 언제 Pod를 늘렸을지 계산했다. 목표 CPU 사용률은 70%로 가정했다.

| 초당 요청 | api CPU (최대) | 예약한 양 대비 | 필요한 Pod 수 (계산값) |
| --- | --- | --- | --- |
| 20 | 0.132코어 | 53% | 1개 |
| 40 | 0.253코어 | 101% | 2개 |
| 80 | 0.523코어 | 209% | 3개 |

- Pod를 늘릴 지점은 초당 20건과 40건 사이이다. 이번 시험에서는 CPU 상한이 없고 노드에 여유가 있어 Pod 1개로도 5xx 없이 처리했다.
- api는 프로세스 하나로 실행돼 CPU를 1코어 정도까지만 쓸 수 있다. CPU가 같은 비율로 늘어난다면 Pod 1개의 한계는 초당 약 150건으로 추정한다. 시험으로 확인한 값은 아니다.
- HPA를 넣는다면 최소 Pod 수를 2개로 두는 것이 좋다. Pod 강제 종료 때의 중단은 부하가 아니라 Pod가 1개여서 생겼다. 다만 app 노드가 1대라 노드가 멈추는 장애는 막지 못한다.
- 위 계산은 약관 조회에만 해당한다. 로그인, 저장, AI 기능의 기준은 따로 시험해 정해야 한다.

**② 장애 알림 확인**

- 알림 대상: 필수 대상인 오류율 증가(MaemusaeHighErrorRate)와 처리하지 못한 예외(MaemusaeUnhandledException)는 알림이 오는 것까지 확인했다. 준비 상태 실패(MaemusaeApiNotReady)는 Pod 강제 종료 시험에서 대기 상태까지만 갔고 울리지는 않았다.
- 알림 발생 조건: 규칙은 INFRA 레포 `gitops/monitoring/alert-rules.yaml`에 있다. 5xx 비율은 최근 5분 동안 매무새 api 요청 중 서버 오류 비율이 5%를 넘는 상태가 2분 이상 지속될 때(warning), 처리하지 못한 예외는 5분 내 1건 이상이면 즉시(critical), 준비 상태 실패는 15초 지속 시(critical), 1분 요약 수신 끊김은 5분 넘게 오지 않을 때(warning)이다. 예외 알림은 5xx 알림을, 준비 실패 알림은 예외·5xx 알림을 억제한다. 같은 알림은 30초 대기 후 묶어 보내고 해소 알림도 보낸다(재전송 간격 4시간).
- 전달 경로: 보안을 뺀 알림은 Discord 경보 채널로 가고, 매무새 알림 5개(예외, 5xx, 준비 실패, CrashLooping, OOMKilled)는 OPS 통합 API 웹훅으로도 간다. 그래서 OPS가 멈춰도 Discord로 받는다. 2026-12-24부터는 보안 알림을 포함해 Discord로 가는 모든 알림을 통합 API의 이력 주소로도 보내 DB(`inf_alert`)에 남긴다. 보안 알림은 OPS 분석을 거치지 않고 Discord 보안 채널로 간다. P1·P2 보안 사건은 와치냥 worker가 같은 채널에 사건 카드도 올린다. 외부 시스템 알림은 매무새 장애로 잘못 기록되지 않도록 OPS 분석 없이 Discord로 보낸다.
- 알림 문구: 등급(긴급·주의·해결), 무슨 일, 영향, 할 일, 발생 시각을 한글로 보낸다. 받는 사람이 경보 이름을 몰라도 다음 행동을 정할 수 있게 했다.
- 검증 결과: 2026-12-21에 메모리 한도를 넘기는 시험 Pod(`fault-oom`)와 바로 종료되는 시험 Pod(`fault-crash`)를 띄워, 알림이 OPS 장애 카드까지 가는 것을 확인했다.

| 알림 | 조건 충족 | OPS 접수 | 장애 카드 게시 | 해소 접수 | 결과 |
| --- | --- | --- | --- | --- | --- |
| KubePodOOMKilled (`fault-oom`) | 16:57:28 | 16:57:58 | 16:58:04 | 17:42:58 | 성공 |
| KubePodCrashLooping (`fault-oom`) | 17:00:02 | 17:15:33 | 17:15:39 | 17:50:32 | 성공 |
| KubePodCrashLooping (`fault-crash`) | 17:00:02 | 17:15:33 | 17:15:38 | 17:50:32 | 성공 |
| MaemusaeHighErrorRate (운영 api, 12-25) | 13:06:27 | 13:07:01 | 13:07:05 | 13:11:58 | 성공 |

  KubePodCrashLooping은 같은 상태가 15분 이어져야 울리는 기본 규칙이라 접수가 늦다. 알림이 울린 뒤 카드가 올라가기까지는 세 건 모두 36~37초였고, 그중 30초는 Alertmanager가 알림을 묶으려고 기다리는 시간이다. 16:50부터 17:55까지 Alertmanager는 Discord로 16번 보냈고 전송 실패는 0건이었다.

아래 두 화면은 Prometheus에 남은 12-21의 기록을 Grafana에서 조회해 2026-12-27에 찍었다(표시 구간 16:50부터 17:49까지).

`fault-oom`의 재시작 횟수(누적)이다. 17:42에 Pod를 지워 그 뒤에는 값이 없다.

![시험 Pod의 재시작 횟수](assets/20261221-fault-test.png)

울리고 있던 알림의 수를 이름별로 쌓은 것이다. 색이 칠해진 구간이 알림이 울린 시간이다. MaemusaeNoAvailableReplicas와 KubePodCrashLooping은 시험 Pod 2개에서 각각 울려 2건씩이다.

![시험 때 울린 알림의 수](assets/20261221-fault-alerts.png)

- 필수 대상인 오류율 증가 알림은 2026-12-25 13:03~13:04에 운영 api가 실제로 낸 502 31건으로 확인했다. 알림이 울릴 때 5xx 비율은 약 57%였다. 알림은 2분 지속 조건을 채운 13:06:27에 울렸고 38초 뒤 카드가 올라갔다. Discord 전송 실패는 0건이었다. 자세한 내용은 운영·장애대응 보고서의 시나리오 D에 있다.

- Discord에서 실제로 받은 화면(2026-12-25)은 아래와 같다. 13:06에 알림이 왔고, 13:07에 AI 분석 카드가 올라왔다.

![5xx 알림과 장애 카드](assets/20261225-discord-5xx.png)

13:11에는 해소 알림과 답장이 왔다. 해소 알림의 "100%"는 요청을 멈춰 정상 요청이 5분 창에서 먼저 빠진 뒤의 마지막 값이다.

![5xx 알림 해소](assets/20261225-discord-5xx-resolved.png)

## 5. 주요 확인 사항

매무새 api의 5xx 증가와 시험 Pod의 이상을 알림으로 탐지했고, 알림이 Discord 장애 카드와 해소까지 이어지는 것을 확인했다. api Pod 1개로 약관 조회를 초당 80건까지 5xx 없이 처리했다. 다만 api Pod를 강제로 종료했을 때 약 15초 동안 난 502·503은 앱의 5xx 비율에 잡히지 않아, ALB 지표를 함께 봐야 한다.

### 세부 확인 사항

- 매무새의 오류 판단은 통합 API가 받은 이벤트와 1분 요약에 기댄다. 보고가 끊기면 오류 알림도 울리지 않으므로, 수신 끊김 알림(MaemusaeSummaryMissing)과 준비 상태 탐침으로 보완했다.
- 운영 api Pod를 강제로 종료한 시험(2026-12-25 12:51)에서 약 15초 동안 요청 31건이 502·503으로 실패했다. 모두 ALB가 낸 응답이라 앱이 세는 5xx 비율에는 잡히지 않았고 "공통 기반 (AWS)"의 "ALB 자체 5xx"에만 31건으로 나타났다. 준비 상태 실패 알림은 대기 상태까지 갔다가 복구되어 울리지 않았다. ALB 자체 5xx에 대한 알림을 더할지 검토한다.
- 5xx 비율은 1분 요약과 OTLP 지표 두 경로로 들어온다. 2026-12-21부터 일주일 동안 값을 비교한 뒤 OTLP 지표로 옮길 계획이며, 비교는 "OTLP 이전 비교 (임시)" 대시보드로 한다. 지금까지의 요청 수는 아래와 같다. 1분 요약은 api 접근 로그와 거의 같지만, OTLP 지표는 이틀 동안 요청을 적게 셌다. 12-22에 빠진 요청은 대부분 없는 주소로 온 404였다. 원인을 찾기 전에는 5xx 알림을 OTLP 지표로 옮기지 않는다.

  | 날짜 | api 접근 로그 | 1분 요약 | OTLP 지표 |
  | --- | --- | --- | --- |
  | 12-22 | 900 | 890 | 108 |
  | 12-23 | 76 | 76 | 59 |
  | 12-24 | 77 | 77 | 77 |

- 로그와 트레이스 저장은 가드레일에 기댄다. 가드레일이 멈추면 그 시간의 기록이 남지 않으므로 전용 알림(OpsGuardrailUnavailable)을 두었다.

- Pod 이상 알림은 울린 뒤 40초 안에 OPS 장애 카드로 이어졌고, 시험 Pod를 지운 뒤 해소 알림도 왔다. 오류율 알림도 운영 api의 실제 5xx로 시험해 카드와 해소까지 확인했다.
- api Pod 1개로 약관 조회를 초당 80건까지 5xx 없이 처리했다. 초당 40건까지는 p95가 34ms 이하였고 80건에서 93ms로 올랐다. p95가 오른 원인은 확인하지 못했다. 요청이 더 늘면 api CPU와 DB 연결 수를 함께 살펴본다.
- ops 노드의 디스크 사용률은 12-25 밤 83%로 세 노드 중 가장 높다. 12-21 밤 49%에서 나흘 만에 올랐다. 사용량 17.7GB 중 13.7GB가 컨테이너 이미지이며, 배포할 때마다 옛 이미지가 남아 쌓였다.

## 변경 이력

| 버전 | 날짜 | 구분 | 변경 내용 |
| --- | --- | --- | --- |
| 1.6 | 2026-12-28 | 보완 | 부하 시험 결과로 자동 확장(HPA)이 필요한 지점을 계산해 추가했다. |
| 1.5 | 2026-12-28 | 보완 | 주요 확인 사항 맨 위에 요약을 추가했다. |
| 1.4 | 2026-12-27 | 보완 | 알림 17종의 기준과 주요 패널의 쿼리를 추가했다. 메모리 초과 시험의 그래프를 Grafana 화면으로 바꿨다. |
| 1.3 | 2026-12-26 | 수정 | 좁은 표의 줄 넘김을 고쳤다. 내용은 바꾸지 않았다. |
| 1.2 | 2026-12-26 | 보완 | 부하 시험 때의 api Pod와 app 노드 CPU·메모리 화면을 추가했다. |
| 1.1 | 2026-12-26 | 보완 | 화면을 같은 시간대의 고해상도로 바꾸고 관측 도구 Pod 목록을 추가했다. |
| 1.0 | 2026-12-25 | 보완 | 대시보드 구성, 관측 지표, 알림 검증과 부하 시험 결과를 정리했다. |
