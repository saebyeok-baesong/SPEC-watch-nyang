# 풀스택 산출물

문서 버전 v1.3 · 2026-12-25 · [SERVICE 기준 커밋 `62db679`](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/commit/62db679bc01b263890bde9b0e37386c8435546c5)

와치냥은 매무새의 운영 기록을 일일 종합 보고서와 복구된 사건별 긴급 최종보로 정리합니다. 담당자는 종합 현황(`/watch`)에서 사건과 보고서를 확인하고 초안의 근거를 검토합니다. 결재가 끝나면 권한에 따라 승인본을 열람하거나 PDF로 내려받을 수 있습니다.

## 최종 산출물

| 문서 | 주요 내용 |
| --- | --- |
| [서비스 요구사항 정의서](../deliverables/fullstack/01-service-requirements.md) | 일일·긴급 보고 절차, 보고서 양식, 역할별 권한, MVP 범위와 데이터 모델 |
| [서비스 코드 저장소 안내서](../deliverables/fullstack/02-repository-guide.md) | 저장소 주소, 로컬 실행, OPS 설정, 화면 실습, 일일 워커 실행과 테스트 |
| [API 명세서](../deliverables/fullstack/03-api-specification.md) | 통합 API 조회 8개를 포함한 공통 작업 68개, 요청·응답, 권한, 보고서 상태 전이와 오류 코드 · [OpenAPI JSON](../deliverables/fullstack/assets/openapi.json) |

## 통합 API 조회

브라우저는 로그인한 계정으로 와치냥의 `/api/watch/ops` 아래 경로를 호출합니다. 백엔드는 담당 영역을 확인한 뒤 통합 API(OPS)를 호출하며, OPS 조회 토큰은 서버에서만 사용합니다. 관리자는 인프라와 보안 두 영역을 모두 조회할 수 있습니다.

| 화면 | 확인할 내용 |
| --- | --- |
| 운영 지표 · `/watch/operations` | 인프라·보안 담당자는 최근 1시간 또는 24시간의 요청 수, 5xx 건수·비율, 로그인 실패 건수를 확인합니다. 지표는 1분마다 갱신됩니다. 로그인 실패는 401 응답 수이며 연속 실패 탐지는 보안 이벤트로 따로 조회합니다. |
| 로그 · `/watch/logs` | **저장 기록**은 서비스 DB에서 읽습니다. OPS 조회 탭에서는 인프라 담당자가 서비스 로그·트레이스·인프라 이벤트를, 보안 담당자가 보안 이벤트와 로그인 연속 실패 탐지를 확인합니다. |
| 보고서 · `/watch/reports` | 일일 보고서에서 기준일의 운영 지표를, 인프라 장애 보고서에서 장애 영향과 요청 흐름을 엽니다. 조회 시점의 장애·트레이스 자료는 저장된 보고서 본문이나 결재 이력을 바꾸지 않습니다. |

로그·이벤트·트레이스·장애·일별 상세는 캐시를 사용해도 조회할 때마다 감사 기록을 저장합니다. 기록에 실패하면 내용을 반환하지 않습니다.

[화면별 조회 방법](../deliverables/fullstack/02-repository-guide.md#51-운영-지표와-로그-조회) · [조회 오류와 대응](../deliverables/fullstack/03-api-specification.md#통합-api-조회-오류)

## 일일 종합 보고서 생성

운영 데이터와 OPS 조회 토큰을 함께 사용하는 경우, 웹 서버와 분리된 두 워커가 다음 순서로 실행됩니다. 보고 기준일은 한국 시각으로 전날입니다.

| 시각(KST) | 처리 절차 | 결과 확인 |
| --- | --- | --- |
| 00:10 · 지표 저장 | 지표 워커가 전날 00시부터 당일 00시 직전까지의 시간별 HTTP 요약을 `wn_log.daily_http_summary`에 기준일당 한 번 저장합니다. | **운영 지표 → 일일 요약**에서 전날 날짜를 선택합니다. |
| 08:30 · 이벤트 수집 | 보고서 워커가 저장된 지표를 확인하고, 전날 발생해 원본 시스템이 당일 08:30까지 수신한 `maemusae-api` 운영 이벤트를 `wn_log`에 추가합니다. 같은 `event_id`는 덮어쓰지 않습니다. | **로그 → 저장 기록**에서 확인합니다. 서비스 DB 적재 시각과 원본 수신 시각을 구분합니다. |
| 수집 후 · 초안 생성 | 보안·인프라 입력과 수집 상태를 확인한 뒤 AI가 초안을 작성합니다. 서버가 로그와 지표 인용을 검증해 000판과 근거를 함께 저장합니다. | **보고서 → 일일 종합**에서 기준일과 근거를 대조합니다. 작성자는 001판으로 저장한 뒤 결재를 요청합니다. |

- **수집 실패와 생성 보류** · OPS 연동으로 처음 수집할 때 전날 지표가 없으면 수집에 실패합니다. 보안 또는 인프라 입력이 부족하면 초안 생성을 보류합니다.
- **시범 데이터 또는 토큰 미설정** · 보고서 워커는 기존 `wn_log` 기록을 사용합니다. 운영 중 OPS 조회가 실패하면 오류를 기록하고 시범 데이터로 전환하지 않습니다.

[워커 설정과 실행 조건](../deliverables/fullstack/02-repository-guide.md#71-두-워커의-실행-조건) · [상시 실행과 외부 스케줄러](../deliverables/fullstack/02-repository-guide.md#72-실행-방식-선택) · [결과가 보이지 않을 때](../deliverables/fullstack/02-repository-guide.md#74-결과가-보이지-않을-때)

## 서비스 코드와 연동 계약

- [SERVICE-watch-nyang](https://github.com/saebyeok-baesong/SERVICE-watch-nyang) · [OPS 조회 코드](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/62db679bc01b263890bde9b0e37386c8435546c5/backend/app/features/ops) · [일일 보고서 생성 코드](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/62db679bc01b263890bde9b0e37386c8435546c5/backend/app/features/watch_reports/daily_report.py)
- 연동 계약 초안 · [HTTP 지표 요약](../contracts/metrics-summary.md) · [이벤트와 로그 줄 읽기](../contracts/events-logs-read.md) · [장애 통계](../contracts/incident-metrics.md) · [트레이스 읽기](../contracts/traces-read.md)

## 참고 자료

[저장소 안내서의 화면 실습 예시](../deliverables/fullstack/02-repository-guide.md#52-보고서-목록에서-상태-확인)에서 보고서 목록, 사건·장애 상세, 1차 결재, 최종 승인본 화면을 확인할 수 있습니다. 기획서, 화면 와이어프레임, 회의록, 중간발표 자료는 현재 이 저장소에 별도 파일로 등록되어 있지 않습니다.

## 변경 이력

| 버전 | 날짜 | 구분 | 내용 |
| --- | --- | --- | --- |
| 1.3 | 2026-12-25 | 보완 | OPS 조회 권한과 화면별 데이터 출처, 00:10 지표 저장과 08:30 이벤트 수집, 일일 초안 생성·확인 절차를 반영했습니다. |
| 1.2 | 2026-12-24 | 보완 | 풀스택 최종 산출물 3종의 링크를 추가하고 요구사항 정의서가 미등록으로 표시된 안내를 바로잡았다. |
| 1.1 | 2026-12-23 | 보완 | 이벤트와 로그 줄 읽기 계약 링크 추가 |
| 1.0 | 2026-12-23 | 보완 | 최초 작성 |
