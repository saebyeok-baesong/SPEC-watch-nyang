# 풀스택 산출물

문서 버전 v1.2 · 2026-12-24

대시보드, 로그 목록·상세, 보고서 생성, 검토·승인·전달 화면과 API를 맡습니다.

## 최종 산출물

| 문서 | 주요 내용 |
| --- | --- |
| [서비스 요구사항 정의서](../deliverables/fullstack/01-service-requirements.md) | 일일·긴급 보고 절차, 보고서 양식, 역할별 권한, MVP 범위와 데이터 모델 |
| [서비스 코드 저장소 안내서](../deliverables/fullstack/02-repository-guide.md) | 저장소 주소, 환경 설정, 실행 방법, 서비스 화면과 테스트 절차 |
| [API 명세서](../deliverables/fullstack/03-api-specification.md) | 엔드포인트별 요청·응답 예시, 인증과 권한, 보고서 상태 전이와 오류 코드 |

## 서비스 코드와 연동 계약

- 와치냥 웹 소스 코드 [SERVICE-watch-nyang](https://github.com/saebyeok-baesong/SERVICE-watch-nyang)
- [장애 통계 계약](../contracts/incident-metrics.md) (초안), [트레이스 읽기 계약](../contracts/traces-read.md) (초안), [이벤트와 로그 줄 읽기 계약](../contracts/events-logs-read.md) (초안), [HTTP 지표 요약 계약](../contracts/metrics-summary.md) (초안)

## 참고 자료

서비스 코드 저장소 안내서의 5절에서 보고서 목록, 사건·장애 상세, 1차 결재, 최종 승인본 화면을 확인할 수 있습니다. 기획서, 화면 와이어프레임, 회의록, 중간발표 자료는 현재 이 저장소에 별도 파일로 등록되어 있지 않습니다.

## 변경 이력

| 버전 | 날짜 | 구분 | 내용 |
| --- | --- | --- | --- |
| 1.2 | 2026-12-24 | 보완 | 풀스택 최종 산출물 3종의 링크를 추가하고 요구사항 정의서가 미등록으로 표시된 안내를 바로잡았다. |
| 1.1 | 2026-12-23 | 보완 | 이벤트와 로그 줄 읽기 계약 링크 추가 |
| 1.0 | 2026-12-23 | 보완 | 최초 작성 |
