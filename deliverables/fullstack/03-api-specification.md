# 와치냥 API 명세서

**문서 버전 v1.2** · 2026-12-25 · TEAM 1 새벽배송 · 풀스택 · [`main` 기준 커밋 `ff3a6f8`](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/commit/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a)

운영 지표와 로그 조회부터 AI 초안 생성, 검토와 결재, 승인본 PDF 다운로드까지의 요청과 응답을 다룬다.

[서비스 요구사항 정의서](./01-service-requirements.md) · [서비스 코드 저장소 안내서](./02-repository-guide.md)

## 1. API 개요

| 항목 | 내용 |
| --- | --- |
| 프로젝트 · 팀명 | 와치냥(WatchNyang) / TEAM 1 새벽배송 · 풀스택 |
| Base URL | [http://localhost:8000](http://localhost:8000) · 표에는 `/api`를 포함한 전체 경로를 기재했다. |
| 인증 방식 | 사용자 요청은 JWT Bearer, 세션 갱신은 HttpOnly 쿠키, OPS 알림은 서명으로 확인한다. |
| 명세서 링크 | [제출용 OpenAPI JSON](./assets/openapi.json) · [로컬 Swagger UI](http://localhost:8000/docs) |
| 문서 버전 | v1.2 · 2026-12-25 · SERVICE `ff3a6f8` · OpenAPI 3.1.0 |

[Swagger UI](http://localhost:8000/docs) · [OpenAPI JSON](http://localhost:8000/openapi.json) · [API 라우터](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app/api.py) · [인증과 오류 처리](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app/core/exceptions.py)

직접 호출할 때는 기본 포트 8000을 사용한다. 웹 브라우저는 `/api` 요청을 전체 컨테이너 실행 시 Nginx(8080), 로컬 개발 시 Next.js(3000)를 통해 전달한다. `/health`와 `/health/ready`는 백엔드에서 직접 확인한다.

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
| 세션 갱신 | `POST /api/auth/refresh`에서 브라우저가 `meerkit_refresh` 쿠키를 보낸다. 세션을 복원할 수 없으면 웹에서 `/login`으로 이동한다. |
| 보고서 작업 | 서버가 현재 계정과 문서 배정으로 역할을 정한다. 요청에 결재자 역할을 임의로 넣지 않는다. |
| 예시 읽기 | 예시에는 가상 사건과 ID를 사용했다. “발췌”로 표시한 응답은 설명에 필요한 필드만 담았다. |

> **명세 범위** · 제출용 파일은 공통 경로 62개, 메서드별 작업 68개를 다룬다. 로컬 FastAPI 문서는 관리자 별칭 4개를 포함해 66개 경로, 72개 작업이다. 제출용 파일에는 서버가 동적으로 구성하는 응답 필드와 인증·오류 조건도 보완했다.

## 2. API 목록

### 업무 API · 19개

로그인한 계정의 역할과 문서 배정이 조회 범위를 결정한다. 사건 번호는 `number`, 보고서 번호는 `report_no`로 표기한다.

#### 종합 현황 · 사건과 로그

| Method | Endpoint | 기능 | 필요 권한 |
| --- | --- | --- | --- |
| `GET` | `/api/watch/dashboard` | 종합 현황 항목 조회 | 로그인 · 사건은 영역 권한 필요 |
| `GET` | `/api/watch/dashboard/reports` | 홈 보고서 진행 현황과 일일 보고서 누락 여부 | 로그인 · 문서별 |
| `GET` | `/api/watch/logs` | 로그 검색과 건수 | 영역 권한 |
| `GET` | `/api/watch/incidents/{number}` | 사건과 복구 근거 | 영역 권한 |
| `POST` | `/api/watch/incidents/{number}/final-report` | 긴급 최종보 생성 | 영역 권한과 작성자 |

#### 보고서 · 버전 · 결재 · PDF

| Method | Endpoint | 기능 | 필요 권한 |
| --- | --- | --- | --- |
| `GET` | `/api/watch/reports` | 보고서별 최신 열람 가능 판과 작성자 | 로그인 · 문서별 |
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

- **영역 조회**는 인프라 `WATCH_INFRA`, 보안 `WATCH_SECURITY`, 두 영역을 조회할 수 있는 관리자 `MASTER`로 구분한다. `area=all`은 계정에 허용된 영역으로 제한된다.
- **긴급 초안 생성**에는 해당 영역의 조회 권한과 `WATCH_REPORT_AUTHOR`가 모두 필요하다.
- **결재**에는 해당 판의 배정과 차수별 권한(`WATCH_REPORT_FIRST`, `WATCH_REPORT_FINAL`)이 모두 필요하다. 1차 전결은 `WATCH_REPORT_FIRST_FINALIZE`도 필요하다. 관리자 역할만으로 결재할 수 없다.

> **읽기와 내려받기**
>
> 승인본 목록은 `can_read`와 `can_download`를 별도로 반환한다. 상세는 해당 판의 상신자와 실제 승인·이관한 사람이 열람한다. PDF는 해당 판 작성자, 실제 승인·이관한 사람과 관리자가 받을 수 있다. 결재선에 참여하지 않은 관리자는 `can_read=false`, `can_download=true`일 수 있다.

### 통합 API 조회 · 8개

모두 와치냥 사용자 인증이 필요하며 관리자(`MASTER`)는 두 영역을 조회할 수 있다. 표에서 인프라는 `WATCH_INFRA`, 보안은 `WATCH_SECURITY`다.

| Method | Endpoint | 기능 | 필요 권한 |
| --- | --- | --- | --- |
| `GET` | `/api/watch/ops/metrics` | 1시간·24시간 HTTP 지표 | 인프라 또는 보안 |
| `GET` | `/api/watch/ops/logs` | 서비스 로그와 다음 페이지 커서 | 인프라 |
| `GET` | `/api/watch/ops/events` | 영역별 이벤트와 사건 번호 | 요청 영역 권한 |
| `GET` | `/api/watch/ops/traces/{trace_id}` | 요청의 처리 구간과 지연 시간 | 인프라 |
| `GET` | `/api/watch/ops/incidents` | 기준일의 인프라 장애 목록 | 인프라 |
| `GET` | `/api/watch/ops/incidents/{identifier}` | 장애 정보·영향 지표·요청 트레이스 | 인프라 |
| `GET` | `/api/watch/ops/daily/{day}` | 담당 영역별 일일 요약과 요청 경로 | 인프라 또는 보안 |
| `GET` | `/api/watch/ops/daily/{day}/metrics` | 서비스 DB에 보존한 일일 HTTP 지표 | 인프라 또는 보안 |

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

꺾쇠 안의 값은 설명용 변수다. 아이디로 로그인하며 갱신 쿠키는 응답 헤더에서 설정한다. `GET /api/auth/me`는 호환용 경로다. 새 화면은 `GET /api/users/me`를 사용한다. 로그인 성공 후 `/watch`와 그 하위 경로만 복귀 주소로 허용하며 검색 조건과 해시를 유지한다. 복귀 주소가 없거나 허용 범위를 벗어나면 `/watch`를 연다. 이 동작은 프론트엔드가 처리한다.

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

로컬에서만 `/api/watch/settings/people` 계열의 GET 3개와 PUT 1개에 `/api/watch-demo/settings/people` 접두사의 별칭을 제공한다. 별칭도 관리자 권한이 필요하다. `GET /metrics`는 OpenAPI 목록 밖의 모니터링 경로다. 문서 경로는 `API_DOCS_ENABLED` 설정에 따른다.

## 3. 주요 API 상세

전날분은 별도 일일 작업이 생성한다. 이 장의 HTTP 생성 요청은 사람이 사건 상세에서 시작하는 긴급 최종보에 해당한다.

### 3-1. 대상 사건과 로그 확인

사건 상세의 `{number}`에는 화면에 표시되는 사건 번호를 넣는다. 신규 인프라·보안 번호는 각각 `INF-YYYYMMDD-NNN`, `SEC-YYYYMMDD-NNN`이며 순번은 세 자리다. 기존 `INC-` 번호도 조회할 수 있다. DB 내부의 `wn_log.incident.id`는 이 경로에 사용하지 않는다.

```http
GET /api/watch/dashboard?incidents_date=2026-12-20
GET /api/watch/logs?area=infrastructure&incident=INF-20261220-001&page=1
GET /api/watch/incidents/INF-20261220-001
Authorization: Bearer <ACCESS_TOKEN>
```

| 요청 | 매개변수와 응답 |
| --- | --- |
| 현황 | `metrics_date`, `incidents_date`, `collection_date`, `collection_overview=true` 중 하나만 지정한다. 생략하면 수집 개요를 반환한다. 날짜는 YYYY-MM-DD를 쓴다. |
| 로그 | `area`는 `all`, `infrastructure`, `security` 중 하나다. `q`, `level`, `incident`로 검색한다. 기간은 `start_date`와 `end_date`를 함께 보내며 시작일이 종료일보다 늦으면 422다. `page`는 1~10,000이며 페이지당 25건이다. |
| 응답 구분 | 사건 현황은 `open_incidents`와 `completed_incidents`, 로그는 items, incidents, total, `page_size`를 반환한다. 영역을 벗어난 조회는 403이다. |

#### 수집 결과 확인 · GET /api/watch/dashboard?collection_overview=true

로그인한 계정으로 조회한다. `target_date`는 한국 시각 기준 전날, `basis_date`는 집계가 완료된 가장 최근 기준일이다. 완료 이력이 없으면 `basis_date`는 `null`이다. 아래 예시는 설명용 가상 응답이다.

```json
{
  "basis_date": "2026-12-24",
  "target_date": "2026-12-24",
  "status": "complete",
  "collections": [
    {"target": "infrastructure", "status": "complete", "count": 0, "last_received_at": null},
    {"target": "security", "status": "complete", "count": 0, "last_received_at": null},
    {"target": "security_incident", "status": "complete", "count": 0, "last_received_at": null}
  ]
}
```

| 수집 개요 `status` | 응답 해석 | 화면과 후속 처리 |
| --- | --- | --- |
| `scheduled` · `waiting` · `running` | 각각 08:30 전, 조회 대기, 수집 중이다. `collections`는 빈 배열이다. | 완료 전에는 이전 기준일과 대상일을 구분한다. |
| `complete` | 대상일 집계가 완료됐다. 보안·인프라의 `count: 0`도 유효하다. | 조회 완료로 표시한다. 초안 생성은 보고서 목록에서 별도로 확인한다. |
| `check` | 영역별 집계가 불충분하거나 수집 완료를 확인할 수 없다. | 확인 필요로 표시한다. 개별 행이 `check`이면 건수가 0이어도 정상 0건으로 판단하지 않는다. |
| `failed` | 수집이 실패했다. `collections`는 빈 배열이고 이전 완료 기준일이 유지될 수 있다. | 조회 실패로 표시한다. 비어 있는 배열을 0건으로 변환하지 않는다. |

수집이 실패해도 개요 조회 자체가 성공하면 HTTP 200과 `status: failed`를 반환한다. 개요 자체를 읽지 못한 DB 장애는 HTTP 503이다. 각 행의 `count: null`은 건수 미확인, `last_received_at: null`은 마지막 수신 시각이 없음을 뜻한다. `security_incident`는 별도 보안 사건 수다. 보고서 생성에 필요한 이벤트 두 영역은 `infrastructure`와 `security`다.

#### 사건 상세 응답 발췌 · HTTP 200

```json
{
  "incident_id":"INF-20261220-001", "domain":"infrastructure",
  "status":"resolved", "resolved_at":"2026-12-20T15:03:00+09:00",
  "recovery_confirmed":true, "report":null, "blocked_reason":null
}
```

기존 보고서가 없으면 `report=null`이다. 이미 생성됐다면 열람 가능 여부에 따라 `{"report_no":"…"}` 또는 `{"report_no":null}`을 반환한다. `blocked_reason`은 생성할 수 없는 이유를 나타낸다. 보고서 생성 전 작성자에게는 본인이 요청한 최근 시도의 `analysis` 정보가 있을 수 있다.

### 3-2. 보고서 000판 생성

#### 긴급 최종보 · 작성자 요청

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

**재시도** 시 `?retry_only=true`를 붙이면 최초 입력을 다시 사용한다. 저장 입력이 없거나 조회 환경·복구 근거가 달라지면 409를 반환한다. 보고서가 이미 있고 열람 권한이 있으면 재시도 요청에도 `existing`을 반환한다.

#### 일일 종합 보고서 · 예약 작업

일일 초안 생성은 워커가 담당한다. 별도의 생성용 HTTP 경로는 없다. 운영 데이터와 OPS 조회 토큰을 함께 사용할 때 00:10 KST에 전날 HTTP 지표를 저장한다. 08:30에 전날 발생한 `maemusae-api` 이벤트를 조회해 `environment=production`이고 원본 시스템이 당일 08:30까지 수신한 건만 저장한다. 원본 수신 시각과 서비스 적재 시각은 따로 보존한다.

| 워커 내부 오류 | 실패 조건 |
| --- | --- |
| `OPS_DAILY_METRICS_MISSING` | 최초 수집 시 기준일 HTTP 지표가 없다. |
| `OPS_EVENT_PERIOD` · `OPS_EVENT_SCOPE` | 응답 기간이 요청과 다르거나 서비스·발생 시각이 조회 범위를 벗어났다. |
| `OPS_EVENT_CURSOR` · `OPS_EVENT_INCOMPLETE` | 커서가 유효하지 않거나 마지막 페이지의 총건수와 필터 적용 전 고유 이벤트 수가 다르다. |
| `OPS_EVENT_NOT_STORED` | 저장 대상이었던 이벤트 ID와 영역을 서비스 DB에서 확인할 수 없다. |

위 코드는 [이벤트 조회](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app/features/ops/collection.py)와 [일일 보고서 워커](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app/features/watch_reports/daily_report.py)의 내부 오류다. 실패한 회차의 부분 적재를 취소하고 분석을 시작하지 않는다. HTTP 클라이언트는 수집 개요의 `failed`를 확인한다.

시범 데이터 또는 토큰 미설정 환경에서는 기존 기록을 읽는다. 빈 영역의 수집 완료를 확인할 수 없으면 `check`로 보류한다. 정상 조회된 0건은 분석 대상에 포함한다. 분석 재시도에는 고정된 입력을 사용하며 최초 시도를 포함해 1분 간격으로 최대 3회 분석한다.

**근거 확인** · 로그는 `L`, 집계 지표는 `M`으로 시작하는 내부 참조 코드를 쓴다. 개별 로그가 없는 날에는 지표만 인용할 수 있다. `GET /api/watch/reports/{report_no}` 응답의 `evidence[]`에서 0건인 영역은 `source_type=metric_aggregate`, `source_id=wn_log.daily_metric.id`로 연결한다. 해당 근거를 조회할 수 있으면 `detail.metric_name`은 `event_count`이며 값은 0이다. 작성 담당자가 결재 완료 전에 조회하는 `GET /api/watch/reports/{report_no}/analysis`의 `original.logs`는 빈 배열일 수 있다.

**모델 연결**은 일일·긴급 초안 모두 서버의 `LLM_PROVIDER=openai`, `OPENAI_API_KEY`, `LLM_MODEL`을 사용한다. `LLM_BASE_URL`을 설정하면 해당 OpenAI 호환 주소로 요청한다. 비워 두면 기본 주소를 사용한다. 클라이언트 요청에는 모델 주소나 키를 넣지 않는다.

### 3-3. 보고서 목록과 작성자

| 요청 | 응답과 사용처 |
| --- | --- |
| `GET /api/watch/reports` | 열람 가능한 판 중 보고서별 최신 판을 반환한다. 일일 보고서를 먼저, 긴급 보고서는 사건 날짜·순번 내림차순으로 표시한다. |
| `GET /api/watch/dashboard/reports?daily_date=2026-12-20` | 홈의 보고서 목록과 `daily_missing`을 반환한다. 날짜는 해당 일일 보고서의 존재 확인에 쓰며 목록을 그 날짜로 제한하지 않는다. 날짜를 생략하면 `daily_missing=null`이다. |
| `GET /api/watch/reports/approved` | 최종 승인된 판 중 열람 또는 PDF 권한이 있는 항목만 반환한다. 승인 시각과 두 권한을 각각 확인한다. |

**보고서 메뉴 응답 예시 · HTTP 200**

```json
{
  "reports": [
    {
      "report_no": "RPT-D-20261220",
      "kind": "daily",
      "report_date": "2026-12-20",
      "revision_no": 0,
      "title": "2026-12-20 일일 종합 보고서",
      "status": "draft",
      "report_stage": null,
      "created_at": "2026-12-21T08:31:00+09:00",
      "author_name": "시스템",
      "pending_step": null,
      "resubmitted": false,
      "my_task": null
    }
  ]
}
```

- `author_name`은 **보고서 메뉴 목록**에만 포함된다. AI·시스템 판은 `"시스템"`, 사람이 저장한 판은 그 판의 작성자 이름이다. 이름이 없거나 계정이 삭제됐으면 `null`이며 화면에는 ‘—’로 표시한다. 홈 목록과 승인본 목록에는 이 필드가 없다.
- `revision_no`는 정수이고 화면에는 세 자리로 표시한다. 제목을 누르면 `report_no`로 상세를 요청한다. 목록에 본문과 내부 판 UUID는 포함되지 않는다.
- `pending_step`은 대기 차수(1 또는 2)이며 대기가 없으면 `null`이다. `my_task`는 본인이 결재할 때 `approve`, 반려본을 수정할 때 `revise`, 그 밖에는 `null`이다.

### 3-4. 보고서 검토와 상신

아래 POST 요청은 같은 경로를 사용한다. kind 필드로 작업을 구분하며 역할은 로그인한 계정에서 결정한다.

```http
GET  /api/watch/reports/RPT-I-INF-20261220-001
GET  /api/watch/reports/RPT-I-INF-20261220-001/approval
POST /api/watch/reports/RPT-I-INF-20261220-001/approval
Content-Type: application/json
```

| 조회 경로의 끝부분 | 주요 응답과 조건 |
| --- | --- |
| `/{report_no}` | `report`는 본문과 별첨, `evidence`는 인용 근거다. 해당 판의 업무 권한이 없으면 `workflow`는 `null`일 수 있다. |
| `/{report_no}/versions` | `versions[]`에는 열람 가능한 판이 최신순으로 담긴다. 삭제한 판은 번호, 생성·삭제 시각, `deleted`, `can_delete`만 남는다. |
| `/{report_no}/analysis` | 승인 전 작성자가 000판의 분석 시도(`attempts`), 입력 기록(`original.logs`), 인용 근거(`evidence`)를 읽는다. 모델 요청 원문과 프롬프트는 제공하지 않는다. |
| `/{report_no}/approval` | `actor`, `latest_revision`, `requests`, `candidates`, `can_submit`을 확인한다. 1차 담당자는 `first_stage_review.can_finalize`로 전결 가능 여부를 확인한다. |

아래 번호와 ID는 가상 값이다. 모든 편집·결재 요청은 `POST /api/watch/reports/{report_no}/approval`에 JSON 본문으로 전송한다.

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

#### 3) 미상신 판 삭제

```json
{"kind":"delete_version","revision_no":2}
```

삭제는 독립적인 예시다. 현재 사용자가 작성했고 한 번도 상신하지 않은 작성 완료본만 삭제할 수 있다. `000`판과 결재 이력이 있는 판은 삭제할 수 없다. 삭제한 번호는 재사용하지 않으며 저장에 성공하면 편집 상태를 반환한다.

#### 4) 1차 결재 요청

```json
{"kind":"submit","revision_no":1,"approver":"first","approver_id":21}
```

`GET /api/watch/reports/{report_no}/approval` 응답의 candidates에서 활성 1차 결재자 ID를 고른다. 후보가 한 명이면 ID를 생략할 수 있다. 성공 시 HTTP 200과 결재 상태가 돌아오고 `latest_revision.status`는 `approval_pending`이 된다.

### 3-5. 결재 처리와 승인본 다운로드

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

반려할 때는 `action=reject`와 공백을 제외하고 내용이 있는 사유(`reason`, 최대 1,000자)가 필요하다. 다음은 2차 승인 대신 반려하는 경우다.

```json
{
  "kind":"decision", "request_id":"10000000-0000-4000-8000-000000000001",
  "step_no":2, "action":"reject", "reviewed":true,
  "reason":"복구 확인 시각을 명시해 주세요."
}
```

같은 결정을 반복해도 중복 저장하지 않는다. 처리한 단계에 다른 결정을 보내면 409를 반환한다.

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

### 3-6. 운영 연계와 권한 관리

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
| 요청 인증 | `X-Watchnyang-Timestamp`는 초 단위 Unix 시각이다. `X-Watchnyang-Signature`에는 시각, 마침표, 원본 본문 바이트를 순서대로 연결해 계산한 HMAC-SHA256 서명을 `sha256=` 접두사와 함께 보낸다. 허용 시차는 300초다. 선택 헤더 `X-Watchnyang-Event-Id`를 보냈다면 본문 `event_id`와 같아야 한다. |
| 필수 필드 | `event_id`, event, `incident_id`가 필요하다. `display_id`는 사람이 읽는 표시 번호다. |
| 알림 종류 | `incident.created`, `incident.analyzed`, `incident.resolved`, `incident.metrics_final` |
| 중복 처리 | 수신 기록의 기본 키는 `event_id`다. 같은 ID가 도착하면 중복 저장하지 않고 `duplicate=true`로 응답한다. |

#### 최초 수신 응답 · HTTP 200

```json
{"received":true,"duplicate":false}
```

수신 성공은 `wn_alert_receipt`에 알림을 기록했다는 뜻이다. 이 요청은 전날 이벤트 수집이나 보고서 생성을 시작하지 않는다. 아래 3-7절의 조회는 와치냥 서버가 OPS에 요청하는 별도 흐름이다.

#### 2) 계정별 와치냥 권한 수정

```http
PUT /api/watch/settings/people/42/roles
Authorization: Bearer <ACCESS_TOKEN>
Content-Type: application/json

{"expected_roles":["WATCH_INFRA"],
 "roles":["WATCH_INFRA","WATCH_REPORT_AUTHOR"]}
```

관리자는 `GET /api/watch/settings/people`에서 편집을 시작할 때 읽은 `role_codes`를 `expected_roles`에, 변경 후 전체 와치냥 권한을 `roles`에 넣는다. 공통 계정 역할을 관리하는 `/api/users/{user_id}/roles`와 구분한다. 두 관리자가 동시에 수정하면 `ROLES_CHANGED`(409)를 받을 수 있다. 이때 대상 계정을 다시 읽는다.

#### 성공 응답 발췌 · HTTP 200

```json
{"id":42,"is_active":true,"role_codes":["WATCH_INFRA","WATCH_REPORT_AUTHOR"]}
```

#### 3) 변경 이력 확인

```http
GET /api/watch/settings/audit?group=role&action=grant&page=1&size=20
```

응답의 items, total, `role_names`를 확인한다. group은 all, revision, approval, role을 지원한다. 날짜는 KST 기준 start와 end, 페이지 크기 size는 1–100이다.

### 3-7. 운영 지표·로그·트레이스 조회

클라이언트는 와치냥의 `/api/watch/ops` 아래 경로에 사용자 Bearer 토큰을 보낸다. 백엔드가 `OPS_API_BASE_URL`과 `OPS_API_FULLSTACK_TOKEN`을 사용해 OPS를 호출한다. 서버용 토큰은 브라우저에 전달하지 않는다. 저장 로그 검색(`/api/watch/logs`)과 통합 API 조회는 데이터 출처와 검색 조건이 다르다.

#### 1) 요청 조건과 HTTP 200 응답

| GET 경로의 끝부분 | 입력 | 주요 응답 |
| --- | --- | --- |
| `/metrics` | `hours=1`(기본) 또는 `24`. 현재 UTC 시각의 분 단위 경계까지 각각 60초·300초 간격 | `total`, `series[]`, `step_sec`, `expired`, `login_failures`. 경로별 원자료 `routes`는 제외한다. |
| `/logs` | `start`, `end` 필수. 최대 24시간. 선택값 `severity`는 DEBUG·INFO·WARN·ERROR·CRITICAL 중 하나 | `logs[]`, `expired`, `next_cursor`. 본문·임의 속성·예외 스택을 제외한다. |
| `/events` | `start`, `end`, `area` 필수. 최대 31일. 영역은 `infrastructure` 또는 `security`이며 `event_name=auth.login_failed`는 보안만 가능 | `total`, `events[]`, `next_cursor`. 각 행에는 `received_at`, 해당 영역의 `incident_ids`, `event`가 있다. |
| `/traces/{trace_id}` | 소문자 16진수 32자리 | `trace_id`, `spans[]`. 처리 구간별 상위 ID·서비스·시작 시각·소요 시간·상태를 제공한다. |
| `/incidents` | 쿼리 `day=YYYY-MM-DD` 필수 | 인프라 장애 배열. 표시 번호가 없거나 `INF-`로 시작하는 항목을 반환한다. |
| `/incidents/{identifier}` | 목록의 `incident_id`인 소문자 16진수 12자리. 화면의 사건 번호나 DB의 UUID를 넣지 않는다. | `incident`, `metrics`, `traces`. 영향 지표 상태는 `in_progress` 또는 `final`이다. |
| `/daily/{day}` | 경로에 기준일 `YYYY-MM-DD` | 인프라에는 `incidents`와 `traces`, 보안에는 `security`를 반환한다. 두 권한 보유자와 관리자는 세 필드를 모두 받는다. |
| `/daily/{day}/metrics` | 경로에 기준일 `YYYY-MM-DD` | 서비스 DB의 `wn_log.daily_http_summary`에서 읽는다. 저장 행이 없으면 HTTP 200과 JSON `null`을 반환한다. 이 응답으로 보안·인프라 이벤트 건수나 워커 실행 여부를 판단할 수 없다. |

로그와 이벤트의 시각은 시간대를 포함해야 하며 `start < end`여야 한다. 다음 페이지를 읽을 때만 `next_cursor` 값을 쿼리 `cursor`(1~2,048자)에 넣는다. `null`이면 마지막 페이지다.

#### 2) 서비스 로그 조회 예시

```http
GET /api/watch/ops/logs?start=2026-12-20T00:00:00Z&end=2026-12-20T01:00:00Z&severity=ERROR
Authorization: Bearer <ACCESS_TOKEN>
```

**HTTP 200 · 가상 로그 한 건**

```json
{
  "start": "2026-12-20T00:00:00Z",
  "end": "2026-12-20T01:00:00Z",
  "next_cursor": null,
  "expired": false,
  "logs": [
    {
      "log_id": "10001",
      "time": "2026-12-20T00:12:30Z",
      "severity": "ERROR",
      "logger": "example.api",
      "request_id": "sample-request-01",
      "trace_id": "00000000000000000000000000000001"
    }
  ]
}
```

`trace_id`가 있으면 해당 ID로 트레이스를 조회한다. `expired=true`는 보관 기간 경과를 뜻하므로 조회 기간 내 로그가 0건인 경우와 구분한다.

#### 3) 지표 해석과 감사 조건

- `total.requests=null`은 데이터 없음, `0`은 요청 없음이다. 두 경우 모두 `error_rate=null`이다. 비율 `0.0192`는 화면에서 1.92%로 표시한다.
- `login_failures`는 매무새의 `POST /api/auth/login` 401 응답 수다. 보안 영역의 연속 실패 탐지 이벤트 건수는 `/events`로 따로 조회한다.
- 성공 응답은 `Cache-Control: private, no-store`다. 백엔드는 같은 OPS 조회 결과를 프로세스 안에서 60초간 재사용한다. 지표 두 경로를 제외한 여섯 경로는 캐시를 사용해도 매번 감사 기록을 저장한 뒤 응답한다.
- 보고서에서 열어 본 장애·트레이스는 조회 시점의 참고 정보다. 조회로 보고서 본문, 인용 근거 또는 결재 상태가 바뀌지 않는다.

## 4. 보고서 상태 전이와 API

문서 판의 status, 결재 요청의 status, 차수별 decision은 별도 필드다. 1차가 이관한 뒤에도 문서 판은 승인 대기 상태를 유지한다.

편집과 결재는 아래 POST 본문의 `kind` 또는 `action`으로 구분한다.

```http
POST /api/watch/reports/{report_no}/approval
GET  /api/watch/reports/{report_no}/approval
```

| 현재 상태 | 호출 API 또는 명령 | 허용 역할 | 전환 후 상태 | 주요 거절 코드 |
| --- | --- | --- | --- | --- |
| 전일 수집 완료 · 정상 0건 포함 | 일일 예약 작업 | 시스템 | 분석·인용 검증 성공 시 000 초안 · draft | `check` 또는 `failed`이면 해당 회차 생성 보류·중단 |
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
| 400 | `OPS_EVENT_UNKNOWN` | 지원하지 않는 OPS 이벤트 | 3-6절의 알림 종류를 확인한다. |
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
| 503 | `SERVICE_UNAVAILABLE` | DB 조회·저장 실패 또는 긴급 보고서 분석 설정 오류 | DB 연결과 서버의 분석 제공자·키 설정을 확인한다. |
| 503 | `DB_UNAVAILABLE` | `/health/ready`의 DB 연결 실패 | DB 접속 대상과 상태를 확인한다. |
| 503 | `OPS_NOTIFY_DISABLED` | OPS 수신 설정 누락 | 서버의 `WEB_NOTIFY_SECRET` 설정 여부를 확인한다. |

### 통합 API 조회 오류

| HTTP | 코드 | 클라이언트 처리 |
| --- | --- | --- |
| 404 | `OPS_NOT_FOUND` | 원본에 기록이 없다. 식별자나 날짜를 확인한다. |
| 422 | `OPS_WINDOW`, `OPS_FILTER`, `OPS_INVALID_QUERY` | 기간, 보안 전용 필터 또는 원본 API의 조회 조건을 고친다. 필수값·자료형 오류는 `VALIDATION_ERROR`다. |
| 502 | `OPS_AUTH`, `OPS_FORBIDDEN` | 원본의 401·403은 서버 인증 또는 네트워크 허용 문제다. 사용자 세션을 갱신하지 않고 운영 담당자에게 알린다. |
| 502 | `OPS_RESPONSE`, `OPS_ERROR` | 원본 응답 형식·범위·식별자가 맞지 않거나 예상 외 상태가 왔다. 요청 ID로 확인한다. |
| 503 | `OPS_CONFIG`, `OPS_NETWORK`, `OPS_UNAVAILABLE` | 서버 설정, 통신 또는 원본 가용 상태를 확인한다. |
| 503 | `OPS_RATE_LIMIT` | 원본의 429 또는 외부 조회 한도에 도달했다. 잠시 후 재시도한다. |
| 503 | `OPS_AUDIT` | 감사 기록을 저장하지 못했다. 조회 내용을 표시하지 않고 저장 상태를 점검한다. |

### 보고서 생성·다운로드 오류

긴급 보고서 생성 시 분석 키가 없거나 제공자를 사용할 수 없으면 내부 오류가 `LLM_NOT_CONFIGURED` 또는 `AI_PROVIDER_UNAVAILABLE`이어도 HTTP 응답은 503과 `SERVICE_UNAVAILABLE`이다. PDF 감사 기록의 내부 코드도 응답 본문의 `code`와 구분한다.

### 승인본 판 번호 불일치 예시 · HTTP 409

```json
{"detail":"최종 승인된 판을 다시 확인해 주세요.","code":"CONFLICT",
 "request_id":"sample-409"}
```

[보고서 라우터](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app/features/watch_reports/router.py) · [사건 상세·긴급 초안](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app/features/watch_reports/incidents.py) · [결재 조건](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app/features/watch_reports/approval.py) · [OPS 수신](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app/features/watch/ops_notify.py) · [테스트](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/tests/features)

[통합 API 조회 라우터](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app/features/ops/router.py) · [OPS 응답 검증과 오류 변환](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app/features/ops/client.py) · [전날 지표 저장](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app/features/ops/daily.py) · [일일 보고서 생성](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app/features/watch_reports/daily_report.py)

[보고서 목록 응답](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app/features/watch_demo/home.py) · [목록 권한·작성자 테스트](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/tests/features/test_report_management.py) · [모델 설정 테스트](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/tests/features/test_ai_report.py) · [로그인 복귀 테스트](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/frontend/tests/login-return.test.mjs)

## 6. 변경 이력

| 버전 | 일자 | 구분 | 변경 내용 | 영향 과정 |
| --- | --- | --- | --- | --- |
| v1.2 | 2026-12-25 | 변경 | [SERVICE PR #29](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/29) 기준으로 수집 개요의 정상 0건·미확인·실패 응답, 워커 내부 오류 및 집계 근거를 보완했다. SERVICE `ff3a6f8`까지 HTTP 경로와 권한은 동일하다. | 풀스택·인프라·보안 |
| v1.1 | 2026-12-25 | 변경 | SERVICE `62db679` 기준으로 목록의 `author_name`, 결재·재시도 조건, 모델 연결과 오류 응답을 반영했다. OPS 조회 8개와 권한·감사·오류 변환을 추가해 공통 68개 작업을 수록했다. | 풀스택·인프라·보안 |
| v1.0 | 2026-12-24 | 보완 | 업무 경로·권한·결재 전이·오류를 정리했다. | 풀스택·인프라·보안 |

경로, 요청 필드, 권한 또는 오류 처리를 변경하면 인프라·보안 과정과 변경 이력을 공유한다.
