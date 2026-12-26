# 인프라 산출물

문서 버전 v1.2

로그 수집, 장애 원인 분석과 수정 제안, Kubernetes 배포·운영을 맡습니다. 보안과 공동으로 일하는 부분이 있습니다.

## 최종 산출물

| 문서 | 주요 내용 |
| --- | --- |
| [인프라 구성 코드 저장소](https://github.com/saebyeok-baesong/INFRA-watch-nyang) | Terraform, Kubernetes 배포(GitOps), CI/CD, 모니터링·알림 설정과 README |
| [AI 서비스 통합 관측 대시보드](../deliverables/infra/01-observability-dashboard.md) | 관측 지표와 알림 17종, 대시보드 화면, 부하 시험과 알림 검증 결과 |
| [운영 및 장애 대응 보고서](../deliverables/infra/02-operations-incident-report.md) | 배포·운영 절차, 장애 재현과 원인 분석, 승인형 롤백, 개선 결과와 한계 |

서비스 이미지의 Dockerfile과 빌드 워크플로는 [매무새](https://github.com/saebyeok-baesong/SERVICE-maemusae), [와치냥 웹](https://github.com/saebyeok-baesong/SERVICE-watch-nyang), [OPS](https://github.com/saebyeok-baesong/OPS-watch-nyang) 저장소에 있습니다.

## 레포에 있는 것

- [OPS-watch-nyang](https://github.com/saebyeok-baesong/OPS-watch-nyang): AI 장애 대응 자동화
- [INFRA-watch-nyang](https://github.com/saebyeok-baesong/INFRA-watch-nyang): Terraform, GitOps, 문서 목록은 [docs/README.md](https://github.com/saebyeok-baesong/INFRA-watch-nyang/blob/main/docs/README.md)
- [Alertmanager 계약](../contracts/alertmanager-webhook.md), [images.yaml](../contracts/images-yaml.md)

## 추후 업데이트

기획서, 요구사항 정의서, 와이어프레임, 회의록, 중간발표 자료는 아직 이 저장소에 올라와 있지 않습니다. 올라오면 이 표에 링크를 추가합니다.

| 산출물 | 상태 |
| --- | --- |
| 요구사항 정의서 | 추후 업데이트 |
| 화면 와이어프레임 | 추후 업데이트 |
| 회의록 | 추후 업데이트 |

## 변경 이력

| 버전 | 날짜 | 구분 | 내용 |
| --- | --- | --- | --- |
| 1.2 | 2026-12-26 | 보완 | 최종 산출물에 코드 저장소 주소 추가 |
| 1.1 | 2026-12-25 | 보완 | 인프라 최종 산출물 2종의 링크 추가 |
| 1.0 | 2026-12-23 | 보완 | 최초 작성 |
