# 와치냥 서비스 코드 저장소 (README)

**문서 버전 v1.0** · 2026-12-24 · TEAM 1 새벽배송 · 풀스택 · [`main` 기준 커밋 `0ae6915`](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/commit/0ae691549daabeb640d1f04b6feca402702b62fd)

소스 코드, 로컬 실행, 역할별 사용 방법 및 검증 절차

[서비스 요구사항 정의서](./01-service-requirements.md) · [API 명세서](./03-api-specification.md)

## 1. 저장소 정보

**저장소 URL**  [https://github.com/saebyeok-baesong/SERVICE-watch-nyang](https://github.com/saebyeok-baesong/SERVICE-watch-nyang)

| 항목 | 내용 |
| --- | --- |
| 프로젝트 · 팀명 | 와치냥(WatchNyang) / TEAM 1 새벽배송 |
| 주요 브랜치 | main · 제출 기준 커밋 0ae6915 · 2026-12-24 확인 |
| 팀원 및 담당 | 풀스택은 웹·API·보고서·결재를 개발한다. 인프라는 수집·알림·배포를, 보안은 로그 규격·마스킹·위협 검증을 맡는다. |
| 개발 이력 | 서비스 저장소 [PR #7](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/7)부터 [PR #17](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/17)까지 DB, 계정, 조회, AI, 결재, 감사, PDF, 일일 작업, 시연 이관을 순서대로 반영했다. [PR #1](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/1)에서 OPS 알림 수신을 통합했다. |

[기준 커밋](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/commit/0ae691549daabeb640d1f04b6feca402702b62fd) · [백엔드](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/0ae691549daabeb640d1f04b6feca402702b62fd/backend) · [프론트엔드](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/0ae691549daabeb640d1f04b6feca402702b62fd/frontend) · [환경 예시 · 서버](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/0ae691549daabeb640d1f04b6feca402702b62fd/backend/.env.example) · [환경 예시 · 웹](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/0ae691549daabeb640d1f04b6feca402702b62fd/frontend/.env.example) · [공통 SPEC](https://github.com/saebyeok-baesong/SPEC-watch-nyang)

## 2. 서비스 소개

와치냥은 매무새의 운영 기록을 모아 일일 종합 보고서와 사건별 긴급 최종보를 작성한다. 담당자는 초안의 문장과 원본 로그 ID를 대조하고 수정본을 상신한다. 결재를 마치면 참여자가 승인본을 열람하고 권한에 따라 PDF로 내려받는다.

## 3. 기술 스택 및 디렉터리 구조

| 구분 | 사용 기술 | 주요 경로와 역할 |
| --- | --- | --- |
| 백엔드 | Python 3.12 · FastAPI | `backend/app/` 인증, 감사, 업무 API |
| 프론트엔드 | Next.js 16.4.6 · React 19 · TS | `frontend/src/app/watch/` 현황, 로그, 사건, 결재 |
| 데이터베이스 | PostgreSQL 17 · SQLAlchemy | `backend/alembic/` 테이블과 스키마 이력 |
| AI 모델 | OpenAI · gpt-4o-mini · LangChain | `backend/app/features/watch_reports/` 분석과 인용 검증 |

```text
SERVICE-watch-nyang/
  backend/    app/   alembic/   tests/   local_demo/   .env.example
  frontend/   src/app/watch/   src/meerkit/   public/   .env.example
  compose/    backend.env.example
  docker-compose.yml
  .github/workflows/
```

> **제출 기준**
>
> 지정 커밋의 라우터와 테스트를 기준으로 GitHub README의 초기 구현 설명을 보완했다.

## 4. 실행 방법

새 로컬 환경에서 DB만 Docker로 띄우고 백엔드와 프론트엔드는 각각 별도 터미널에서 실행한다.

### 1) 사전 준비와 코드 받기

Git, Docker Compose, Python 3.12와 uv, Node.js 22와 npm을 준비한다. 아래 명령은 제출 시점의 코드를 새 폴더에 받는다. 기존 환경 파일과 DB는 그대로 둔다.

```bash
git clone https://github.com/saebyeok-baesong/SERVICE-watch-nyang.git
cd SERVICE-watch-nyang
git switch --detach 0ae6915
cp -n backend/.env.example backend/.env
cp -n frontend/.env.example frontend/.env
```

### 2) 환경 변수

| 변수명 | 설명 | 로컬 예시 또는 설정 방법 |
| --- | --- | --- |
| `APP_ENV` | 서버 실행 환경 | `local` |
| `DATABASE_URL` | 서비스 DB 접속 정보 | `localhost:5432/watchnyang_service` |
| `TEST_DATABASE_URL` | 테스트 전용 DB | `watchnyang_service_test` |
| `JWT_SECRET_KEY` | 로그인 토큰 서명 | 직접 생성한 32자 이상 별도 값 |
| `AUDIT_HMAC_KEY` | 감사 기록 검증 | 서명 키와 다른 비밀값 사용 |
| `SEED_ADMIN_USER_ID` | 초기 관리자 로그인 ID | 관리용 가상 계정 ID 지정 |
| `SEED_ADMIN_PASSWORD` | 초기 관리자 비밀번호 | 로컬 .env에서만 지정 |
| `WATCH_LOG_DATASET` | 조회 데이터 구분 | 로컬 기본 demo, 운영 기본 production |
| `LLM_PROVIDER` / `LLM_MODEL` | 보고서 분석 제공자와 모델 | `openai / gpt-4o-mini` |
| `LLM_BASE_URL` | 보고서 모델 기본 주소 | 비워 두면 OpenAI 기본 주소 사용 |
| `OPENAI_API_KEY` | 실제 초안 생성 시 필요 | 서버 비밀 설정으로만 주입 |
| `WEB_NOTIFY_SECRET` | OPS 알림 서명 검증 | 미설정 시 수신 비활성 · 503 |
| `NEXT_PUBLIC_API_BASE_URL` | 브라우저의 API 경로 | `/api` |
| `API_PROXY_TARGET` | Next.js 프록시 전달 주소 | `http://localhost:8000` |

마지막 두 변수는 `frontend/.env`에, 나머지는 `backend/.env`에 설정한다. DB 예시는 접속 대상만 표시했다. 전체 드라이버 형식은 각 `.env.example`을 참고한다. 실제 키와 인증 정보는 Git에 올리지 않는다.

### 3) PostgreSQL 준비 · 저장소 루트

```bash
docker compose up -d --wait db
docker compose exec -T db createdb -U starter watchnyang_service
```

기본 Compose는 starter DB를 만든다. 두 번째 명령은 `watchnyang_service`가 없을 때 한 번만 실행한다. 5432 포트를 바꾸면 두 DB 접속 설정의 포트도 일치시킨다.

터미널마다 저장소 루트에서 시작한다. 마이그레이션과 계정 설정은 웹 서버를 실행하기 전에 끝낸다.

### 4) 백엔드 · 터미널 A

```bash
cd backend
uv sync --locked
uv run alembic upgrade head
uv run alembic current
uv run python -m app.users.seed
uv run uvicorn app.main:app --reload --port 8000
```

이 버전의 최신 마이그레이션은 0009_wn_alert_receipt다. 초기 관리자 생성은 `SEED_ADMIN_USER_ID`, `SEED_ADMIN_EMAIL`, `SEED_ADMIN_PASSWORD` 설정을 사용한다. 기존 계정의 비밀번호는 그대로 유지한다.

### 5) 프론트엔드 · 터미널 B

```bash
cd frontend
npm ci
npm run dev
```

[로그인 화면](http://localhost:3000/login) · [종합 현황](http://localhost:3000/watch) · [Swagger UI](http://localhost:8000/docs) · [OpenAPI JSON](http://localhost:8000/openapi.json)

### 6) 실행 확인 · 터미널 C

```bash
curl -sS http://localhost:8000/health
curl -sS http://localhost:8000/health/ready
```

| 경로 | 정상 응답 예시 | 점검 방법 |
| --- | --- | --- |
| `/health` | `{"status":"ok"}` | 프로세스 생존 확인. 설정에 따라 commit을 추가로 반환한다. |
| `/health/ready` | `{"status":"ok","database":"ok"}` | DB 조회까지 확인한다. 503이면 DB 이름·포트·연결을 확인한다. |

## 5. 서비스 사용 방법

가상 계정 세 개를 가입시킨 뒤 관리자가 설정에서 아래 역할을 부여한다. 상신자와 두 결재자는 서로 다른 계정을 쓴다.

| 테스트 계정 발급 방법 | 부여할 역할 |
| --- | --- |
| 가입한 가상 작성자 | `WATCH_REPORT_AUTHOR` + `WATCH_INFRA` 또는 `WATCH_SECURITY` |
| 1차 결재용 가상 계정 | `WATCH_REPORT_FIRST`. 전결 시험 시 `WATCH_REPORT_FIRST_FINALIZE` 추가 |
| 2차 결재용 가상 계정 | `WATCH_REPORT_FINAL` |

> **데이터 준비**
>
> 신규 DB에 가상 기록은 자동으로 채워지지 않는다. 합성 자료는 별도 시연 DB에 준비한다.

화면은 제출 기준 프론트엔드를 가상 계정과 합성 API 응답으로 실행해 캡처했다. 각 장면은 독립된 실습 예시다.

### 1) 보고서 목록에서 상태 확인

일일 종합 탭에서 문서 번호와 판을 확인한다. 승인본에는 PDF 다운로드가 표시된다.

![보고서 화면](./assets/01-report-list.png)

### 2) 복구된 사건에서 긴급 최종보 생성

복구 시각과 성공 근거를 확인하고 ‘긴급 최종보 000판 생성’을 누른다.

![사건·장애 상세 화면](./assets/02-incident.png)

이미 보고서가 있으면 기존 문서를 연다. AI 분석이 실패하면 분석 기록을 확인하고 저장된 입력으로 재시도한다.

### 3) 상신한 본문과 근거를 대조한 뒤 결재

작성자는 본문과 인용을 검토해 001판으로 저장하고 1차 결재자를 선택한다. 결재자는 배정된 판을 확인한다.

전결권이 있으면 승인할 수 있다. 2차 이관 시 다음 결재자를 고르고, 반려 시 사유를 남긴다.

![1차 결재 화면](./assets/03-approval.png)

| 기능 | 사용 방법 | 화면 경로 |
| --- | --- | --- |
| 로그 조회 | 권한이 있는 영역에서 기간, 수준, 사건 번호로 필터링한다. | `/watch/logs` |
| 초안 생성 | 종합 현황에서 복구된 사건을 연다. 일일 초안은 별도 예약 작업이 만든다. | `/watch/incidents/{id}` |
| 검토 · 상신 | 보고서에서 근거를 대조하고 확인본 저장 후 상신한다. 반려 시 새 판으로 수정한다. | `/watch/reports/{id}` |
| 승인본 확인 | 상신자와 결재 참여자가 승인본을 열람한다. 허용된 사용자만 PDF를 받는다. | `/watch/reports` |

> **반려 후 다시 상신할 때**
>
> 사유를 반영한 새 판을 반려 요청에 연결해 1차부터 다시 상신한다. 승인된 판은 수정할 수 없다.

### 4) 최종 승인본과 PDF 확인

문서 번호 끝의 판 번호 `001`과 승인 시각을 확인하고 오른쪽 위의 **PDF 다운로드**를 누른다. 다운로드 후에도 문서의 승인 상태는 유지된다.

![최종 승인본 화면](./assets/04-approved-report.png)

### 화면 실습 확인 항목

| 확인 대상 | 기대 결과 |
| --- | --- |
| 영역 제한 | 인프라 권한만 있는 계정에서는 보안 사건을 열 수 없다. |
| 승인 전 문서 | 초안과 결재 대기본은 승인본 PDF로 받을 수 없다. |
| 전결권 미부여 | 1차 담당자는 반려하거나 적격 2차 결재자에게 이관할 수 있다. |

## 6. 테스트 실행 방법

```bash
(cd backend && uv run ruff check . && uv run pytest)
(cd frontend && npm run lint && npm run build)
```

테스트 DB 이름은 `_test`로 끝나야 하며 첫 실행 시 생성 권한이 필요하다. 정상 생성과 인용 검증, 권한 거부, 상태 충돌, 재상신, PDF 무결성, 중복 알림을 검사한다.

## 7. 합반 연계 정보

| 항목 | 연계 기준 |
| --- | --- |
| API 명세서 | [Swagger UI](http://localhost:8000/docs) · [OpenAPI JSON](http://localhost:8000/openapi.json) · [API 명세서](./03-api-specification.md) |
| 포트 · 상태 확인 | 웹 3000 · API 8000 · DB 5432 / 생존 `/health` · 준비 `/health/ready` |
| 테스트 계정 · 자료 | 5절의 계정 발급 방법을 따른다. 합성 입력 예시는 `backend/tests/features/`에서 확인한다. 이관 도구는 `backend/local_demo/transfer_demo.py`다. |
| 일일 작업 | 운영 전용 워커가 KST 08:30에 전날분을 읽는다. 먼저 서비스 DB에 로그가 있어야 한다. --once는 외부 예약용, --watch는 상시 대기용이다. |
| 알림 수신 | OPS는 `POST /api/ops/notifications`로 서명된 알림을 보낸다. 수신 확인은 보고서 발송 결과와 별개다. |

운영 워커 실행 예시 / backend에서 운영 설정과 OpenAI 키를 준비한 경우에만 사용한다.

```bash
uv run python -m app.features.watch_reports.daily_scheduler --watch
```

## 변경 이력

| 버전 | 일자 | 구분 | 변경 내용 |
| --- | --- | --- | --- |
| v1.0 | 2026-12-24 | 보완 | 설치, 역할별 실습 및 합반 연계 절차를 정리했다. |
