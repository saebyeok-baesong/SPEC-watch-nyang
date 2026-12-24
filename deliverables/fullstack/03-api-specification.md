# 와치냥 API 명세서

**문서 버전 v1.0** · 2026-12-24 · TEAM 1 새벽배송 · 풀스택 · [`main` 기준 커밋 `0ae6915`](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/commit/0ae691549daabeb640d1f04b6feca402702b62fd)

로그 조회부터 AI 초안 생성, 검토와 결재, 승인본 PDF 다운로드까지의 요청과 응답을 다룹니다.

[서비스 요구사항 정의서](./01-service-requirements.md) · [서비스 코드 저장소](./02-repository-guide.md)

## 1. API 개요

| 항목 | 내용 |
| --- | --- |
| 프로젝트 · 팀명 | 와치냥(WatchNyang) / TEAM 1 새벽배송 · 풀스택 |
| Base URL | [http://localhost:8000](http://localhost:8000) · 표에는 `/api`를 포함한 전체 경로를 기재했다. |
| 인증 방식 | 사용자 요청은 JWT Bearer, 세션 갱신은 HttpOnly 쿠키, OPS 알림은 서명으로 확인한다. |
| 명세서 링크 | [Swagger UI](http://localhost:8000/docs) · [OpenAPI JSON](http://localhost:8000/openapi.json) |
| 문서 버전 | v1.0 · 2026-12-24 · main 0ae6915 · OpenAPI 3.1.0 |

[Swagger UI](http://localhost:8000/docs) · [OpenAPI JSON](http://localhost:8000/openapi.json) · [API 라우터](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/0ae691549daabeb640d1f04b6feca402702b62fd/backend/app/api.py) · [인증과 오류 처리](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/0ae691549daabeb640d1f04b6feca402702b62fd/backend/app/core/exceptions.py)

### 공통 응답 형식

성공 시 각 작업의 JSON을 직접 반환한다. 204는 본문이 없고 승인본은 application/pdf로 내려온다. 오류 객체의 `request_id`로 서버 기록을 추적한다. 필드 검증 실패에는 errors 배열이 추가된다.

```http
GET /health
200 OK
{"status":"ok"}

GET /api/watch/reports
401 Unauthorized
{"detail":"로그인이 필요합니다.","code":"UNAUTHORIZED","request_id":"sample-001"}
```

### 인증과 요청 범위

| 요청 유형 | 사용 방법 |
| --- | --- |
| 로그인 | `POST /api/auth/login`에 `user_id`와 password를 보낸다. 응답의 `access_token`을 Authorization 헤더에 Bearer 방식으로 넣는다. |
| 세션 갱신 | 브라우저가 `meerkit_refresh` 쿠키를 보낸다. 갱신에 실패하면 재로그인한다. |
| 보고서 작업 | 서버가 현재 계정과 문서 배정으로 역할을 정한다. 요청에 결재자 역할을 임의로 넣지 않는다. |
| 예시 읽기 | 예시에는 가상 사건과 ID를 사용했다. “발췌”로 표시한 응답은 설명에 필요한 필드만 담았다. |

> **[OpenAPI 3.1 명세 파일](./assets/openapi.json)** · 공통 경로 54개에서 제공하는 API 작업 60개를 수록했다. 로컬 전용 별칭은 2절 끝에 따로 설명한다.

## 2. API 목록

### 업무 API · 19개

로그인한 계정의 역할과 문서 배정이 조회 범위를 결정한다. 사건 번호는 `number`, 보고서 번호는 `report_no`로 표기한다.

#### 종합 현황 · 사건과 로그

| Method | Endpoint | 기능 | 필요 권한 |
| --- | --- | --- | --- |
| `GET` | `/api/watch/dashboard` | 종합 현황 항목 조회 | 로그인 · 사건은 영역 권한 필요 |
| `GET` | `/api/watch/dashboard/reports` | 홈 보고서 진행 현황 | 로그인 · 문서별 |
| `GET` | `/api/watch/logs` | 로그 검색과 건수 | 영역 권한 |
| `GET` | `/api/watch/incidents/{number}` | 사건과 복구 근거 | 영역 권한 |
| `POST` | `/api/watch/incidents/{number}/final-report` | 긴급 최종보 생성 | 영역 권한과 작성자 |

#### 보고서 · 버전 · 결재 · PDF

| Method | Endpoint | 기능 | 필요 권한 |
| --- | --- | --- | --- |
| `GET` | `/api/watch/reports` | 보고서 메뉴 목록 | 로그인 · 문서별 |
| `GET` | `/api/watch/reports/approved` | 승인본과 사용 권한 | 열람 또는 PDF 권한 |
| `GET` | `/api/watch/reports/{report_no}` | 본문·근거·업무 상태 | 문서 열람자 |
| `GET` | `/api/watch/reports/{report_no}/versions` | 판별 이력 조회 | 작성자 또는 배정자 |
| `GET` | `/api/watch/reports/{report_no}/evidence-options` | 추가 가능한 근거 | 편집 가능 작성자 |
| `GET` | `/api/watch/reports/{report_no}/analysis` | 최초 분석 시도와 인용 | 승인 전 작성자 |
| `GET` | `/api/watch/reports/{report_no}/approval` | 결재 상태와 후보 | 작성자 또는 배정자 |
| `POST` | `/api/watch/reports/{report_no}/approval` | 저장·상신·결재 | 명령별 담당자 |
| `GET` | `/api/watch/reports/{report_no}/pdf` | 승인본 PDF 받기 | 작성·결재자 또는 관리자 |

#### 관리자 설정 · 감사

| Method | Endpoint | 기능 | 필요 권한 |
| --- | --- | --- | --- |
| `GET` | `/api/watch/settings/people` | 계정별 보유 권한 | 관리자 |
| `GET` | `/api/watch/settings/people/permissions` | 역할별 권한 안내 | 관리자 |
| `GET` | `/api/watch/settings/people/history` | 권한 변경 이력 | 관리자 |
| `PUT` | `/api/watch/settings/people/{user_id}/roles` | 와치냥 권한 변경 | 관리자 |
| `GET` | `/api/watch/settings/audit` | 감사 이력 검색 | 관리자 |

영역 권한은 `WATCH_INFRA`, `WATCH_SECURITY` 또는 관리자(MASTER)다. 긴급 보고서를 만들려면 해당 영역에 더해 `WATCH_REPORT_AUTHOR`가 필요하다. 관리자 권한만으로 본문을 결재할 수 없다.

> **읽기와 내려받기**
>
> 승인본 목록은 `can_read`와 `can_download`를 따로 반환한다. 서비스 내 상세 열람은 상신자와 해당 결재선 참여자에게 허용한다. 승인본 PDF는 작성자, 결재 참여자, 관리자가 받을 수 있다.

### 인증 · 계정 · 19개

표에서 별도 응답 코드가 없는 작업은 일반적으로 200을 반환한다. 201은 생성, 202는 접수, 204는 본문 없는 성공이다.

#### 인증 · 회원 가입 · 계정 복구

| Method | Endpoint | 기능 | 필요 권한 |
| --- | --- | --- | --- |
| `GET` | `/api/auth/terms` | 약관 목록 | 전체 |
| `GET` | `/api/auth/check-user-id` | 아이디 중복 확인 | 전체 |
| `POST` | `/api/auth/email/send-code` | 이메일 인증 코드 발급 · 204 | 전체 |
| `POST` | `/api/auth/email/verify-code` | 인증 코드 확인 | 전체 |
| `POST` | `/api/auth/signup` | 회원 가입 · 201 | 가입 조건 충족 |
| `POST` | `/api/auth/login` | 로그인 | 전체 |
| `POST` | `/api/auth/refresh` | 액세스 토큰 재발급 | 갱신 쿠키 |
| `POST` | `/api/auth/id/forgot` | 아이디 찾기 메일 · 204 | 전체 |
| `POST` | `/api/auth/id/forgot-by-phone` | 전화번호로 ID 찾기 · 204 | 전체 |
| `POST` | `/api/auth/password/forgot` | 비밀번호 재설정 요청 · 202 | 전체 |
| `POST` | `/api/auth/password/reset` | 비밀번호 재설정 · 204 | 재설정 토큰 |
| `POST` | `/api/auth/logout` | 현재 기기 로그아웃 · 204 | 쿠키 사용 |
| `GET` | `/api/auth/me` | 내 정보 · 이전 경로 | 로그인 |

#### 내 계정

| Method | Endpoint | 기능 | 필요 권한 |
| --- | --- | --- | --- |
| `GET` | `/api/users/me` | 내 정보 조회 | 본인 |
| `DELETE` | `/api/users/me` | 회원 탈퇴 · 204 | 본인 |
| `PATCH` | `/api/users/me` | 내 정보 수정 | 본인 |
| `POST` | `/api/users/me/avatar` | 프로필 이미지 업로드 | 본인 |
| `DELETE` | `/api/users/me/avatar` | 프로필 이미지 삭제 | 본인 |
| `PATCH` | `/api/users/me/password` | 비밀번호 변경 · 204 | 본인 |

#### 로그인 요청과 응답

```http
POST /api/auth/login
Content-Type: application/json

{"user_id":"demo_author","password":"<PASSWORD>"}

200 OK
{"access_token":"<ACCESS_TOKEN>","token_type":"bearer"}
```

꺾쇠 안의 값은 설명용 변수다. 아이디로 로그인하며 갱신 쿠키는 응답 헤더에서 설정한다. `GET /api/auth/me`는 호환용 경로다. 새 화면은 `GET /api/users/me`를 사용한다.

### 관리 · 통합 · 운영 · 22개

관리자는 MASTER 역할을 가진 계정이다. 웹훅은 이벤트 알림용이다. 보고서 전달 요청과는 별개로 처리한다.

#### 회원 관리 · 공통코드

| Method | Endpoint | 기능 | 필요 권한 |
| --- | --- | --- | --- |
| `GET` | `/api/users` | 회원 목록 | 관리자 |
| `GET` | `/api/users/roles` | 역할 목록 | 로그인 |
| `GET` | `/api/users/{user_id}` | 회원 상세 | 관리자 |
| `DELETE` | `/api/users/{user_id}` | 회원 삭제 · 204 | 관리자 |
| `PUT` | `/api/users/{user_id}/roles` | 역할 변경 | 관리자 |
| `PATCH` | `/api/users/{user_id}/active` | 활성 상태 변경 | 관리자 |
| `GET` | `/api/codes` | 공통코드 목록 | 로그인 |
| `GET` | `/api/codes/{group_code}` | 공통코드 그룹 조회 | 로그인 |
| `GET` | `/api/admin/codes` | 관리용 그룹 목록 | 관리자 |
| `POST` | `/api/admin/codes/{group_code}` | 그룹에 코드 추가 · 201 | 관리자 |
| `PATCH` | `/api/admin/codes/{group_code}/{code}` | 코드 수정 | 관리자 |

#### 규칙 평가 · 알림

| Method | Endpoint | 기능 | 필요 권한 |
| --- | --- | --- | --- |
| `GET` | `/api/watch/ruleset` | 기본 보안 규칙 조회 | 보안 또는 관리자 |
| `POST` | `/api/watch/events` | 이벤트 한 건 평가 | 라우터 인증 없음 |
| `POST` | `/api/watch/events/batch` | 이벤트 일괄 평가 | 라우터 인증 없음 |
| `GET` | `/api/watch/incidents` | 룰 엔진 보안 사건 목록 | 보안 또는 관리자 |
| `GET` | `/api/watch/webhooks` | 웹훅 목록 | 관리자 |
| `PUT` | `/api/watch/webhooks/{service_id}` | 알림 대상 등록·수정 | 관리자 |
| `DELETE` | `/api/watch/webhooks/{service_id}` | 알림 대상 해제 · 204 | 관리자 |
| `POST` | `/api/watch/state/reset` | 룰 엔진 상태 초기화 · 204 | 비운영 관리자 |
| `POST` | `/api/ops/notifications` | 장애 알림 수신 | OPS 서명 |

#### 상태 확인

| Method | Endpoint | 기능 | 필요 권한 |
| --- | --- | --- | --- |
| `GET` | `/health` | 생존 확인 | 전체 |
| `GET` | `/health/ready` | DB 준비 확인 | 전체 |

`GET /api/watch/incidents`는 룰 엔진의 보안 사건 목록이다. 서비스 DB의 영역별 사건은 `/api/watch/dashboard`의 `incidents_date`로 조회한다. `POST /api/watch/events` 계열은 해당 라우터에 로그인 검사가 없으며 알림을 유발할 수 있다.

로컬에서만 `/api/watch-demo/settings/people` 아래에 계정 관리 작업 4개가 추가된다. `GET /metrics`는 OpenAPI 목록 밖의 모니터링 경로다. 문서 경로는 `API_DOCS_ENABLED` 설정에 따른다.

## 3. 주요 API 상세

전날분은 별도 일일 작업이 생성한다. 이 장의 HTTP 생성 요청은 사람이 사건 상세에서 시작하는 긴급 최종보에 해당한다.

### 3-1. 대상 사건과 로그 확인

```http
GET /api/watch/dashboard?incidents_date=2026-12-20
GET /api/watch/logs?area=infrastructure&incident=INF-20261220-001&page=1
GET /api/watch/incidents/INF-20261220-001
Authorization: Bearer <ACCESS_TOKEN>
```

| 요청 | 매개변수와 응답 |
| --- | --- |
| 현황 | `metrics_date`, `incidents_date`, `collection_date`, `collection_overview=true` 중 하나만 지정한다. 생략하면 수집 개요를 반환한다. 날짜는 YYYY-MM-DD를 쓴다. |
| 로그 | area는 all, infrastructure, security 중 하나다. q, level, incident, `start_date`, `end_date`로 필터링한다. page는 1–10000이며 페이지당 25건이다. |
| 응답 구분 | 사건 현황은 `open_incidents`와 `completed_incidents`, 로그는 items, incidents, total, `page_size`를 반환한다. 영역을 벗어난 조회는 403이다. |

#### 사건 상세 응답 발췌 · HTTP 200

```json
{
  "incident_id":"INF-20261220-001", "domain":"infrastructure",
  "status":"resolved", "resolved_at":"2026-12-20T15:03:00+09:00",
  "recovery_confirmed":true, "report":null, "blocked_reason":null
}
```

### 3-2. 긴급 최종보 000판 생성

해당 영역 조회 권한과 작성 권한을 함께 확인한다. 사건은 resolved 또는 closed여야 한다. 같은 서비스의 복구 근거에 성공 결과가 있고, 발생 시각이 사건 복구 시각과 일치해야 한다. 요청 본문은 없다.

```http
POST /api/watch/incidents/INF-20261220-001/final-report
Authorization: Bearer <ACCESS_TOKEN>

200 OK
{"status":"created","report_no":"RPT-I-INF-20261220-001"}
```

| 결과 | 의미 | 호출자 처리 |
| --- | --- | --- |
| 200 · existing | 이미 생성한 보고서가 있다. | 반환된 `report_no`로 상세를 연다. |
| 202 · running | 같은 사건을 분석 중이다. | 사건 상세를 재조회한다. `report_no`는 아직 없다. |
| 409 | 복구 근거 또는 기존 입력을 확인해야 한다. | 상태를 다시 읽고 차단 사유를 확인한다. |
| 502 · 503 | 분석 실패 또는 설정·조회 장애다. | 원인을 해소한 뒤 저장된 입력이 있으면 `retry_only=true`로 다시 요청한다. |

일일 보고는 HTTP 생성 경로가 없다. 별도 워커가 08:30 KST 이후 보안·인프라 기록을 확인하고, 같은 입력을 사용해 1분 간격으로 최대 3회 분석을 시도한다.

### 3-3. 보고서 검토와 상신

아래 POST 요청은 같은 경로를 사용한다. kind 필드로 작업을 구분하며 역할은 로그인한 계정에서 결정한다.

```http
GET  /api/watch/reports/RPT-I-INF-20261220-001
GET  /api/watch/reports/RPT-I-INF-20261220-001/approval
POST /api/watch/reports/RPT-I-INF-20261220-001/approval
Content-Type: application/json
```

상세 응답은 report, evidence, workflow로 구성된다. 결재 상태를 조회하면 actor, `latest_revision`, requests, candidates를 확인할 수 있다. 아래 번호와 ID는 가상 값이다.

#### 1) 000판 검토 후 첫 확인본 저장

```json
{"kind":"confirm","confirmed":true}
```

#### 편집 상태 응답 · HTTP 200

```json
{
  "report_kind":"incident", "revision_no":1,
  "next_revision_no":2, "editable":true, "correction":null
}
```

본문을 바꿀 때는 body에 인용 표시를 포함해 1–20,000자로 보낸다. body를 생략하면 원본 내용으로 확인본을 만든다. API는 판 번호를 정수로 받고 화면은 1을 001로 표시한다.

#### 2) 본문 저장과 근거 추가

```json
{
  "kind":"save_working_version", "mode":"current", "revision_no":1,
  "expected_body":"약관 조회 오류가 증가했다. [근거-1]",
  "body":"14시 55분에 약관 조회 오류 증가가 탐지됐다. [근거-1]"
}
```

`expected_body`에는 화면에서 읽은 기존 본문 전체를 넣는다. current는 현재 판에 저장하고 new는 새 판을 만든다. 충돌 시 최신 본문을 확인한다. 저장 응답은 위 편집 상태와 같은 구조다.

```http
GET /api/watch/reports/RPT-I-INF-20261220-001/evidence-options?revision_no=1
```

추가할 근거는 events에서 고른다. `evidence_additions`에 `event_id`(UUID), `ref_label`을 한 쌍으로 최대 50개까지 담고 body에는 같은 번호를 `[근거-6]`처럼 인용한다.

#### 3) 1차 결재 요청

```json
{"kind":"submit","revision_no":1,"approver":"first","approver_id":21}
```

`GET /api/watch/reports/{report_no}/approval` 응답의 candidates에서 활성 1차 결재자 ID를 고른다. 후보가 한 명이면 ID를 생략할 수 있다. 성공 시 HTTP 200과 결재 상태가 돌아오고 `latest_revision.status`는 `approval_pending`이 된다.

### 3-4. 결재 처리와 승인본 다운로드

결재자는 `GET /api/watch/reports/{report_no}/approval`에서 배정된 요청의 `requests[].id`를 읽어 `request_id`로 보낸다. 모든 결정에는 `reviewed=true`가 필요하다.

#### 1) 1차 담당자가 2차 결재자에게 이관

```http
POST /api/watch/reports/RPT-I-INF-20261220-001/approval
{
  "kind":"decision", "request_id":"10000000-0000-4000-8000-000000000001",
  "step_no":1, "action":"forward", "reviewed":true,
  "next_approver":"second", "next_approver_id":32
}
```

이관하면 1차 action은 next로 저장되고 2차 대기가 추가된다. 전결권이 있는 1차 담당자는 다음 결재자 없이 `step_no=1`, `action=approve`로 승인할 수 있다.

#### 2) 2차 최종 승인 / 같은 POST 경로

```json
{
  "kind":"decision", "request_id":"10000000-0000-4000-8000-000000000001",
  "step_no":2, "action":"approve", "reviewed":true
}
```

#### 결재 상태 응답 발췌 · HTTP 200

```json
{
  "actor":"second", "report_kind":"incident",
  "latest_revision":{"revision_no":1,"status":"approved"},
  "can_submit":false, "first_stage_review":null, "second_stage_review":false
}
```

반려 시 action은 reject, reason은 1–1,000자로 입력한다. 동일한 결정은 중복 저장하지 않는다. 처리한 단계에 다른 결정을 보내면 409가 돌아온다.

#### 3) 승인된 판 찾기와 PDF 받기

```http
GET /api/watch/reports/approved
GET /api/watch/reports/RPT-I-INF-20261220-001/pdf?revision_no=1

200 OK
Content-Type: application/pdf
Content-Disposition: attachment; filename="RPT-I-INF-20261220-001-001.pdf"
Cache-Control: private, no-store
```

목록에서 `can_download`를 확인한다. `revision_no`는 선택값(0–999)이며 요청한 판과 최종 승인 판이 다르면 409가 돌아온다. 서버는 승인된 판의 제목·본문·별첨과 인용 근거를 상신 당시 기록과 대조한다.

> **전달 범위**
>
> 다운로드 후에도 승인 상태는 유지된다. 외부 발송과 수신 결과 조회는 후속 범위다.

### 3-5. 운영 연계와 권한 관리

OPS가 보내는 알림 수신과 관리자의 계정 변경은 인증 방법과 처리 결과가 다르다.

#### 1) OPS 장애 알림 수신

```http
POST /api/ops/notifications
Content-Type: application/json
X-Watchnyang-Timestamp: <UNIX_SECONDS>
X-Watchnyang-Signature: <SIGNATURE>
X-Watchnyang-Event-Id: sample-notice-001

{"event_id":"sample-notice-001","event":"incident.resolved",
 "incident_id":"case-001","display_id":"INF-20261220-001"}
```

| 검증 항목 | 조건 |
| --- | --- |
| 요청 인증 | 발신 시각과 서명을 확인한다. 허용 시차는 300초다. 선택 헤더 `X-Watchnyang-Event-Id`를 보냈다면 본문 `event_id`와 같아야 한다. |
| 필수 필드 | `event_id`, event, `incident_id`가 필요하다. `display_id`는 사람이 읽는 표시 번호다. |
| 알림 종류 | `incident.created`, `incident.analyzed`, `incident.resolved`, `incident.metrics_final` |
| 중복 처리 | 수신 기록의 기본 키는 `event_id`다. 같은 ID가 도착하면 중복 저장하지 않고 `duplicate=true`로 응답한다. |

#### 최초 수신 응답 · HTTP 200

```json
{"received":true,"duplicate":false}
```

#### 2) 계정별 와치냥 권한 수정

```http
PUT /api/watch/settings/people/42/roles
Authorization: Bearer <ACCESS_TOKEN>
Content-Type: application/json

{"expected_roles":["WATCH_INFRA"],
 "roles":["WATCH_INFRA","WATCH_REPORT_AUTHOR"]}
```

관리자는 기존 권한 목록을 `expected_roles`에, 변경 후 전체 와치냥 권한을 roles에 넣는다. 두 관리자가 동시에 수정하면 `ROLES_CHANGED`(409)를 받을 수 있다. 이때 대상 계정을 다시 읽는다.

#### 성공 응답 발췌 · HTTP 200

```json
{"id":42,"is_active":true,"role_codes":["WATCH_INFRA","WATCH_REPORT_AUTHOR"]}
```

#### 3) 변경 이력 확인

```http
GET /api/watch/settings/audit?group=role&action=grant&page=1&size=20
```

응답의 items, total, `role_names`를 확인한다. group은 all, revision, approval, role을 지원한다. 날짜는 KST 기준 start와 end, 페이지 크기 size는 1–100이다.

## 4. 보고서 상태 전이와 API

문서 판의 status, 결재 요청의 status, 차수별 decision은 별도 필드다. 1차가 이관한 뒤에도 문서 판은 승인 대기 상태를 유지한다.

편집과 결재는 아래 POST 본문의 `kind` 또는 `action`으로 구분한다.

```http
POST /api/watch/reports/{report_no}/approval
GET  /api/watch/reports/{report_no}/approval
```

| 현재 상태 | 호출 API 또는 명령 | 허용 역할 | 전환 후 상태 | 주요 거절 코드 |
| --- | --- | --- | --- | --- |
| 전일분 준비 | 일일 예약 작업 | 시스템 | 000 초안 · draft | 작업 기록 확인 |
| 복구 확인 | POST final-report | 영역 + 작성자 | 000 초안 · draft | 403, 409 |
| 초안 000 | confirm | 작성자 | completed | 409, 422 |
| 작성 완료 | `save_working_version` | 작성자 | completed 유지 | 409, 422 |
| 미상신 확인본 | `delete_version` | 작성자 | 삭제 표시 · 번호 보존 | 403, 409 |
| 최신 작성 완료 | submit | 작성자 | `approval_pending` | 403, 409, 422 |
| 1차 대기 | decision / forward | 배정된 1차 | 2차 대기 · 판 유지 | 403, 409, 422 |
| 1차 대기 | decision / approve | 1차 + 전결권 | approved | 403, 409, 422 |
| 2차 대기 | decision / approve | 배정된 2차 | approved | 403, 409, 422 |
| 1차 · 2차 대기 | decision / reject | 현재 결재자 | rejected | 403, 409, 422 |
| 반려 | `save_working_version` | 작성자 | 새 판 completed | 409, 422 |
| 최종 승인 | GET pdf | PDF 권한자 | approved 유지 | 403, 404, 409 |

### 반려된 001판을 002판으로 재상신하는 예

반려 사유를 반영해 `mode=new`로 저장한다. 수정할 때와 다시 상신할 때 모두 직전 반려 요청의 UUID를 `previous_request_id`로 전달한다. 실제 다음 판 번호는 저장 응답의 `revision_no`를 사용한다.

```json
{
  "kind":"submit", "revision_no":2, "approver":"first", "approver_id":21,
  "previous_request_id":"10000000-0000-4000-8000-000000000001"
}
```

> **상태를 갱신하는 순서**
>
> 편집 명령은 편집 상태를, 상신·결정은 결재 상태를 반환한다. 작업 뒤 상세·결재·버전 목록을 새로 조회한다. 최초본과 반려된 판, 반려 사유는 이력에서 확인한다.

## 5. 오류 코드

먼저 HTTP 상태로 처리 방향을 고른다. 같은 상태에서도 code와 detail을 함께 읽고, 문의할 때는 `request_id`를 사용한다.

| HTTP | 대표 code | 발생 상황 | 클라이언트 처리 |
| --- | --- | --- | --- |
| 400 | `OPS_PAYLOAD_INVALID` | 알림 형식 또는 ID가 잘못됨 | 본문과 헤더의 이벤트 ID를 확인한다. |
| 401 | `UNAUTHORIZED` | 로그인이 필요하거나 세션이 만료됨 | 갱신 후 한 번 재요청한다. 실패 시 로그인한다. |
| 401 | `OPS_SIGNATURE_INVALID` | OPS 서명 또는 시각 불일치 | 전송 설정과 시계 동기화를 확인한다. |
| 403 | `FORBIDDEN` | 문서 배정·역할·전결권 부족 | 해당 계정의 역할과 현재 차수를 확인한다. |
| 404 | `NOT_FOUND` | 사건, 보고서 또는 최종 승인본을 찾을 수 없음 | 번호와 조회 가능한 승인본 목록을 확인한다. |
| 409 | `CONFLICT` | 판 변경, 중복 처리 충돌, 복구 근거 불일치 | 최신 상태와 본문을 다시 조회한다. |
| 409 | `ROLES_CHANGED` | 저장 직전에 기존 권한이 바뀜 | 권한 목록을 다시 읽는다. |
| 422 | `VALIDATION_ERROR` | 요청 형식이나 필드 범위 오류 | errors의 field와 message를 보고 수정한다. |
| 422 | `UNPROCESSABLE_ENTITY` | 검토 표시·반려 사유 누락, 잘못된 인용 | 업무 입력을 보완한다. |
| 429 | 로그인 제한 등 업무별 코드 | 연속 실패 등 요청 제한 | Retry-After가 있으면 지정 시간만큼 기다린다. |
| 500 | `INTERNAL_ERROR` | 예상하지 못한 서버 오류 | 요청 ID를 기록하고 처리 상태를 확인한다. |
| 502 | `BAD_GATEWAY` | 긴급 초안 분석 실패 | 사건의 분석 이력을 확인하고 같은 입력으로 재시도한다. |
| 503 | `SERVICE_UNAVAILABLE` | DB 조회, 저장, 분석 설정 오류 | 의존 서비스 상태를 확인한다. 예시 데이터로 전환하지 않는다. |

DB 준비 검사 실패는 `DB_UNAVAILABLE`, OPS 수신 설정 누락은 `OPS_NOTIFY_DISABLED`를 반환할 수 있다. 승인본 PDF 요청의 감사용 코드와 응답 본문의 HTTP 기반 code는 구분한다.

### 승인본 판 번호 불일치 예시 · HTTP 409

```json
{"detail":"최종 승인된 판을 다시 확인해 주세요.","code":"CONFLICT",
 "request_id":"sample-409"}
```

[보고서 라우터](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/0ae691549daabeb640d1f04b6feca402702b62fd/backend/app/features/watch_reports/router.py) · [사건 생성](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/0ae691549daabeb640d1f04b6feca402702b62fd/backend/app/features/watch_reports/incidents.py) · [결재 조건](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/0ae691549daabeb640d1f04b6feca402702b62fd/backend/app/features/watch_reports/approval.py) · [OPS 수신](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/0ae691549daabeb640d1f04b6feca402702b62fd/backend/app/features/watch/ops_notify.py) · [테스트](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/0ae691549daabeb640d1f04b6feca402702b62fd/backend/tests/features)

## 6. 변경 이력

| 버전 | 일자 | 구분 | 변경 내용 | 영향 과정 |
| --- | --- | --- | --- | --- |
| v1.0 | 2026-12-24 | 보완 | 업무 경로·권한·결재 전이·오류를 정리했다. | 풀스택·인프라·보안 |

경로, 요청 필드, 권한 또는 오류 처리를 변경하면 인프라·보안 과정과 변경 이력을 공유한다.
