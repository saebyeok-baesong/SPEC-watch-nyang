# 와치냥 서비스 코드 저장소 안내서

**문서 버전 v1.1** · 2026-12-24 · TEAM 1 새벽배송 · 풀스택

[서비스 저장소](https://github.com/saebyeok-baesong/SERVICE-watch-nyang) · [메인 README](https://github.com/saebyeok-baesong/SERVICE-watch-nyang#readme) · [서비스 요구사항 정의서](./01-service-requirements.md) · [API 명세서](./03-api-specification.md)

## 1. 저장소 정보

| 항목 | 내용 |
| --- | --- |
| 프로젝트 · 팀 | 와치냥(WatchNyang) · TEAM 1 새벽배송 |
| 저장소 URL | [https://github.com/saebyeok-baesong/SERVICE-watch-nyang](https://github.com/saebyeok-baesong/SERVICE-watch-nyang) |
| 기준 버전 | `main` · [커밋 `b4b60d3`](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/commit/b4b60d33833f85f97baaa67ef0d1d18e27785523) · [README v1.4](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/b4b60d33833f85f97baaa67ef0d1d18e27785523/README.md) |
| 팀별 담당 | 풀스택은 웹·API·보고서·결재, 인프라는 수집·알림·배포, 보안은 로그 규격·마스킹·위협 검증을 맡는다. |
| 개발 이력 | 서비스 저장소 [PR #7](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/7)부터 [PR #17](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/17)까지 DB, 계정, 조회, AI, 결재, 감사, PDF, 일일 작업, 시연 이관을 순서대로 반영했다. [PR #1](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/1)에서 OPS 알림 수신을 통합했다. |
| 최근 변경 | [시범운영 이관 검증](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/20) · [로그인 후 화면 복귀](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/19) · [보고서 작성자 표시](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/24) · [폴더·실행 안내](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/25) |

## 2. 서비스 소개

와치냥은 매무새의 보안 사건과 인프라 장애를 바탕으로 일일 종합 보고서와 긴급 최종보를 작성한다. 담당자는 AI 초안의 문장과 인용 근거를 대조하고 수정본을 상신한다. 결재가 끝나면 권한에 따라 서비스 안에서 최종 승인본을 열람하거나 PDF로 내려받는다.

로그인 후 `/watch`에서 종합 현황을 연다. 주요 화면은 `/api/watch`를 통해 서비스 DB를 조회하고, 서버는 계정의 업무 권한과 보고서별 배정을 확인한다.

## 3. 기술 스택 및 디렉터리 구조

| 구분 | 사용 기술 |
| --- | --- |
| 백엔드 | Python 3.12 · FastAPI · uv |
| 프론트엔드 | Next.js 16.4.6 · React 19 · TypeScript · npm |
| 데이터베이스 | PostgreSQL 17 · SQLAlchemy · Alembic |
| AI 보고서 | OpenAI · 기본 모델 `gpt-4o-mini` · LangChain |

아래 경로는 SERVICE 저장소의 기준 커밋으로 연결된다.

| 경로 | 역할 |
| --- | --- |
| [backend/app](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/b4b60d33833f85f97baaa67ef0d1d18e27785523/backend/app) | FastAPI 진입점(`main.py`), API 등록(`api.py`), 인증·계정·감사·LLM 공통 기능 |
| [backend/app/features/watch](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/b4b60d33833f85f97baaa67ef0d1d18e27785523/backend/app/features/watch) | 보안 이벤트 처리, 웹훅, OPS 장애 알림 수신 |
| [backend/app/features/watch_demo](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/b4b60d33833f85f97baaa67ef0d1d18e27785523/backend/app/features/watch_demo) | 종합 현황과 로그 조회, 계정별 업무 권한 관리. 운영 API에서도 이 모듈을 사용한다. |
| [backend/app/features/watch_reports](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/b4b60d33833f85f97baaa67ef0d1d18e27785523/backend/app/features/watch_reports) | 사건 상세, AI 초안, 인용 근거, 버전·결재·감사 이력, 승인본 PDF, 일일 보고서 워커 |
| [backend/alembic](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/b4b60d33833f85f97baaa67ef0d1d18e27785523/backend/alembic) · [backend/tests](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/b4b60d33833f85f97baaa67ef0d1d18e27785523/backend/tests) | PostgreSQL 스키마 변경 이력과 백엔드 테스트 |
| [backend/local_demo](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/b4b60d33833f85f97baaa67ef0d1d18e27785523/backend/local_demo) | 시범 데이터 이관·정리 도구. 일반 로컬 실행과 별개이며 [시범운영 절차서](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/b4b60d33833f85f97baaa67ef0d1d18e27785523/backend/docs/watchnyang-trial-runbook.md)를 따른다. |
| [frontend/src/app/watch](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/b4b60d33833f85f97baaa67ef0d1d18e27785523/frontend/src/app/watch) | Next.js 종합 현황, 로그, 사건·장애 상세, 보고서, 관리자 설정 화면 |
| [frontend/src/app/login](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/b4b60d33833f85f97baaa67ef0d1d18e27785523/frontend/src/app/login) · [frontend/src/meerkit](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/b4b60d33833f85f97baaa67ef0d1d18e27785523/frontend/src/meerkit) · [frontend/tests](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/b4b60d33833f85f97baaa67ef0d1d18e27785523/frontend/tests) | 로그인과 원래 화면 복귀, 공통 인증·API 클라이언트, 복귀 경로 테스트 |
| [docker-compose.yml](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/b4b60d33833f85f97baaa67ef0d1d18e27785523/docker-compose.yml) · [compose](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/b4b60d33833f85f97baaa67ef0d1d18e27785523/compose) | 로컬 PostgreSQL, 전체 앱 실행 구성, 컨테이너 환경 변수 예시와 Nginx 설정 |

## 4. 실행 방법

### 4.1 실행 방식 선택

Git과 Docker Compose를 준비한다. 모든 명령은 SERVICE 저장소에서 실행하며, 새 터미널을 열 때마다 저장소 루트에서 시작한다.

```bash
git clone https://github.com/saebyeok-baesong/SERVICE-watch-nyang.git
cd SERVICE-watch-nyang
```

기본 브랜치는 `main`이다. 안내서와 동일한 코드를 재현하려면 새로 복제한 폴더에서 `git switch --detach b4b60d3`를 실행한다.

| 실행 방식 | 웹 주소 | 설정 파일 | 기본 DB |
| --- | --- | --- | --- |
| A · 전체 컨테이너 실행 | [localhost:8080/watch](http://localhost:8080/watch) | `compose/backend.env` | `starter` |
| B · DB만 컨테이너로 실행 | [localhost:3000/watch](http://localhost:3000/watch) | `backend/.env`, `frontend/.env` | `watchnyang_service` |

**A**는 전체 앱을 한 번에 실행할 때, **B**는 코드를 수정하거나 자동 테스트를 실행할 때 선택한다. 두 방식은 기본 DB가 다르므로 한쪽에서 생성한 계정과 보고서가 다른 쪽에는 보이지 않을 수 있다. 예시 설정은 로컬 전용이다. 기존 환경 파일은 유지하고 `.env`와 `compose/backend.env`는 Git에 올리지 않는다.

### 4.2 A · 전체 컨테이너 실행

```bash
test -f compose/backend.env || cp compose/backend.env.example compose/backend.env
docker compose --profile app up -d --build --wait
```

`migrate`가 마이그레이션을 적용하고 초기 관리자를 생성한 뒤 API가 시작된다. Nginx는 웹과 API 요청을 각 컨테이너에 전달한다. [와치냥](http://localhost:8080/watch)을 열고 4.5절에서 접속을 확인한다. 가입용 테스트 메일은 [Mailpit](http://localhost:8025)에서 확인한다.

### 4.3 B · DB만 컨테이너로 실행

Python 3.12와 uv, Node.js와 npm을 준비한다. 서비스의 로컬 실행 확인에는 Node.js 24를, 프론트엔드 CI에는 Node.js 22를 사용했다.

**1단계 · 환경 파일과 PostgreSQL 17 준비**

```bash
test -f backend/.env || cp backend/.env.example backend/.env
test -f frontend/.env || cp frontend/.env.example frontend/.env
docker compose up -d --wait db
```

Compose가 처음에 만드는 DB는 `starter`다. [백엔드 환경 예시](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/b4b60d33833f85f97baaa67ef0d1d18e27785523/backend/.env.example)가 가리키는 `watchnyang_service`가 없을 때만 다음 명령을 한 번 실행한다.

```bash
docker compose exec -T db createdb -U starter watchnyang_service
```

`backend/.env`에서 `DATABASE_URL`은 개발 DB, `TEST_DATABASE_URL`은 별도 테스트 DB인 `watchnyang_service_test`를 가리키는지 확인한다. `DB_PORT`로 기본 포트 5432를 바꾸면 두 주소의 포트도 맞춘다.

**2단계 · 터미널 1에서 백엔드 실행**

```bash
cd backend
uv sync --locked
uv run alembic upgrade head
uv run python -m app.users.seed
uv run uvicorn app.main:app --reload
```

마이그레이션 결과는 `backend/`에서 `uv run alembic current`로 확인한다. 이 커밋의 최신 리비전은 `0009_wn_alert_receipt`다.

**3단계 · 터미널 2에서 프론트엔드 실행**

```bash
cd frontend
npm ci
npm run dev
```

[와치냥](http://localhost:3000/watch)을 연다. Next.js는 `/api` 요청을 `frontend/.env`의 `API_PROXY_TARGET`으로 전달한다. 가입용 이메일 인증이 필요한 경우 기본 로컬 설정(`MAIL_BACKEND=console`)에서는 백엔드 터미널에서 인증 내용을 확인한다.

### 4.4 환경 변수

| 설정 위치 | 적용 범위 |
| --- | --- |
| A · `compose/backend.env` [예시](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/b4b60d33833f85f97baaa67ef0d1d18e27785523/compose/backend.env.example) | 컨테이너의 DB 연결, 인증, 초기 관리자와 메일 설정 |
| A · 저장소 루트의 `.env` 또는 셸 | Compose가 API에 전달하는 `LLM_PROVIDER`, `OPENAI_API_KEY`와 포트 설정 |
| B · `backend/.env` [예시](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/b4b60d33833f85f97baaa67ef0d1d18e27785523/backend/.env.example) | 호스트에서 실행하는 백엔드의 DB·인증·관리자·AI 설정 |
| B · `frontend/.env` [예시](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/b4b60d33833f85f97baaa67ef0d1d18e27785523/frontend/.env.example) | 브라우저의 API 경로와 개발 서버 프록시 설정 |

| 변수 | 용도와 확인할 값 |
| --- | --- |
| `APP_ENV` | 로컬 실행은 `local`을 사용한다. |
| `DATABASE_URL` | A는 `db:5432/starter`, B는 `localhost:5432/watchnyang_service`를 가리킨다. 전체 접속 문자열 형식은 각 환경 예시 파일을 따른다. |
| `TEST_DATABASE_URL` | B에서 pytest에 사용할 별도 DB를 지정한다. 이름은 `_test`로 끝나야 한다. |
| `JWT_SECRET_KEY` · `AUDIT_HMAC_KEY` | 로그인 토큰 서명과 감사 기록 검증에는 서로 다른 키를 사용한다. 운영 환경에서는 각각 32자 이상으로 설정한다. |
| `SEED_ADMIN_USER_ID` · `SEED_ADMIN_EMAIL` · `SEED_ADMIN_PASSWORD` | 초기 관리자 생성에 사용한다. 로그인할 때는 이메일 대신 계정 ID를 입력한다. |
| `WATCH_LOG_DATASET` | 기본값은 로컬 `demo`, 운영 `production`이다. 이미 저장된 데이터 중 조회할 범위를 선택한다. |
| `LLM_PROVIDER` · `LLM_MODEL` | A의 기본 제공자는 `fake`, B의 예시 설정은 `openai`다. 기본 모델은 `gpt-4o-mini`다. |
| `LLM_BASE_URL` · `OPENAI_API_KEY` | 실제 초안은 OpenAI 기본 주소를 사용한다. 주소는 비워 두고 키는 서버에만 설정한다. |
| `WEB_NOTIFY_SECRET` | OPS 장애 알림 서명 검증에 사용한다. 미설정 시 알림 수신 요청에 503을 반환한다. |
| `NEXT_PUBLIC_API_BASE_URL` · `API_PROXY_TARGET` | B에서 브라우저는 `/api`로 요청하고 Next.js는 기본적으로 `http://localhost:8000`에 전달한다. |

서버 실행과 로그인에는 OpenAI 키가 필요 없다. 실제 AI 초안을 만들려면 근거 데이터가 있어야 하며, 선택한 방식의 설정 위치에 `LLM_PROVIDER=openai`와 `OPENAI_API_KEY`를 지정한다. 설정을 변경한 경우 A에서는 Compose 실행 명령을 다시 실행하고 B에서는 해당 서버를 재시작한다.

### 4.5 실행 확인과 로그인

두 방식의 기본 API 포트는 8000이다. 새 터미널에서 다음 명령으로 상태를 확인한다.

```bash
curl -fsS http://localhost:8000/health
curl -fsS http://localhost:8000/health/ready
```

| 경로 | 정상 응답 예시 | 점검 방법 |
| --- | --- | --- |
| `/health` | `{"status":"ok"}` | 프로세스 생존 확인. 설정에 따라 커밋 정보도 반환한다. |
| `/health/ready` | `{"status":"ok","database":"ok"}` | DB 조회까지 확인한다. 503이면 DB 이름·포트·연결을 확인한다. |

1. [전체 컨테이너 화면](http://localhost:8080/watch) 또는 [로컬 개발 화면](http://localhost:3000/watch)을 연다.
2. 해당 방식의 백엔드 설정 파일에서 `SEED_ADMIN_USER_ID`와 `SEED_ADMIN_PASSWORD`를 확인하고 로그인한다. 초기 관리자 생성 명령을 다시 실행해도 기존 비밀번호는 바뀌지 않는다.
3. 종합 현황과 관리자 **설정** 메뉴가 열리는지 확인한다. 새 DB에는 로그와 보고서가 자동으로 채워지지 않으므로 목록이 비어 있을 수 있다.

세션을 복원할 수 없으면 `/login`으로 이동한다. 로그인에 성공하면 원래 요청한 `/watch` 하위 화면으로 돌아가며 검색 조건과 페이지 내 위치(`#`)를 유지한다. 로그인 화면에 직접 접속했거나 복귀 경로가 허용 범위를 벗어나면 종합 현황을 연다.

## 5. 서비스 사용 방법

실습용 가상 계정 세 개를 만든 뒤 관리자가 **설정 → 사람·역할**에서 업무 권한을 부여한다. 상신자와 두 결재자는 서로 다른 계정을 쓴다. 관리자가 결재할 때도 해당 차수의 권한과 배정이 필요하다.

| 실습 계정 | 부여할 역할 |
| --- | --- |
| 가입한 가상 작성자 | `WATCH_REPORT_AUTHOR`와 담당 영역 권한(`WATCH_INFRA` 또는 `WATCH_SECURITY`)을 함께 부여 |
| 1차 결재용 가상 계정 | `WATCH_REPORT_FIRST`. 전결 시험 시 `WATCH_REPORT_FIRST_FINALIZE` 추가 |
| 2차 결재용 가상 계정 | `WATCH_REPORT_FINAL` |

> **데이터 준비**
>
> 일일·긴급 보고서 실습에는 별도 시연 DB에 준비한 합성 로그와 사건을 사용한다. `/watch`는 DB를 조회하고, 비교용 시안 `/watch/home2`는 고정 예시를 표시한다.

아래 화면은 가상 계정과 합성 API 응답으로 캡처한 실습 예시다. 각 장면은 독립된 사례다.

### 1) 보고서 목록에서 상태 확인

`/watch/reports`의 **일일 종합** 또는 **긴급 장애 조치** 탭에서 문서 번호, 상태, 버전 저장 시각과 작성자를 확인한다. 자동 생성한 초안의 작성자는 **시스템**으로 표시된다.

![이전 보고서 목록의 최종 승인본과 일일 종합 탭](./assets/01-report-list.png)

> 현재 화면에서는 **제목**을 눌러 상세 화면을 연다. 위 예시 오른쪽의 ‘상세 조회’ 열은 [작성자 열로 바뀌었다](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/24).

### 2) 복구된 사건에서 긴급 최종보 생성

담당 영역 조회 권한과 보고서 작성 권한이 있는 계정으로 사건 상세를 연다. 복구 시각과 일치하는 복구 성공 로그를 확인하고 **긴급 최종보 000판 생성**을 누른다.

![사건·장애 상세 화면](./assets/02-incident.png)

이미 보고서가 있으면 기존 문서를 연다. AI 분석이 실패하면 분석 기록을 확인하고 저장된 입력으로 재시도한다.

### 3) 상신한 본문과 근거를 대조한 뒤 결재

작성자는 본문과 인용을 검토해 001판으로 저장하고 1차 결재자를 선택한다. 결재자는 배정된 판을 확인한다.

배정된 1차 결재자는 1차 결재 권한과 전결권을 모두 보유한 경우 직접 최종 승인할 수 있다. 2차 이관 시 다음 결재자를 고르고, 반려 시 사유를 남긴다.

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

최종 승인본의 판 번호와 승인 시각을 확인하고 **PDF 다운로드**를 누른다. 아래 화면의 승인본은 `001`판이다. PDF를 내려받아도 승인 상태는 유지된다. 이메일이나 Discord를 통한 보고서 발송은 지원하지 않는다.

![최종 승인본 화면](./assets/04-approved-report.png)

### 화면 실습 확인 항목

| 확인 대상 | 기대 결과 |
| --- | --- |
| 로그인 복귀 | 로그인 후 처음 요청한 `/watch` 하위 경로와 검색 조건, 페이지 내 위치를 유지한다. |
| 영역 제한 | 인프라 권한만 있는 계정에서는 보안 사건을 열 수 없다. |
| 승인 전 문서 | 초안과 결재 대기본은 승인본 PDF로 받을 수 없다. |
| 전결권 미부여 | 1차 담당자는 반려하거나 적격 2차 결재자에게 이관할 수 있다. |

## 6. 테스트 실행 방법

4.3절의 **방식 B**로 DB와 양쪽 의존성을 준비한 뒤 저장소 루트에서 실행한다.

```bash
(cd backend && uv run ruff check . && uv run pytest)
(cd frontend && node --experimental-strip-types --test tests/login-return.test.mjs)
(cd frontend && npm run lint && npm run build)
```

| 검사 | 확인 범위 |
| --- | --- |
| Ruff · pytest | AI 초안과 인용 근거, 권한 거부, 결재·반려·재상신, PDF 무결성, OPS 알림 중복 처리 |
| 로그인 복귀 테스트 | 기본 진입 경로, 검색 조건·해시 복원, 허용 범위 밖의 복귀 주소 처리 |
| 프론트엔드 린트·빌드 | ESLint 검사와 Next.js 빌드 |

pytest는 이름이 `_test`로 끝나는 DB만 사용한다. 테스트 DB가 없으면 생성을 시도한 뒤 마이그레이션을 적용하므로 최초 실행 시 DB 생성 권한이 필요하다. 별도 AUTH-01 SQL 자료가 없으면 해당 자료를 재생하는 테스트 한 개를 건너뛴다.

## 7. 합반 연계 정보

| 항목 | 연계 기준 |
| --- | --- |
| API 명세 | [로컬 Swagger UI](http://localhost:8000/docs) · [실행 중인 API의 OpenAPI JSON](http://localhost:8000/openapi.json) · [제출용 API 명세서](./03-api-specification.md) |
| 기본 포트 | 웹 8080(A) 또는 3000(B) · API 8000 · PostgreSQL 5432 · Mailpit 8025(A) |
| 상태 확인 | `/health`는 프로세스, `/health/ready`는 DB 연결까지 확인한다. |
| 로그·사건 | 서비스 DB의 `wn_log`에 미리 적재한 로그와 사건을 조회한다. 통합 API를 통한 원본 로그와 상세 근거 자동 수집은 아직 연결되지 않았다. |
| OPS 알림 수신 | `POST /api/ops/notifications`에서 서명을 확인하고 같은 `event_id`는 한 번만 저장한다. |
| 시범운영 | [테스트 자료](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/b4b60d33833f85f97baaa67ef0d1d18e27785523/backend/tests/features)와 [시범운영 배포·이관 절차서](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/b4b60d33833f85f97baaa67ef0d1d18e27785523/backend/docs/watchnyang-trial-runbook.md)를 참고한다. 이관과 초기화는 앱 시작 시 실행되지 않는다. |

### 일일 보고서 작업

웹 서버와 별도로 운영용 워커를 실행한다. 전날 발생한 로그 중 원본 시스템이 다음 날 오전 8시 30분(KST)까지 수신한 기록을 `wn_log`에서 읽는다. 이때 원본 수신 시각과 서비스 DB 적재 시각은 구분한다.

다음 명령은 `APP_ENV=production`, 운영 DB, 감사 키, OpenAI 제공자와 API 키를 설정한 운영 환경에서만 사용한다. 로컬 실행과 테스트에는 필요하지 않다.

```bash
cd backend
uv run python -m app.features.watch_reports.daily_scheduler --watch
```

`--watch`는 매일 실행 시각까지 대기한다. 외부 스케줄러가 작업을 호출할 때는 `--once`로 해당 회차를 실행하고 종료한다.

## 변경 이력

| 버전 | 일자 | 구분 | 변경 내용 |
| --- | --- | --- | --- |
| v1.1 | 2026-12-24 | 보완 | SERVICE README v1.4에 맞춰 폴더와 실행 방식별 설정, DB 준비, 로그인 복귀, 작성자 표시, 테스트와 운영 연동 범위를 갱신했다. |
| v1.0 | 2026-12-24 | 보완 | 설치, 역할별 실습 및 합반 연계 절차를 정리했다. |
