# 보안, 인프라 공통 이벤트 형식 1.0

- 보내는 쪽: SERVICE `app/audit/service.py` `record_event` (보안 감사 로그), OPS `app/events.py` `EventLog.emit` (인프라 이벤트 24종, OPS PR #10)
- 받는 쪽: service DB `sec_audit_log.payload`, incident DB `inf_incident_history.detail_body`, Loki(`logger=ops.event`), 와치냥 Web 히스토리, 사건 보고서
- 기준 파일: [`schemas/common-event-1.0.schema.json`](schemas/common-event-1.0.schema.json), 예시 [`fixtures/events/`](../fixtures/events/)
- 바꿀 때: 세 팀 함께 리뷰. 결정 배경은 [adr 0004](../adr/0004-common-event-format.md)

보안 감사 로그와 인프라 이벤트는 다른 저장소, 다른 DB 에 쓰지만 바깥 형식은 하나다. RDS 인스턴스 수나 DB, 스키마 배치와 상관없이 이 형식은 같다. 변환은 각자 그 자리에서 한다. 감사 로그는 로그인 처리와 같은 트랜잭션에서, 인프라 이벤트는 OPS 안에서 JSON 으로 바꾼다. 중앙 변환기는 두지 않는다. 대신 이 문서와 스키마가 규칙의 원천이고, 두 저장소 CI 가 계약 테스트로 맞는지 확인한다.

## 공통 필드 (모든 이벤트)

| 필드 | 필수 | 형식 | 비고 |
| --- | --- | --- | --- |
| `schema_version` | 예 | `"1.0"` | 필드를 빼거나 뜻을 바꾸면 올린다. 필드 추가는 그대로 둔다 |
| `event_id` | 예 | UUID 소문자 | 같은 일을 다시 내면 같은 ID 가 되게 할 수 있다(OPS 는 UUIDv5) |
| `timestamp` | 예 | `YYYY-MM-DDTHH:MM:SS.mmmZ` | UTC, 밀리초 3자리, `Z`. `+09:00` 같은 오프셋은 쓰지 않는다. 화면에서만 KST 로 바꾼다 |
| `tenant_id` | 예 | 문자열 | 지금은 `watchnyang-default` |
| `service` | 예 | 소문자, 숫자, `-` | `watchnyang-api`, `watchnyang-ops-api` |
| `environment` | 예 | 문자열 | `production`, `development`, `local` |
| `source` | 예 | `application` `container` `cloud` `collector` | 이벤트를 만든 자리 |
| `category` | 예 | `security` `audit` `infrastructure` `application` | 보안 감사는 `security`. 사람의 조치는 `audit` |
| `event_name` | 예 | 점으로 나눈 소문자, `_` 허용 | 아래 "이름 규칙" |
| `level` | 예 | `DEBUG` `INFO` `WARN` `ERROR` `FATAL` | |
| `outcome` | 예 | `success` `failure` `unknown` | |
| `actor` | 예 | `null` 또는 `{"ref": <가명>}` | 시스템이 낸 이벤트는 `null`. 키는 항상 둔다 |
| `privacy` | 예 | `{policy_version, key_version, status, methods}` | 지금은 `{"policy_version":"2.0","key_version":"v1","status":"sanitized","methods":["field_policy","hmac"]}` |
| `request_id` | 아니오 | 문자열 또는 `null` | 요청에서 시작한 이벤트면 넣는다. 없을 때 SERVICE 는 `null`, OPS 는 키를 뺀다. 둘 다 허용 |
| `incident_id` | 아니오 | `INC-YYYYMMDD-NN`(보안) 또는 `INF-YYYYMMDD-NN`(인프라) | 사건, 장애에 붙은 이벤트 |
| `error` | 아니오 | `{"code": "대문자_밑줄"}` | 예: `INVALID_CREDENTIALS` |
| `meta` | 아니오 | 객체 | 이벤트별 부가 정보. 아래 금지 항목을 지킨다 |

스키마는 위 필드와 아래 도메인 필드 밖의 최상위 키를 거절한다(`additionalProperties: false`). 오타나 몰래 늘어난 필드를 계약 테스트가 잡게 하려는 것이다. 새 필드가 필요하면 이 문서와 스키마를 먼저 고친다.

## 도메인 필드

| 쓰는 쪽 | 필드 | 형식 |
| --- | --- | --- |
| 보안 | `subject` | `{"login_ref": <가명>}` |
| 보안 | `ip`, `session` | `{"ref": <가명>}` |
| 보안 | `resource` | `{"type": 문자열, "ref": <가명>}` |
| 보안 | `rule_id` | 탐지 규칙 ID, 예: `A-01` |
| 인프라 | `alert`, `target`, `deploy`, `ai`, `action` | 객체. 안쪽 키는 OPS 설계 문서를 따른다 |
| 인프라 | `reason_code` | 문자열 |
| 인프라 | `report_hash` | SHA-256 16진수 64자. 아래 "해시" |

## 이름 규칙

- `event_name` 은 `<도메인>.<대상>.<동작>` 이다. 소문자와 `_`, 점으로 나눈다. 동작은 과거형 분사(`opened`, `clicked`, `failed`)로 쓴다.
- 도메인 접두사: 인프라 `inf.`(예: `inf.alert.received`), 인증 `auth.`(예: `auth.login_failed`).
- 정규식: `^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$`

## 가명 처리

사람, IP, 세션처럼 개인을 알아볼 수 있는 값은 원문 대신 가명(ref)만 넣는다.

- 형식: `<종류>_v<키 버전>_<HMAC-SHA256 16진수>`. 종류는 `usr`, `login`, `ip`, `sess`, `res`, `op` 같은 소문자다.
- 이메일, IP, 전화번호, Discord 사용자 ID, 토큰, 비밀번호는 어느 필드에도 원문으로 넣지 않는다. `meta`, `alert`, `action` 안도 같다.
- HMAC 키는 쓰는 쪽 저장소 안에만 둔다. 변환기를 따로 두지 않는 이유다.

## 정규화와 해시

해시를 계산할 때는 저장된 JSON 텍스트가 아니라 아래 규칙으로 다시 만든 문자열을 쓴다. PostgreSQL JSONB 는 저장하면서 키 순서와 공백을 바꾸기 때문이다.

| 이름 | 규칙 |
| --- | --- |
| 정규화 JSON | 키 정렬, 구분자 `,` 와 `:` 뒤 공백 없음, 한글 등은 이스케이프 없이 UTF-8, `null` 은 그대로, 배열 순서는 유지. 파이썬: `json.dumps(p, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)` |
| 감사 로그 체인 해시 | `sha256(<앞 행 hash 또는 빈 문자열> + "\|" + <정규화 JSON>)` 의 16진수 |
| 단일 문서 해시(`report_hash` 등) | `sha256(<정규화 JSON>)` 의 16진수 |
| 해시 대상에 넣지 않는 값 | 실수(float). 언어마다 표기가 달라 해시가 어긋난다. 금액, 비율은 문자열이나 정수(예: 마이크로 달러)로 넣는다 |

[`fixtures/events/canonical-vectors.json`](../fixtures/events/canonical-vectors.json) 에 입력과 기대 결과가 있다. 기준 구현은 [`tools/check_contracts.py`](../tools/check_contracts.py) 의 `canonical_json`, `chain_hash`, `content_hash` 다.

## 계약 테스트 (SERVICE, OPS 에 넣을 것)

각 저장소 CI 가 이 레포를 함께 받아 두 가지를 확인한다.

1. 자기 코드가 만든 이벤트(SERVICE `record_event`, OPS `EventLog.emit`)가 스키마를 통과한다.
2. 자기 해시 함수가 `canonical-vectors.json` 과 같은 결과를 낸다.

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

def test_emitted_event_matches_common_format():
    payload = make_event_with_real_code()   # 각 저장소의 실제 함수로 이벤트 하나를 만든다
    assert list(validator.iter_errors(payload)) == []

def test_hash_matches_vectors():
    for v in json.loads((SPEC / "fixtures/events/canonical-vectors.json").read_text()):
        if "chain_hash" in v:
            assert my_chain_hash(v["prev_hash"], v["payload"]) == v["chain_hash"]
```

이 레포의 [`contracts.yml`](../.github/workflows/contracts.yml) 은 스키마, 예시, 벡터가 서로 맞는지만 본다.

## 지금 구현과 다른 점 (맞출 것)

스키마는 두 저장소의 지금 출력을 통과시키도록 잡았다. 아래는 통과는 하지만 하나로 맞추면 좋은 차이다.

| 차이 | 보안(SERVICE) | 인프라(OPS #10) | 제안 | 담당 |
| --- | --- | --- | --- | --- |
| 가명 길이와 입력 | 64자. HMAC 입력은 JSON 배열 `["audit", tenant_id, 종류, 소문자 정리한 값]` | 16자로 자름. HMAC 입력은 원문 그대로 | SERVICE 방식으로 통일(64자, JSON 배열 입력) | 인프라 |
| 사건 번호 날짜 | `INC-` 의 날짜가 UTC | `INF-` 의 날짜가 KST | 둘 다 KST. 화면, 일일 집계가 한국 날짜 기준이다 | 보안, 풀스택 |
| 사건 열림 이벤트 이름 | `incident.opened` (도메인 접두사 없음) | `inf.incident.opened` | 보안 사건은 `sec.incident.opened` 처럼 접두사를 붙인다 | 보안 |
| 해시 대상의 실수 | 해당 없음 | `meta.spent_usd` 가 실수 | `report_hash` 를 계산할 때는 문자열이나 정수로 바꾼다 | 인프라 |
| stdout 에도 남기는가 | DB 에만 쓴다 | stdout(`logger=ops.event`)과 DB 둘 다 | 보안 이벤트도 Loki 에서 함께 볼지 정한다 | 보안 |
