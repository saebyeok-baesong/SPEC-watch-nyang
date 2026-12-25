# 와치냥 서비스 코드 저장소 안내서

**문서 버전 v1.3** · 2026-12-25 · TEAM 1 새벽배송 · 풀스택

[서비스 저장소](https://github.com/saebyeok-baesong/SERVICE-watch-nyang) · [메인 README](https://github.com/saebyeok-baesong/SERVICE-watch-nyang#readme) · [서비스 요구사항 정의서](./01-service-requirements.md) · [API 명세서](./03-api-specification.md)

## 1. 저장소 정보

| 항목 | 내용 |
| --- | --- |
| 프로젝트 · 팀 | 와치냥(WatchNyang) · TEAM 1 새벽배송 |
| 저장소 URL | [https://github.com/saebyeok-baesong/SERVICE-watch-nyang](https://github.com/saebyeok-baesong/SERVICE-watch-nyang) |
| 기준 버전 | `main` · [커밋 `ff3a6f8`](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/commit/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a) · [README v1.7](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/README.md) |
| 팀별 담당 | 풀스택은 웹·API·보고서·결재, 인프라는 수집·알림·배포, 보안은 로그 규격·마스킹·위협 검증을 맡는다. |
| 개발 이력 | 서비스 저장소 [PR #7](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/7)부터 [PR #17](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/17)까지 DB, 계정, 조회, AI, 결재, 감사, PDF, 일일 작업, 시연 이관을 순서대로 반영했다. [PR #1](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/1)에서 OPS 알림 수신을 통합했다. |
| 최근 변경 | [보고서 모델 주소 설정](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/26) · [ARM64 이미지 빌드와 ECR 게시](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/27) · [OPS 조회와 일일 보고서 연동](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/28) · [정상 수집 0건 처리](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/29) · [주요 화면 정렬](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/30) |

## 2. 서비스 소개

와치냥은 매무새의 보안 사건과 인프라 장애를 바탕으로 일일 종합 보고서와 긴급 최종보를 작성한다. 담당자는 AI 초안의 문장과 인용 근거를 대조하고 수정본을 상신한다. 결재가 끝나면 권한에 따라 서비스 안에서 최종 승인본을 열람하거나 PDF로 내려받는다.

로그인 후 `/watch`에서 종합 현황을 연다. 저장된 기록과 보고서는 서비스 DB에서 읽고, 운영 지표·이벤트·장애·트레이스는 와치냥 백엔드가 통합 API(OPS)를 통해 조회한다. 운영 연동 시 매일 00:10에 전날 HTTP 지표를 보존하고 08:30에 전날 이벤트와 지표로 일일 초안을 만든다. 이 문서의 시각은 한국 표준시(KST) 기준이다.

| 하려는 일 | 안내 |
| --- | --- |
| [로컬 앱 실행과 로그인](#4-실행-방법) | 4절에서 실행 방식 A 또는 B를 선택한다. |
| [통합 API 조회와 보고서 검토](#51-운영-지표와-로그-조회) | 4.4절의 서버 설정을 확인하고 5절에서 계정 권한에 따라 실습한다. |
| [가상 데이터로 연동 테스트](#6-테스트-실행-방법) | 6절의 테스트를 실행한다. 실서비스 조회 토큰이나 운영 워커가 필요 없다. |
| [운영 환경에서 일일 보고서 생성](#7-합반-연계-정보와-일일-보고서-운영) | 7절에서 두 워커의 설정, 실행 순서와 결과 확인 방법을 따른다. |

## 3. 기술 스택 및 디렉터리 구조

| 구분 | 사용 기술 |
| --- | --- |
| 백엔드 | Python 3.12 · FastAPI · uv |
| 프론트엔드 | Next.js 16.4.6 · React 19 · TypeScript · npm |
| 데이터베이스 | PostgreSQL 17 · SQLAlchemy · Alembic |
| AI 보고서 | OpenAI 호환 API · 기본 모델 `gpt-4o-mini` · LangChain |

아래 경로는 SERVICE 저장소의 기준 커밋으로 연결된다.

| 경로 | 역할 |
| --- | --- |
| [backend/app](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app) | FastAPI 진입점(`main.py`), API 등록(`api.py`), 인증·계정·감사·LLM 공통 기능 |
| [backend/app/features/watch](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app/features/watch) | 보안 이벤트 처리, 웹훅, OPS 장애 알림 수신 |
| [backend/app/features/ops](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app/features/ops) | 통합 API 호출·응답 검증, 권한별 조회, 전날 HTTP 지표 저장(`daily.py`)과 이벤트 수집(`collection.py`) |
| [backend/app/features/watch_demo](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app/features/watch_demo) | 종합 현황과 로그 조회, 계정별 업무 권한 관리. 운영 API에서도 이 모듈을 사용한다. |
| [backend/app/features/watch_reports](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app/features/watch_reports) | 사건 상세, AI 초안, 인용 근거, 버전·결재·감사 이력, 승인본 PDF, 일일 보고서 워커(`daily_scheduler.py`) |
| [backend/alembic](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/alembic) · [backend/tests](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/tests) | PostgreSQL 스키마 변경 이력과 백엔드 테스트 |
| [backend/local_demo](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/local_demo) | 시범 데이터 이관·정리 도구. 일반 로컬 실행과 별개이며 [시범운영 절차서](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/docs/watchnyang-trial-runbook.md)를 따른다. |
| [frontend/src/app/watch](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/frontend/src/app/watch) | Next.js 종합 현황, 로그, 사건·장애 상세, 보고서, 관리자 설정 화면 |
| [watch/operations](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/frontend/src/app/watch/operations) · [watch/logs](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/frontend/src/app/watch/logs) | 최근 지표·일일 요약, 장애 영향·트레이스, 저장 기록·통합 API 조회 탭 |
| [frontend/src/app/login](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/frontend/src/app/login) · [frontend/src/meerkit](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/frontend/src/meerkit) · [frontend/tests](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/frontend/tests) | 로그인과 원래 화면 복귀, 공통 인증·API 클라이언트, 복귀 경로·운영 지표 표시 테스트 |
| [docker-compose.yml](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/docker-compose.yml) · [compose](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/compose) | 로컬 PostgreSQL, 전체 앱 실행 구성, 컨테이너 환경 변수 예시와 Nginx 설정 |

## 4. 실행 방법

### 4.1 실행 방식 선택

Git과 Docker Compose를 준비한다. 모든 명령은 SERVICE 저장소에서 실행하며, 새 터미널을 열 때마다 저장소 루트에서 시작한다.

```bash
git clone https://github.com/saebyeok-baesong/SERVICE-watch-nyang.git
cd SERVICE-watch-nyang
```

기본 브랜치는 `main`이다. 안내서와 동일한 코드를 재현하려면 새로 복제한 폴더에서 `git switch --detach ff3a6f8`를 실행한다.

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

Compose가 처음에 만드는 DB는 `starter`다. [백엔드 환경 예시](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/.env.example)가 가리키는 `watchnyang_service`가 없을 때만 다음 명령을 한 번 실행한다.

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

마이그레이션 결과는 `backend/`에서 `uv run alembic current`로 확인한다. 이 커밋의 최신 리비전은 [`0010_ops_daily_http`](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/alembic/versions/0010_ops_daily_http.py)다. 이 단계에서 전날 지표를 보존하는 `wn_log.daily_http_summary` 테이블을 만든다.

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
| A · `compose/backend.env` [예시](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/compose/backend.env.example) | 컨테이너의 DB 연결, 인증, 초기 관리자와 메일 설정. 추가 서버 설정은 API 컨테이너 환경에 전달한다. |
| A · 저장소 루트의 `.env` 또는 셸 | Compose가 API에 전달하는 `LLM_PROVIDER`, `OPENAI_API_KEY`와 포트 설정 |
| B · `backend/.env` [예시](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/.env.example) | 호스트에서 실행하는 백엔드의 DB·인증·관리자·AI·OPS 설정 |
| B · `frontend/.env` [예시](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/frontend/.env.example) | 브라우저의 API 경로와 개발 서버 프록시 설정 |

| 변수 | 용도와 확인할 값 |
| --- | --- |
| `APP_ENV` | 로컬 실행은 `local`을 사용한다. |
| `DATABASE_URL` | A는 `db:5432/starter`, B는 `localhost:5432/watchnyang_service`를 가리킨다. 전체 접속 문자열 형식은 각 환경 예시 파일을 따른다. |
| `TEST_DATABASE_URL` | B에서 pytest에 사용할 별도 DB를 지정한다. 이름은 `_test`로 끝나야 한다. |
| `JWT_SECRET_KEY` · `AUDIT_HMAC_KEY` | 로그인 토큰 서명과 감사 기록 검증에는 서로 다른 키를 사용한다. 운영 환경에서는 각각 32자 이상으로 설정한다. |
| `SEED_ADMIN_USER_ID` · `SEED_ADMIN_EMAIL` · `SEED_ADMIN_PASSWORD` | 초기 관리자 생성에 사용한다. 로그인할 때는 이메일 대신 계정 ID를 입력한다. |
| `WATCH_LOG_DATASET` | 기본값은 로컬 `demo`, 운영 `production`이다. 저장 기록의 조회 범위와 일일 워커의 수집 방식을 결정한다. `demo`를 선택해도 시범 데이터가 자동 생성되지는 않는다. |
| `LLM_PROVIDER` · `LLM_MODEL` | A의 기본 제공자는 `fake`, B의 예시 설정은 `openai`다. 기본 모델은 `gpt-4o-mini`다. |
| `LLM_BASE_URL` · `OPENAI_API_KEY` | 주소를 비워 두면 기본 주소를 사용한다. 지정하면 해당 OpenAI 호환 주소로 요청한다. 키는 서버에만 설정한다. |
| `OPS_API_BASE_URL` | 클러스터 내부 기본 주소는 `http://ops-api.watchnyang.svc:8000`이다. 외부 개발 환경에서는 인프라 팀이 접속 IP를 허용한 경우에만 `https://ops-api.watchnyang.click`을 사용한다. |
| `OPS_API_FULLSTACK_TOKEN` | 인프라 팀이 발급한 fullstack 조회 토큰이다. OPS를 호출하는 백엔드와 워커에만 주입한다. 브라우저·`NEXT_PUBLIC_*` 변수·저장소에는 넣지 않는다. |
| `WEB_NOTIFY_SECRET` | OPS 장애 알림 서명 검증에 사용한다. 미설정 시 알림 수신 요청에 503을 반환한다. |
| `NEXT_PUBLIC_API_BASE_URL` · `API_PROXY_TARGET` | B에서 브라우저는 `/api`로 요청하고 Next.js는 기본적으로 `http://localhost:8000`에 전달한다. |

서버 실행과 로그인에는 OpenAI 키가 필요 없다. 실제 AI 초안을 만들려면 근거 데이터가 있어야 하며, 선택한 방식의 설정 위치에 `LLM_PROVIDER=openai`와 `OPENAI_API_KEY`를 지정한다. 설정을 변경한 경우 A에서는 Compose 실행 명령을 다시 실행하고 B에서는 해당 서버를 재시작한다.

**통합 API를 사용할 때**는 OPS 주소와 조회 토큰을 함께 설정한다. 서명된 장애 알림을 받는 `WEB_NOTIFY_SECRET`은 조회에 사용할 수 없다.

- **방식 A**의 기본 Compose 구성은 루트 `.env`의 OPS 변수를 API에 자동 전달하지 않는다. `compose/backend.env`는 `migrate`와 공유하므로 조회 토큰은 `api` 서비스에만 별도로 주입한다.
- **방식 B**는 `backend/.env`에 두 변수를 설정한 뒤 백엔드를 재시작한다. 운영 워커의 설정은 7.1절을 따른다.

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
3. 종합 현황과 관리자 **설정** 메뉴가 열리는지 확인한다. 새 DB의 로그와 보고서 목록은 비어 있을 수 있다. 두 상태 확인 경로는 OPS 통신과 보고서 생성 성공까지 확인해 주지는 않는다.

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

### 5.1 운영 지표와 로그 조회

**운영 지표**(`/watch/operations`) 또는 **로그**(`/watch/logs`)를 연다. 브라우저는 로그인한 계정으로 와치냥의 `/api/watch/ops` 경로를 호출한다. 서버가 담당 영역을 확인하고 필요한 정보만 반환한다.

| 계정 권한 | 화면에서 확인할 항목 |
| --- | --- |
| 인프라 또는 보안 | **운영 지표 → 최근 1시간 / 최근 24시간**에서 요청 수, 5xx 건수와 비율, 로그인 실패 건수를 확인한다. 화면은 1분마다 갱신한다. |
| 인프라 `WATCH_INFRA` | **로그 → 서비스 로그**에서 트레이스가 있는 요청의 처리 구간을 열고 **인프라 이벤트**를 조회한다. 운영 지표에서 장애를 선택해 영향과 요청 흐름을 확인한다. |
| 보안 `WATCH_SECURITY` | **로그 → 보안 이벤트**와 **로그인 연속 실패 탐지**를 조회한다. 운영 지표의 로그인 실패는 로그인 요청의 401 응답 수이므로 연속 실패 탐지 건수와 다를 수 있다. |
| 두 권한 보유자 또는 관리자 `MASTER` | 두 영역의 정보를 모두 확인한다. 보고서 작성·결재에는 각각의 업무 권한이 필요하다. |

- **로그 → 저장 기록**에서는 서비스 DB에 적재된 기록을 읽는다. 다른 로그 탭에서는 OPS 자료를 조회한다. 서버는 같은 조회 결과를 60초간 재사용한다. 로그·이벤트·트레이스·장애·일별 상세는 캐시를 사용해도 조회할 때마다 감사 기록을 저장하며, 기록에 실패하면 내용을 반환하지 않는다.
- **운영 지표 → 일일 요약**에서 보고 기준일을 선택한다. HTTP 지표는 서비스 DB에 저장한 값이다. 인프라 장애와 경로별 트레이스, 보안 일일 요약은 조회 시점의 OPS 자료로, 계정 권한에 따라 표시한다. ‘해당 날짜에 저장한 HTTP 지표가 없습니다’가 표시되면 해당 날짜의 저장 행을 찾지 못한 것이다. 조회 오류와 구분한다.
- **요청 없음**은 요청 수가 0건인 구간이고 **데이터 없음**은 집계 자료가 없는 구간이다. 두 경우 모두 오류율을 0%로 해석하지 않는다.

조회 조건과 오류 코드는 [API 명세서](./03-api-specification.md) 3-7절과 5절에서 확인한다.

### 5.2 보고서 목록에서 상태 확인

아래 화면은 가상 계정과 합성 API 응답으로 캡처한 실습 예시다. 각 장면은 독립된 사례다.

`/watch/reports`의 **일일 종합** 또는 **긴급 장애 조치** 탭에서 문서 번호, 상태, 버전 저장 시각과 작성자를 확인한다. 자동 생성한 초안의 작성자는 **시스템**으로 표시된다.

일일 보고서 상세에서 **일일 운영 지표와 트레이스 보기**를 누르면 해당 기준일의 일일 요약을 연다. 인프라 사건의 보고서에서는 **장애 영향과 요청 흐름 보기**로 연결된다. 링크는 조회 권한에 따라 표시되며 참고 자료를 열어도 저장한 본문과 결재 기록은 바뀌지 않는다.

![이전 보고서 목록의 최종 승인본과 일일 종합 탭](./assets/01-report-list.png)

> 현재 화면에서는 **제목**을 눌러 상세 화면을 연다. 위 예시 오른쪽의 ‘상세 조회’ 열은 [작성자 열로 바뀌었다](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/24).

### 5.3 복구된 사건에서 긴급 최종보 생성

담당 영역 조회 권한과 보고서 작성 권한이 있는 계정으로 사건 상세를 연다. 복구 시각과 일치하는 복구 성공 로그를 확인하고 **긴급 최종보 000판 생성**을 누른다.

![사건·장애 상세 화면](./assets/02-incident.png)

이미 보고서가 있으면 기존 문서를 연다. AI 분석이 실패하면 분석 기록을 확인하고 저장된 입력으로 재시도한다.

### 5.4 상신한 본문과 근거를 대조한 뒤 결재

작성자는 본문과 인용을 검토해 001판으로 저장하고 1차 결재자를 선택한다. 결재자는 배정된 판을 확인한다.

배정된 1차 결재자는 1차 결재 권한과 전결권을 모두 보유한 경우 직접 최종 승인할 수 있다. 2차 이관 시 다음 결재자를 고르고, 반려 시 사유를 남긴다.

![1차 결재 화면](./assets/03-approval.png)

| 기능 | 사용 방법 | 화면 경로 |
| --- | --- | --- |
| 저장 로그 조회 | 권한이 있는 영역에서 기간, 수준, 사건 번호로 필터링한다. | `/watch/logs` |
| 긴급 초안 생성 | 종합 현황에서 복구된 사건을 연다. 일일 초안 생성 절차는 7절을 참고한다. | `/watch/incidents/{id}` |
| 검토 · 상신 | 보고서에서 근거를 대조하고 확인본 저장 후 상신한다. 반려 시 새 판으로 수정한다. | `/watch/reports/{id}` |
| 승인본 확인 | 상신자와 결재 참여자가 승인본을 열람한다. 허용된 사용자만 PDF를 받는다. | `/watch/reports` |

> **반려 후 다시 상신할 때**
>
> 사유를 반영한 새 판을 반려 요청에 연결해 1차부터 다시 상신한다. 승인된 판은 수정할 수 없다.

### 5.5 최종 승인본과 PDF 확인

최종 승인본의 판 번호와 승인 시각을 확인하고 **PDF 다운로드**를 누른다. 아래 화면의 승인본은 `001`판이다. PDF를 내려받아도 승인 상태는 유지된다. 이메일이나 Discord를 통한 보고서 발송은 지원하지 않는다.

![최종 승인본 화면](./assets/04-approved-report.png)

### 화면 실습 확인 항목

| 확인 대상 | 기대 결과 |
| --- | --- |
| 로그인 복귀 | 로그인 후 처음 요청한 `/watch` 하위 경로와 검색 조건, 페이지 내 위치를 유지한다. |
| 영역 제한 | 인프라 권한만 있는 계정에서는 보안 사건을 열 수 없다. 보안 권한만 있는 계정에서는 서비스 로그와 트레이스를 볼 수 없다. |
| 승인 전 문서 | 초안과 결재 대기본은 승인본 PDF로 받을 수 없다. |
| 전결권 미부여 | 1차 담당자는 반려하거나 적격 2차 결재자에게 이관할 수 있다. |
| 이벤트 0건 | **종합 현황 → 대상별 조회 결과**에서 ‘조회 완료’와 ‘0건’을 함께 확인한다. 보고서 별첨과 000판 인용 근거에서 해당 영역의 ‘이벤트 수’를 확인한다. 개별 로그가 없으면 분석 이력에 안내 문구가 표시된다. |

## 6. 테스트 실행 방법

4.3절의 **방식 B**로 DB와 양쪽 의존성을 준비한 뒤 저장소 루트에서 실행한다.

```bash
(cd backend && uv run ruff check . && uv run pytest)
(cd frontend && npm test)
(cd frontend && npm run lint && npm run build)
```

| 검사 | 확인 범위 |
| --- | --- |
| Ruff · pytest | AI 초안과 인용 근거, 권한 거부, 결재·반려·재상신, PDF 무결성, OPS 알림 중복 처리 |
| [OPS 조회 테스트](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/tests/features/test_ops_reads.py) | 조회 권한·감사, 캐시, 원본 응답 검증, 오류 변환, 일별 지표 중복 저장 방지 |
| [일일 보고서 테스트](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/tests/features/test_daily_scheduler.py) | 원본 수신 마감, 한쪽·양쪽 0건과 집계 근거, 지표 누락·페이지 오류·저장 충돌, 실패 후 재시도와 중복 생성 방지 |
| [종합 현황 테스트](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/tests/features/test_dashboard.py) | 수집 결과에 따른 기준일 갱신, 기록 수가 없는 과거 자료의 0건 보류 |
| 프론트엔드 `npm test` | 로그인 복귀, 한국 시각·오류율·건수 표시, 빈 로그와 보관 기간 경과 구분 |
| 프론트엔드 린트·빌드 | ESLint 검사와 Next.js 빌드 |

pytest는 이름이 `_test`로 끝나는 DB만 사용한다. 테스트 DB가 없으면 생성을 시도한 뒤 마이그레이션을 적용하므로 최초 실행 시 DB 생성 권한이 필요하다. 별도 AUTH-01 SQL 자료가 없으면 해당 자료를 재생하는 테스트 한 개를 건너뛴다.

**OPS 조회와 일일 보고서를 다시 검사할 때**는 준비한 테스트 DB와 [가상 OPS 응답](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/tests/features/fixtures/ops)을 사용한다. 아래 명령은 운영 워커를 시작하거나 실제 OPS에 요청하지 않는다.

```bash
(cd backend && uv run pytest -q tests/features/test_ops_reads.py tests/features/test_daily_scheduler.py tests/features/test_dashboard.py)
(cd frontend && npm test)
```

**12월 25일 검증 결과** · [SERVICE PR #29](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/29) · 격리된 테스트 DB와 모의 OPS·AI 응답으로 백엔드 461개가 통과했다. 별도 SQL 자료가 필요한 AUTH-01 테스트 1개는 건너뛰었다. 프론트엔드 6개와 Ruff·TypeScript·ESLint도 통과했다.

## 7. 합반 연계 정보와 일일 보고서 운영

| 항목 | 연계 기준 |
| --- | --- |
| API 명세 | [로컬 Swagger UI](http://localhost:8000/docs) · [실행 중인 API의 OpenAPI JSON](http://localhost:8000/openapi.json) · [제출용 API 명세서](./03-api-specification.md) |
| 기본 포트 | 웹 8080(A) 또는 3000(B) · API 8000 · PostgreSQL 5432 · Mailpit 8025(A) |
| 상태 확인 | `/health`는 프로세스, `/health/ready`는 DB 연결까지 확인한다. |
| 로그·사건 | 서비스 DB의 `wn_log`에 저장된 로그·사건과 OPS 조회를 구분한다. [지표 계약](../../contracts/metrics-summary.md) · [로그·이벤트 계약](../../contracts/events-logs-read.md) · [와치냥 조회 라우터](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app/features/ops/router.py) |
| OPS 알림 수신 | `POST /api/ops/notifications`에서 서명을 확인하고 같은 `event_id`는 한 번만 저장한다. 알림 수신으로 일일 수집이나 보고서 생성을 시작하지 않는다. |
| 시범운영 | [테스트 자료](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/tree/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/tests/features)와 [시범운영 배포·이관 절차서](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/docs/watchnyang-trial-runbook.md)를 참고한다. 시범 데이터 이관·초기화 대상에서 `wn_log.daily_http_summary`를 제외한다. |
| 이미지 · 배포 | [image 워크플로](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/.github/workflows/image.yml)는 웹과 API를 `linux/arm64`로 빌드한다. `main`에서 게시 역할을 설정한 경우 ECR에 게시한다. 클러스터 배포와 DB 마이그레이션, 운영망에서의 OPS 통신은 인프라 환경에서 별도로 확인한다. |

### 배포 현황과 운영 전환 조건 · 2026-12-25

| 구분 | 확인 결과와 남은 작업 |
| --- | --- |
| 구현·빌드 완료 | `ff3a6f8`에 정상 0건 처리와 [주요 화면 정렬](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/pull/30)이 모두 포함됐다. [프론트엔드 검사](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/actions/runs/51776767262)와 [백엔드 검사](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/actions/runs/51776767267), [ARM64 이미지 빌드](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/actions/runs/51776767283)가 통과했다. 실제 배포 시 API 이미지의 커밋과 다이제스트를 확인한다. |
| 시연 웹에서 확인 | [배포 설정](https://github.com/saebyeok-baesong/INFRA-watch-nyang/blob/3115ac577b0ea06e2d6788d642b0cb1bb0bd0df9/gitops/ops-web/templates/config.yaml#L7-L11)은 `APP_ENV=dev`, `WATCH_LOG_DATASET=demo`다. 12월 24일 일일 요약에 ‘해당 날짜에 저장한 HTTP 지표가 없습니다’가 표시됐다. 시연용 API에서 `wn_log.daily_http_summary` 조회가 정상 처리됐다. 마이그레이션 버전은 DB에서 별도로 확인해야 한다. |
| 운영 배포 요청 | [인프라 요청 #169](https://github.com/saebyeok-baesong/INFRA-watch-nyang/issues/169)에 운영 DB와 검토용 웹·API 분리, 두 CronJob 등록, 실패 알림 및 실행 결과 확인을 요청했다. 12월 25일 기준 이슈 상태는 열림, 중요도는 높음(High)이다. 운영 DB 적용과 두 워커의 정기 실행은 아직 확인되지 않았다. |

**시연 환경 보존** · 기존 웹과 `watchnyang_web_demo`의 계정·로그·보고서·결재·감사 기록을 유지한다. [운영 DB 분리 결정](https://github.com/saebyeok-baesong/INFRA-watch-nyang/blob/3115ac577b0ea06e2d6788d642b0cb1bb0bd0df9/docs/decisions.md#L74)에 따라 운영 전용 서비스 DB와 계정을 준비한다. 운영용 마이그레이션이 시연 DB 또는 OPS 원본 DB를 가리키지 않도록 대상 DB를 먼저 확인한다.

### 7.1 두 워커의 실행 조건

웹 서버와 기본 로컬 Compose 구성은 두 워커를 자동으로 시작하지 않는다. 운영 연동에는 **전날 지표 저장**과 **일일 보고서 생성**을 각각 실행할 프로세스가 필요하다.

1. 운영 서비스 DB에 `alembic upgrade head`로 `0010_ops_daily_http`까지 적용한다. `alembic current`와 `SELECT to_regclass('wn_log.daily_http_summary')`로 확인한다. 두 워커와 운영 조회 API는 동일한 운영 `DATABASE_URL`을 사용한다. 운영 웹의 API 연결 대상도 확인한다.
2. 운영 연동 시 두 워커에 `APP_ENV=production`, `WATCH_LOG_DATASET=production`, `OPS_API_BASE_URL`, `OPS_API_FULLSTACK_TOKEN`을 설정한다. [지표 워커](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app/features/ops/daily.py)는 시범 데이터이거나 토큰이 비어 있으면 실행을 거부한다.
3. [보고서 워커](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app/features/watch_reports/daily_scheduler.py)에는 예시 값과 다른 32자 이상의 `AUDIT_HMAC_KEY`, `LLM_PROVIDER=openai`, `OPENAI_API_KEY`가 필요하다. 이 워커는 `APP_ENV=production`에서만 실행된다. 공통 설정에 `JWT_SECRET_KEY`가 필요하다. LiteLLM을 사용할 때는 승인된 `LLM_MODEL`, `LLM_BASE_URL`과 가상 키를 설정한다. 비밀값은 Secret으로 주입한다.
4. 워커별로 DNS·DB·OPS 통신을 확인하고 08:30 워커의 LiteLLM 연결을 점검한다. [OPS 접근 정책](https://github.com/saebyeok-baesong/INFRA-watch-nyang/blob/3115ac577b0ea06e2d6788d642b0cb1bb0bd0df9/gitops/ops/templates/api.yaml#L80-L95)에서 새 워커의 라벨도 허용되는지 확인한다.

> **데이터 출처 확인**
>
> 보고서 워커는 운영 데이터와 조회 토큰이 모두 설정됐을 때 OPS에서 이벤트를 수집한다. 시범 데이터이거나 토큰을 설정하지 않으면 기존 `wn_log`를 읽는다. 운영 중 OPS 조회가 실패하면 오류를 기록하며 시범 데이터로 전환하지 않는다.
>
> [매무새 배포 설정](https://github.com/saebyeok-baesong/INFRA-watch-nyang/blob/3115ac577b0ea06e2d6788d642b0cb1bb0bd0df9/gitops/maemusae/templates/config.yaml#L9)의 `APP_ENV=dev`는 [공통 이벤트 코드](https://github.com/saebyeok-baesong/SERVICE-maemusae/blob/72522d2c4942484dcc2fb3ba6e5e37328de51b47/backend/app/core/common_event.py#L11-L43)에서 `development`로 기록된다. 워커는 `production` 이벤트만 저장한다. 자동 실행 전에 OPS의 환경별·수신 마감 기준별 건수를 대조한다. 개발 이벤트를 운영으로 바꿔 기록하지 않는다.

### 7.2 실행 방식 선택

**상시 실행**은 각 명령을 SERVICE 저장소 루트에서 서로 다른 터미널 또는 별도 프로세스로 실행한다. `--watch`는 작업을 마친 뒤 다음 실행 시각까지 대기한다.

**프로세스 1 · 매일 00:10 전날 HTTP 지표 저장**

```bash
cd backend
uv run python -m app.features.ops.daily --watch
```

**프로세스 2 · 매일 08:30 전날 이벤트 수집과 일일 초안 생성**

```bash
cd backend
uv run python -m app.features.watch_reports.daily_scheduler --watch
```

**외부 스케줄러** · 인프라팀에 요청한 방식은 Kubernetes CronJob 두 개다. [CronJob 설정](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/)에서 각각 `spec.timeZone: Asia/Seoul`, `spec.concurrencyPolicy: Forbid`를 지정한다. 컨테이너 기본 웹 서버 명령을 아래 명령으로 교체한다. 같은 작업의 `--watch`는 함께 실행하지 않는다.

| 시각(KST) | 매일 실행할 스케줄 | 백엔드 컨테이너 명령 |
| --- | --- | --- |
| 00:10 | `10 0 * * *` | `python -m app.features.ops.daily --once` |
| 08:30 | `30 8 * * *` | `python -m app.features.watch_reports.daily_scheduler --once` |

두 명령 모두 각 작업의 실행 시각 전에 `--once`로 호출하면 `scheduled`를 출력하고 종료한다. 종료 코드가 0이어도 저장·생성 여부는 아래 결과로 확인한다. 실행 시각이 지난 뒤 시작하면 해당 시점의 전날분을 확인한다. 로컬의 격리된 검증 환경에서는 `backend/`로 이동해 명령 앞에 `uv run`을 붙인다.

[클러스터 상시 가동 계획](https://github.com/saebyeok-baesong/INFRA-watch-nyang/blob/3115ac577b0ea06e2d6788d642b0cb1bb0bd0df9/docs/decisions.md#L40)은 2026년 12월 29일 00시(KST)까지로 기록되어 있다. 이후에도 주말과 야간에 EKS·RDS·OPS·LiteLLM이 필요한 시간에 동작하는지 확인한다.

### 7.3 생성 순서와 결과 확인

| 단계 | 서버 처리 | 담당자 확인 |
| --- | --- | --- |
| ① 지표 저장 | 전날 00:00부터 당일 00:00 직전까지의 HTTP 지표를 1시간 단위로 받아 `wn_log.daily_http_summary`에 기준일당 한 번 저장한다. | 지표 워커의 `saved` 또는 `existing`을 확인한다. **운영 지표 → 일일 요약**에서 전날 날짜를 선택해 지표가 보이는지 확인한다. |
| ② 이벤트 수집 | [이벤트 수집 코드](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app/features/ops/collection.py)가 전날 발생한 `maemusae-api` 이벤트 중 `environment=production`이고 원본이 당일 08:30까지 수신한 기록을 마지막 페이지까지 읽고 응답 총건수와 저장 결과를 대조한다. | 보안 이벤트는 `wn_log.sec_event_log`, 나머지는 `wn_log.inf_service_event`에 저장된다. 같은 `event_id`는 덮어쓰지 않는다. **로그 → 저장 기록**에서 확인한다. |
| ③ 분석과 초안 저장 | [보고서 생성 코드](https://github.com/saebyeok-baesong/SERVICE-watch-nyang/blob/ff3a6f8fe48f2633a1b74c1fec8789a2349f7b4a/backend/app/features/watch_reports/daily_report.py)가 보안·인프라 수집 완료와 건수 일치를 확인한 뒤 분석 입력을 고정한다. AI가 인용한 로그와 지표를 검증해 000판과 근거를 함께 저장한다. 0건인 영역에는 `event_count` 집계 근거를 남긴다. | 보고서 워커의 `created` 또는 `existing`을 확인한다. 작성 권한이 있는 계정으로 **보고서 → 일일 종합**에서 기준일의 문서와 인용 근거를 대조한다. |

예를 들어 2026년 12월 25일 08:30에 생성하는 보고서의 기준일은 12월 24일이며 문서 번호는 `RPT-D-20261224`다. 전날 발생한 이벤트를 원본이 08:30 정각에 수신했다면 서비스 DB에 08:32에 저장해도 이번 수집에 포함한다. 원본이 08:30을 지나 수신한 이벤트는 제외한다. OPS의 원본 수신 시각은 보안 이벤트의 `received_at`, 나머지 이벤트의 `event_received_at`에 보존한다. 서비스 DB에 적재한 시각은 `collected_at`에 따로 남긴다.

문서 번호는 `RPT-D-YYYYMMDD`이며 날짜는 보고 기준일이다. 같은 날 다시 실행해도 이미 생성한 보고서를 덮어쓰지 않는다. 작성자가 000판을 검토해 001판으로 저장한 뒤 5.4절에 따라 상신한다. 생성만으로 승인되거나 외부로 발송되지 않는다.

### 7.4 결과가 보이지 않을 때

| 증상 | 확인할 내용 |
| --- | --- |
| OPS 조회 오류 | 403은 계정의 영역 권한을 확인한다. `OPS_CONFIG`(503)는 서버 주소와 조회 토큰, `OPS_AUTH`·`OPS_FORBIDDEN`(502)은 OPS 인증과 네트워크 허용 여부를 점검한다. `OPS_AUDIT`(503)는 감사 기록 저장 상태를 확인한다. |
| 일일 요약에 저장 지표 없음 | `GET /api/watch/ops/daily/{day}/metrics`의 200 응답이 `null`이면 해당 날짜의 지표가 없다. 기준일·DB와 00:10 작업을 점검한다. OPS 연동으로 처음 수집할 때 지표가 없으면 08:30 작업이 실패한다. 내부 오류는 `OPS_DAILY_METRICS_MISSING`이다. |
| 보안 또는 인프라 0건 | ‘조회 완료’라면 0건도 유효하다. 두 영역이 모두 0건인 경우에도 초안과 지표 근거가 있어야 한다. 예상한 이벤트가 없다면 OPS 환경 값과 마감 시각을 먼저 점검한다. |
| 보고서 워커가 `check` 출력 | 빈 영역의 수집 완료 여부, 기록 수와 집계값, 시연·운영 데이터 구분을 확인한다. 증빙이 없는 0건은 생성을 보류한다. |
| `failed` 또는 `retry_wait` | 지표·이벤트 수집과 AI 분석 중 어느 단계에서 실패했는지 확인한다. AI 분석은 저장한 입력으로 1분 간격, 총 3회까지 진행한다. `exhausted`이면 분석 시도 이력과 오류 원인을 확인한다. |
| `running` 또는 `existing` | `running`은 같은 회차가 처리 중인 상태다. `existing`이면 해당 날짜에 이미 저장한 지표나 보고서를 조회한다. |

**배포 완료 확인** · 두 작업의 실제 실행 시각과 결과, 기준일별 HTTP 지표 한 건, 원본과 대조한 이벤트 건수, 보고서 번호와 000판 근거를 확인한다. 재실행 시 중복 생성 여부와 기존 시연 보고서 보존도 확인한다. 미실행·최종 실패·결과 누락은 담당자에게 알린다. 당일 복구 시 실패한 단계부터 재실행하고 날짜가 바뀌면 재처리 대상일을 먼저 확인한다.

## 변경 이력

| 버전 | 일자 | 구분 | 변경 내용 |
| --- | --- | --- | --- |
| v1.3 | 2026-12-25 | 변경 | SERVICE `ff3a6f8` · README v1.7 기준으로 정상 0건·실패 구분, 화면 정렬, 회귀 테스트, 시연 웹 확인 결과와 [인프라 요청 #169](https://github.com/saebyeok-baesong/INFRA-watch-nyang/issues/169)의 배포 조건을 반영했다. |
| v1.2 | 2026-12-25 | 변경 | SERVICE `62db679` · README v1.6 기준으로 OPS 조회 설정·권한, DB 마이그레이션, 00:10 지표 저장과 08:30 일일 보고서 생성·확인 절차, 테스트 명령을 갱신했다. |
| v1.1 | 2026-12-24 | 보완 | SERVICE README v1.4에 맞춰 폴더와 실행 방식별 설정, DB 준비, 로그인 복귀, 작성자 표시, 테스트와 운영 연동 범위를 갱신했다. |
| v1.0 | 2026-12-24 | 보완 | 설치, 역할별 실습 및 합반 연계 절차를 정리했다. |
