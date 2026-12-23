# 보안, 인프라 공통 이벤트 형식 1.0

- 보내는 쪽: SERVICE `app/audit/service.py` `record_event` (보안 감사 로그), SERVICE api 의 처리하지 못한 예외(`app.exception.unhandled`), OPS `app/events.py` `EventLog.emit` (인프라 이벤트 24종, OPS PR #10)
- 받는 쪽: service DB `sec_audit_log.payload`, incident DB `inf_incident_history.detail_body`, 통합 API 가 매무새 이벤트를 저장하는 ops DB `sec_event`, `inf_service_event`([service-ingest.md](service-ingest.md)), Loki(`logger=ops.event`), 와치냥 Web 히스토리, 사건 보고서
- 기준 파일: [`schemas/common-event-1.0.schema.json`](schemas/common-event-1.0.schema.json), 예시 [`fixtures/events/`](../fixtures/events/)
- 바꿀 때: 세 팀 함께 리뷰. 결정 배경은 [adr 0004](../adr/0004-common-event-format.md)

보안 감사 로그와 인프라 이벤트는 다른 저장소, 다른 DB 에 쓰지만 형식은 하나다. RDS 인스턴스 수나 DB, 스키마 배치와 상관없이 이 형식은 같다. 변환은 각자 그 자리에서 한다. 감사 로그는 로그인 처리와 같은 트랜잭션에서, 인프라 이벤트는 OPS 안에서 JSON 으로 바꾼다. 중앙 변환기는 두지 않는다. 대신 이 문서와 스키마가 규칙의 원천이고, 두 저장소 CI 가 계약 테스트로 맞는지 확인한다.

## 고정 형태

모든 이벤트는 **키 구성이 한 글자도 다르지 않다**. 화면, 보고서 코드가 이벤트 종류마다 키가 있는지 확인하지 않아도 되게 하려는 것이다.

1. **키를 빼지 않는다.** 값이 없으면 `null` 을 넣는다. 빈 문자열 `""`, 빈 객체 `{}` 는 쓰지 않는다.
2. **객체는 항상 객체다.** `actor`, `error`, `security`, `infra` 와 그 안의 묶음은 `null` 이 될 수 없다. 안쪽 값만 `null` 이 된다.
3. **보안 값은 `security`, 인프라 값은 `infra` 에 넣는다.** 두 묶음은 모든 이벤트에 항상 있다. 보안 이벤트는 `infra` 안의 값이 모두 `null`, 인프라 이벤트는 `security` 안의 값이 모두 `null` 이다.
4. **자유 형식 칸은 없다.** 아래 트리에 없는 키는 어느 깊이에도 넣을 수 없다. 새 값이 필요하면 이 문서와 스키마를 먼저 고친다.

키는 모두 71개(객체 포함 키 경로 기준)다. 스키마의 `required` 와 `additionalProperties: false` 가 모든 객체에 걸려 있어, 키를 빼거나 더하면 계약 테스트가 실패한다.

## 전체 키 트리

`?` 는 값이 `null` 일 수 있다는 뜻이다. 괄호 안은 최대 길이다.

```text
schema_version          "1.0"
event_id                UUID 소문자 (36)
timestamp               UTC, 밀리초, Z (24)            예: 2026-11-30T05:12:30.120Z
tenant_id               문자열 (64)
service                 소문자, 숫자, - (64)
environment             production | development | local | test
source                  application | container | cloud | collector
category                security | audit | infrastructure | application
event_name              점으로 나눈 소문자 (64)
level                   DEBUG | INFO | WARN | ERROR | FATAL
outcome                 success | failure | unknown
request_id              문자열? (64)
incident_id             INF-YYYYMMDD-NNN? | SEC-YYYYMMDD-NNN?
actor
  ref                   가명?                           시스템이 낸 이벤트는 null
error
  code                  대문자_밑줄? (64)
security
  rule_id               문자열? (32)                    예: A-01
  subject_ref           가명?                           로그인 ID
  ip_ref                가명?
  session_ref           가명?
  resource_type         문자열? (32)
  resource_ref          가명?
  failed_count          정수?                           지금까지 실패한 횟수
  lock_threshold        정수?                           잠금 기준 횟수(설정값)
  revoked_count         정수?                           폐기한 토큰 수
infra
  alert
    name                문자열? (128)                   Alertmanager alertname
    fingerprint         문자열? (64)
    severity            critical | warning | info | unknown | null
    status              firing | resolved | null
    group_size          정수?                           한 웹훅에 묶여 온 알림 수
    deduplicated        참거짓?
  target
    cluster             문자열? (63)
    namespace           문자열? (63)
    app                 문자열? (63)
    container           문자열? (63)
    pod                 문자열? (253)
  deploy
    image               문자열? (300)
    previous            문자열? (300)
    commit              문자열? (40)
    deployed_at         UTC, 밀리초, Z?
    by_rollback         참거짓?
  ai
    node                문자열? (64)                    classify, root_cause 등 단계
    model               문자열? (64)
    tokens_in           정수?
    tokens_out          정수?
    usd_micros          정수?                           호출 비용, 백만분의 1달러
    cache_hit           참거짓?
    llm_call_id         정수?
    doc_count           정수?                           검색한 런북 수
    spent_usd_micros    정수?                           장애 하나에 쓴 누적 비용
  evidence
    has_stacktrace      참거짓?
  action
    type                rollback | fix_deploy | notify | null
    result              문자열? (32)
    pr                  정수?
  elapsed_sec           정수?                           경보 시작부터 분석 완료까지 걸린 초. `inf.incident.closed` 만
  reason_code           문자열? (64)
  report_hash           SHA-256 16진수 64자?
privacy
  policy_version        문자열 (16)                     지금 "2.0"
  key_version           v<숫자>                         지금 "v1"
  status                "sanitized"
  methods               ["field_policy", "hmac"]
```

## 값 규칙

| 항목 | 규칙 |
| --- | --- |
| 비어 있는 값 | `null`. 빈 문자열, 빈 객체, 키 생략은 모두 거절 |
| 시각 | `timestamp`, `deploy.deployed_at` 모두 UTC, 밀리초 3자리, `Z`. `+09:00` 같은 오프셋은 쓰지 않는다. KST 로 바꾸는 것은 화면에서만 한다 |
| 돈 | 실수(float) 금지. 백만분의 1달러 정수(`usd_micros`)로 넣는다. $0.031 은 `31000` |
| 배열 | `privacy.methods` 하나뿐이다. 다른 곳에는 배열을 두지 않는다 |
| 정해진 값 | `level`, `outcome`, `category`, `source`, `environment`, `alert.severity`, `alert.status`, `action.type` 은 위 목록 밖의 값을 거절 |
| 사건 번호 | `INF-YYYYMMDD-NNN`(인프라 장애), `SEC-YYYYMMDD-NNN`(보안 사건). `INC-` 는 쓰지 않는다. 와치냥 웹은 인프라 장애, 통합 API 는 보안 사건에 써서 뜻이 달랐다. 날짜는 한국 날짜, `NNN` 은 그날의 순번으로 `001` 부터 세 자리로 채운다. 하루 999건까지다. 자리 수가 같아 문자열 정렬이 곧 시간 순서다. 이 규칙 전에 만든 두 자리 번호(`INF-20261213-01`)는 바꾸지 않는다. 감사 로그 해시 체인에 들어가 있기 때문이다. 스키마는 두 자리와 세 자리를 모두 받는다 |

## 크기

바이트 수를 완전히 같게 만들 수는 없다. 값 길이가 이벤트마다 다르기 때문이다. 대신 키 구성은 같고, 모든 문자열에 최대 길이가 있어 최대 크기가 정해진다.

- 고정 길이: `event_id` 36자, `timestamp` 24자, `incident_id` 16자(이 규칙 전 번호는 15자), `report_hash` 64자, 가명은 `<종류>_v1_` 뒤 64자
- 예시 4개의 실제 크기(공백 없는 JSON): 1,327 ~ 1,466 바이트

## 이름 규칙

- `event_name` 은 `<도메인>.<대상>.<동작>` 이다. 소문자와 `_`, 점으로 나눈다. 동작은 과거형 분사(`opened`, `clicked`, `failed`)로 쓴다.
- 도메인 접두사: 인프라 `inf.`(예: `inf.alert.received`), 인증 `auth.`(예: `auth.login_failed`), 감시 대상 서비스의 애플리케이션 `app.`(예: `app.exception.unhandled`).

감시 대상 서비스가 통합 API 로 보내는 애플리케이션 이벤트:

| event_name | category | 언제 | 채우는 값 |
| --- | --- | --- | --- |
| `app.exception.unhandled` | `application` | 처리하지 못한 예외 하나마다 | `level=ERROR`, `outcome=failure`, `request_id`, `error.code`(예외 클래스 대문자_밑줄), `infra.target.namespace`, `app`, `container`, `pod`. 스택트레이스는 넣지 않는다 |

자세한 값과 예시는 [service-ingest.md](service-ingest.md) 에 있다.
- 정규식: `^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$`

## 가명 처리

사람, IP, 세션처럼 개인을 알아볼 수 있는 값은 원문 대신 가명(ref)만 넣는다.

- 이메일, IP, 전화번호, Discord 사용자 ID, 토큰, 비밀번호는 어느 칸에도 원문으로 넣지 않는다.
- 모든 저장소가 아래 한 가지 방법으로 만든다. 다른 서비스가 와치냥에 붙을 때도 같다.

| 단계 | 규칙 |
| --- | --- |
| 1. 값 정리 | 앞뒤 공백을 없애고 소문자로 바꾼다 (`raw.strip().lower()`) |
| 2. HMAC 입력 | JSON 배열 `["audit", tenant_id, 종류, 정리한 값]`. 구분자에 공백이 없고, ASCII 밖의 글자는 `\uXXXX` 로 쓴다. 파이썬: `json.dumps([...], separators=(",", ":"))` |
| 3. HMAC | HMAC-SHA256(저장소의 가명 키, 2의 UTF-8 바이트), 16진수 64자 전체. 자르지 않는다 |
| 4. 결과 | `<종류>_v<키 버전>_<3의 64자>`. 예: `op_v1_30d6...` |

- 종류는 소문자 영어다: `usr`(서비스 사용자), `login`(입력한 로그인 ID), `ip`, `sess`, `res`(대상 자원), `op`(운영자, Discord 사용자 ID).
- 배열 첫 값 `"audit"` 은 용도 표시다. SERVICE 가 이미 이 값으로 가명을 쌓았으므로 모든 저장소가 그대로 쓴다.
- ASCII 밖 글자를 `\uXXXX` 로 쓰는 것은 해시용 정규화 JSON(UTF-8 그대로)과 다르다. 이것도 SERVICE 에 이미 쌓인 가명과 같게 하려는 것이다.
- 키는 저장소마다 따로 둔다(SERVICE `AUDIT_HMAC_KEY`, OPS `ACTOR_HMAC_KEY`). 운영자와 서비스 사용자는 서로 이어 볼 일이 없고, 한쪽 키가 새도 다른 쪽 가명은 안전하다. 키는 32자 이상이다.
- 키를 바꾸면 키 버전을 올린다(`v1` → `v2`). `privacy.key_version` 도 같이 바꾼다.
- 기준 구현은 [`tools/check_contracts.py`](../tools/check_contracts.py) 의 `pseudonym_ref`, 시험용 공개 키로 만든 기대값은 [`fixtures/events/pseudonym-vectors.json`](../fixtures/events/pseudonym-vectors.json) 이다.

## 정규화와 해시

해시를 계산할 때는 저장된 JSON 텍스트가 아니라 아래 규칙으로 다시 만든 문자열을 쓴다. PostgreSQL JSONB 는 저장하면서 키 순서와 공백을 바꾸기 때문이다. 고정 형태라 `null` 값도 늘 같은 자리에 들어가므로, 두 저장소가 같은 입력에서 같은 해시를 낸다.

| 이름 | 규칙 |
| --- | --- |
| 정규화 JSON | 키 정렬, 구분자 `,` 와 `:` 뒤 공백 없음, 한글 등은 이스케이프 없이 UTF-8, `null` 은 그대로, 배열 순서는 유지. 파이썬: `json.dumps(p, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)` |
| 감사 로그 체인 해시 | `sha256(<앞 행 hash 또는 빈 문자열> + "\|" + <정규화 JSON>)` 의 16진수 |
| 단일 문서 해시(`report_hash` 등) | `sha256(<정규화 JSON>)` 의 16진수 |

[`fixtures/events/canonical-vectors.json`](../fixtures/events/canonical-vectors.json) 에 입력과 기대 결과가 있다. 기준 구현은 [`tools/check_contracts.py`](../tools/check_contracts.py) 의 `canonical_json`, `chain_hash`, `content_hash` 다.

## 버전

키를 더하거나 빼면 모든 이벤트의 형태가 바뀌므로 `schema_version` 을 올린다(1.0 → 1.1). 값의 허용 목록만 넓히는 변경(예: `action.type` 에 새 값)도 같은 PR 에서 버전을 올린다. 받는 쪽은 `schema_version` 을 보고 형태를 고른다.

## 계약 테스트 (SERVICE, OPS 에 넣을 것)

각 저장소 CI 가 이 레포를 함께 받아 세 가지를 확인한다.

1. 자기 코드가 만든 이벤트(SERVICE `record_event`, OPS `EventLog.emit`)가 스키마를 통과한다.
2. 그 이벤트의 키 경로가 `fixtures/events/valid/` 예시와 같다(고정 형태).
3. 자기 해시 함수가 `canonical-vectors.json` 과 같은 결과를 낸다.
4. 자기 가명 함수가 `pseudonym-vectors.json` 과 같은 결과를 낸다(벡터의 시험용 키를 넣어서).

```yaml
# .github/workflows/<기존 테스트 워크플로>.yml 에 더할 단계
- uses: actions/checkout@v4
  with:
    repository: saebyeok-baesong/SPEC-watch-nyang
    path: spec
- run: pip install "jsonschema>=4.18"
- run: pytest tests/test_event_contract.py   # SPEC_DIR=spec
```

```python
# tests/test_event_contract.py (예시)
import json, os
from pathlib import Path
from jsonschema import Draft202012Validator

SPEC = Path(os.environ.get("SPEC_DIR", "spec"))
schema = json.loads((SPEC / "contracts/schemas/common-event-1.0.schema.json").read_text())
validator = Draft202012Validator(schema)
sample = json.loads((SPEC / "fixtures/events/valid/infra-alert-received.json").read_text())

def key_paths(v, prefix=""):
    if not isinstance(v, dict):
        return []
    out = []
    for k, x in v.items():
        p = f"{prefix}.{k}" if prefix else k
        out += [p] + key_paths(x, p)
    return sorted(out)

def test_emitted_event_matches_common_format():
    payload = make_event_with_real_code()   # 각 저장소의 실제 함수로 이벤트 하나를 만든다
    assert list(validator.iter_errors(payload)) == []
    assert key_paths(payload) == key_paths(sample)

def test_hash_matches_vectors():
    for v in json.loads((SPEC / "fixtures/events/canonical-vectors.json").read_text()):
        if "chain_hash" in v:
            assert my_chain_hash(v["prev_hash"], v["payload"]) == v["chain_hash"]

def test_pseudonym_matches_vectors():
    for v in json.loads((SPEC / "fixtures/events/pseudonym-vectors.json").read_text()):
        assert my_pseudonym(v["key"], v["tenant_id"], v["kind"], v["raw"]) == v["ref"]
```

이 레포의 [`contracts.yml`](../.github/workflows/contracts.yml) 은 스키마, 예시, 벡터가 서로 맞는지와 예시들의 키 경로가 같은지만 본다.

## 구현에 필요한 변경

지금 두 저장소는 값이 없으면 키를 빼고, 부가 정보를 자유 형식 `meta` 에 담는다. 고정 형태로 바꾸려면 아래처럼 옮긴다. 이벤트를 조립하는 함수 한 곳씩만 고치면 된다.

### SERVICE `record_event` (보안, 풀스택)

| 지금 | 고정 형태 |
| --- | --- |
| `actor: null` | `actor: {"ref": null}` |
| `subject.login_ref` | `security.subject_ref` |
| `ip.ref`, `session.ref` | `security.ip_ref`, `security.session_ref` |
| `resource.type`, `resource.ref` | `security.resource_type`, `security.resource_ref` |
| `rule_id` | `security.rule_id` |
| `meta.attempts` (설정값 `login_lock_max_attempts`) | `security.lock_threshold` |
| `meta.failed_count` | `security.failed_count` |
| 잠금이 걸린 순간의 실패 횟수 | `security.failed_count` 에 `lock_threshold` 와 같은 값. 코드가 `failed_login_count` 를 0 으로 되돌린 뒤 이벤트를 남기므로 그 칸을 읽으면 안 된다 |
| `meta.revoked_count` | `security.revoked_count` |
| `error` 가 없으면 키 생략 | `error: {"code": null}` |
| `incident_id` 가 없으면 키 생략 | `incident_id: null` |
| `infra` 없음 | 값이 모두 `null` 인 `infra` 묶음 |

### OPS `EventLog.emit` (인프라)

| 지금 | 고정 형태 |
| --- | --- |
| `actor: null` | `actor: {"ref": null}` |
| `alert.name`, `fingerprint`, `severity`, `status` | `infra.alert.*` 같은 이름 |
| `meta.alerts_in_group` | `infra.alert.group_size` |
| `meta.deduplicated`, `meta.reason` | `infra.alert.deduplicated`, `infra.reason_code` |
| `target` (값 없는 키는 뺌) | `infra.target` 의 5개 키를 모두 두고 없으면 `null` |
| `deploy.image`, `previous`, `commit`, `deployed_at`, `by_rollback` | `infra.deploy.*`. `deployed_at` 은 `Z` 형식으로 바꾼다 |
| `ai.usd` (실수) | `infra.ai.usd_micros` (정수) |
| `ai.node`, `model`, `tokens_in`, `tokens_out`, `cache_hit`, `llm_call_id` | `infra.ai.*` 같은 이름 |
| `meta.docs`, `meta.doc_ids` | `infra.ai.doc_count`. 문서 ID 목록은 DB 에 있으므로 이벤트에서 뺀다 |
| `meta.spent_usd` (실수) | `infra.ai.spent_usd_micros` (정수) |
| `meta.outcome` | `infra.reason_code`. 지금 `reason_code` 에 넣던 `budget` 대신 분석 결과 값(`budget_exceeded` 등)을 그대로 쓴다 |
| `meta.elapsed_sec` (실수) | `infra.elapsed_sec` (정수). INFRA 대시보드(`gitops/monitoring/dashboard-ops.yaml`)가 읽는 경로도 같이 바꾼다 |
| `meta.stacktrace` | `infra.evidence.has_stacktrace` |
| `meta.pod_logs`, `meta.pod_events`, `meta.deploy` | 뺀다. 근거 원본은 `inf_incident_info.incident` 에 있고, 배포를 찾았는지는 `infra.deploy.image` 로 안다 |
| `meta.incident` (없는 장애를 누른 클릭의 버튼 값) | 뺀다. `incident_id` 는 `null`, `infra.reason_code` 는 `unknown_incident`. 버튼 값은 장애 번호 형식이 아니다 |
| `meta.channel` | 뺀다. 지금은 Discord 하나뿐이다 |
| `action.type`, `result`, `pr` | `infra.action.*` |
| `error_code` | `error.code`. 예외 이름은 대문자_밑줄로 바꾼다(`RuntimeError` → `RUNTIME_ERROR`) |
| `alert.severity` 에 목록 밖의 값 | `unknown` |
| `actor_ref`: 원문을 HMAC 해 16자로 자름 | 위 "가명 처리" 방식(JSON 배열 입력, 64자) |
| `security` 없음 | 값이 모두 `null` 인 `security` 묶음 |

## 맞출 것

| 차이 | 보안(SERVICE) | 인프라(OPS #10) | 제안 | 담당 |
| --- | --- | --- | --- | --- |
| 사건 번호 날짜 | `INC-` 의 날짜가 UTC | `INF-` 의 날짜가 KST | 둘 다 KST. 화면, 일일 집계가 한국 날짜 기준이다 | 보안, 풀스택 |
| 사건 번호 자리 수 | `INC-YYYYMMDD-NN`, 100건부터 세 자리 | `INF-YYYYMMDD-NN`, 100건부터 세 자리 | 둘 다 처음부터 세 자리(`-001`). 자리 수가 바뀌면 문자열 정렬이 틀어진다(`-100` 이 `-11` 보다 앞) | 풀스택, 인프라 |
| 사건 번호 겹침 | 그날 건수 + 1, 잠금 없음. 동시에 두 건이면 같은 번호가 나와 하나가 저장에 실패한다 | DB 잠금 후 그날 최댓값 + 1 | OPS 와 같게 잠금을 걸고 최댓값 + 1 로 매긴다 | 풀스택 |
| 사건 열림 이벤트 이름 | `incident.opened` (도메인 접두사 없음) | `inf.incident.opened` | 보안 사건은 `sec.incident.opened` 처럼 접두사를 붙인다 | 보안 |
| stdout 에도 남기는가 | stdout 과 DB 둘 다. `LOG_FORMAT=json` 이면 같은 payload 를 한 줄로 낸다. 와치냥은 이 줄을 Loki 에서 읽지 않고, 같은 payload 를 통합 API 로 받는다([adr 0006](../adr/0006-service-events-to-ingest-api.md)) | stdout(`logger=ops.event`)과 DB 둘 다 | 가명 처리된 보안 이벤트가 Loki 보관 기간 동안 남아도 되는지 확인한다 | 보안 |
| `environment` 값 | 클러스터 설정이 `APP_ENV=dev` 라 목록에 없는 값이다 | `development` | 이벤트를 만들 때 `dev` 를 `development` 로 바꾼다 | 풀스택 |
| `service` 값 | 코드가 아직 옛 이름 `watchnyang-api` 를 낸다 | `watchnyang-ops-api`, `-worker`, `-approvals` | 매무새 api 는 `maemusae-api` | 풀스택 |
| 기존 감사 로그 행 | 지금 형태로 쌓인 행이 있다 | 해당 없음 | 기존 행은 그대로 둔다. 각 행의 해시는 그 행의 `payload` 로 다시 계산하므로 체인은 이어진다. 화면은 `schema_version` 이 없거나 형태가 다른 옛 행을 따로 읽는다 | 풀스택 |
