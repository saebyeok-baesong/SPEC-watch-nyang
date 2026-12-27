# 와치냥 프로젝트 산출물

문서 버전 v1.5 · 2026-12-27

## 풀스택

| 제출물 | 주요 내용 |
| --- | --- |
| [서비스 요구사항 정의서](./fullstack/01-service-requirements.md) | 일일·긴급 보고 시나리오, 역할과 결재 권한, 보고서 양식, 서비스 구조도와 ERD |
| [서비스 코드 저장소 안내서](./fullstack/02-repository-guide.md) | 저장소 주소, 환경 설정, 실행 방법, 사용 화면과 테스트 절차 |
| [API 명세서](./fullstack/03-api-specification.md) | 요청·응답 예시, 인증과 권한, 보고서 상태 전이, 오류 처리 |

[서비스 코드 저장소](https://github.com/saebyeok-baesong/SERVICE-watch-nyang) · [OpenAPI 3.1 JSON](./fullstack/assets/openapi.json)

## 인프라

| 제출물 | 주요 내용 |
| --- | --- |
| [인프라 구성 코드 저장소](https://github.com/saebyeok-baesong/INFRA-watch-nyang) | Terraform, Kubernetes 배포(GitOps), CI/CD, 모니터링·알림 설정과 README |
| [AI 서비스 통합 관측 대시보드](./infra/01-observability-dashboard.md) | 관측 지표와 알림 17종, 대시보드 화면, 부하 시험과 알림 검증 결과 |
| [운영 및 장애 대응 보고서](./infra/02-operations-incident-report.md) | 배포·운영 절차, 장애 재현과 원인 분석, 승인형 롤백, 개선 결과와 한계 |

서비스 이미지의 Dockerfile과 빌드 워크플로는 [매무새](https://github.com/saebyeok-baesong/SERVICE-maemusae), [와치냥 웹](https://github.com/saebyeok-baesong/SERVICE-watch-nyang), [OPS](https://github.com/saebyeok-baesong/OPS-watch-nyang) 저장소에 있습니다.

알림 규칙은 [alert-rules.yaml](https://github.com/saebyeok-baesong/INFRA-watch-nyang/blob/main/gitops/monitoring/alert-rules.yaml), 직접 만든 Grafana 대시보드 5개는 [gitops/monitoring](https://github.com/saebyeok-baesong/INFRA-watch-nyang/tree/main/gitops/monitoring) 폴더에 있습니다.

## 분야별 안내

[풀스택](../docs/fullstack.md) · [인프라](../docs/infra.md) · [보안](../docs/security.md) · [문서 관리 기준](../docs/document-management.md)

## 변경 이력

| 버전 | 날짜 | 구분 | 변경 내용 |
| --- | --- | --- | --- |
| 1.5 | 2026-12-27 | 보완 | 알림 규칙과 대시보드 파일의 위치를 추가했다. |
| 1.4 | 2026-12-26 | 보완 | 인프라 구성 코드 저장소와 Dockerfile이 있는 저장소의 주소를 추가했다. |
| 1.3 | 2026-12-25 | 보완 | 인프라 산출물 2종과 화면 자료를 추가했다. |
| 1.2 | 2026-12-24 | 수정 | 한글 파일명이 깨지는 문제를 줄이기 위해 풀스택 문서 3종의 파일명을 영문으로 바꾸고 목록과 문서 간 링크를 갱신했다. |
| 1.1 | 2026-12-24 | 수정 | 경로의 한글이 깨지는 문제를 줄이기 위해 두 폴더 이름을 영문으로 바꾸고 문서와 OpenAPI 링크를 갱신했다. |
| 1.0 | 2026-12-24 | 보완 | 산출물 폴더를 만들고 풀스택 문서 3종과 화면 예시, OpenAPI 명세를 추가했다. |
