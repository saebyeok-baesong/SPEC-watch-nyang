"""SPEC 계약 자체 검사. CI(.github/workflows/contracts.yml)와 로컬에서 같은 명령으로 돈다.

    python tools/check_contracts.py              # 검사
    python tools/check_contracts.py --vectors    # 정규화 테스트 벡터를 다시 만든다 (규칙을 바꿨을 때만)

공통 이벤트 형식(contracts/common-event-format.md):
- fixtures/events/valid/*.json 은 스키마를 통과해야 한다
- fixtures/events/invalid/*.json 은 스키마에 걸려야 한다
- fixtures/events/canonical-vectors.json 의 정규화 문자열과 해시가 아래 기준 구현과 같아야 한다
- 통과 예시들은 키 경로가 모두 같아야 한다(고정 형태). 다르면 스키마가 형태를 놓친 것이다
- fixtures/events/pseudonym-vectors.json 의 가명이 아래 기준 구현과 같아야 한다

장애 통계(contracts/incident-metrics.md):
- fixtures/incident-metrics/valid/*.json 은 스키마와 metrics_errors 를 통과하고, invalid/*.json 은 둘 중 하나에 걸려야 한다

트레이스 읽기(contracts/traces-read.md):
- fixtures/traces/<이름>/valid/*.json 은 contracts/schemas/<이름>.schema.json 을 통과하고, invalid/*.json 은 걸려야 한다

이벤트와 로그 줄 읽기(contracts/events-logs-read.md):
- fixtures/reads/<이름>/ 을 트레이스와 같은 방법으로 검사한다. 이벤트는 공통 이벤트 형식 1.0 도 지켜야 한다

HTTP 지표 요약(contracts/metrics-summary.md):
- fixtures/reads/metrics-summary/ 를 위와 같은 방법으로 검사한다

canonical_json, chain_hash, content_hash, pseudonym_ref 는 기준 구현이다.
SERVICE, OPS 는 같은 결과를 내는지 이 벡터로 테스트한다.
"""
import hashlib
import hmac
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import best_match
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "contracts/schemas/common-event-1.0.schema.json"
EVENTS = ROOT / "fixtures/events"
VECTORS = EVENTS / "canonical-vectors.json"
PSEUDONYMS = EVENTS / "pseudonym-vectors.json"
METRICS_SCHEMA = ROOT / "contracts/schemas/incident-metrics.schema.json"
METRICS = ROOT / "fixtures/incident-metrics"
READS = ROOT / "fixtures/reads"
TRACES = ROOT / "fixtures/traces"  # 두 곳 모두 폴더 이름 = contracts/schemas/<이름>.schema.json

# 벡터와 예시를 만들 때만 쓰는 공개 키. 실제 키는 각 저장소의 비밀 값이다
TEST_KEY = "watchnyang-spec-test-key-not-a-secret-v1"
TENANT = "watchnyang-default"


def canonical_json(payload: dict) -> str:
    """해시 대상 문자열. 키 정렬, 공백 없는 구분자, 한글은 그대로(UTF-8)."""
    return json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def chain_hash(prev_hash: str | None, payload: dict) -> str:
    """감사 로그 해시 체인. 첫 행은 prev_hash 가 없어 빈 문자열을 쓴다."""
    return hashlib.sha256(f"{prev_hash or ''}|{canonical_json(payload)}".encode()).hexdigest()


def content_hash(payload: dict) -> str:
    """체인이 아닌 단일 문서 해시(report_hash 등)."""
    return hashlib.sha256(canonical_json(payload).encode()).hexdigest()


def pseudonym_ref(key: str, tenant_id: str, kind: str, raw: str, key_version: str = "v1") -> str:
    """가명. HMAC-SHA256(키, JSON 배열 ["audit", tenant_id, kind, 앞뒤 공백 없앤 소문자 값]).

    JSON 배열은 구분자에 공백이 없고, ASCII 밖의 글자는 \\uXXXX 로 쓴다(파이썬 json.dumps 기본값).
    SERVICE 가 이미 이 방식으로 쌓은 가명과 같아야 하므로 바꾸지 않는다.
    """
    msg = json.dumps(["audit", tenant_id, kind, raw.strip().lower()], separators=(",", ":")).encode()
    return f"{kind}_{key_version}_{hmac.new(key.encode(), msg, hashlib.sha256).hexdigest()}"


def build_pseudonyms() -> list[dict]:
    cases = [
        ("로그인 ID, 앞뒤 공백과 대문자는 정리한다", "login", "  Kim.Mingyu@Example.com "),
        ("IP", "ip", "203.0.113.7"),
        ("Discord 사용자 ID(운영자)", "op", "123456789012345678"),
        ("CLI 승인자, ASCII 밖 글자", "op", "cli:김민규"),
    ]
    return [{"name": n, "key": TEST_KEY, "tenant_id": TENANT, "kind": k, "raw": r,
             "message": json.dumps(["audit", TENANT, k, r.strip().lower()], separators=(",", ":")),
             "ref": pseudonym_ref(TEST_KEY, TENANT, k, r)} for n, k, r in cases]


def key_paths(value, prefix: str = "") -> list[str]:
    """객체 안의 모든 키 경로. 고정 형태인지 비교할 때 쓴다. 배열 안은 보지 않는다."""
    if not isinstance(value, dict):
        return []
    paths = []
    for k, v in value.items():
        path = f"{prefix}.{k}" if prefix else k
        paths.append(path)
        paths += key_paths(v, path)
    return sorted(paths)


def _load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def build_vectors() -> list[dict]:
    first = _load(EVENTS / "valid/security-auth-login-failed.json")
    second = _load(EVENTS / "valid/infra-rollback-clicked.json")
    korean = {"b": 1, "a": {"메모": "롤백 승인", "z": None, "y": [3, 1]}}
    h1 = chain_hash(None, first)
    return [
        {"name": "첫 감사 행(prev_hash 없음)", "prev_hash": None, "payload": first,
         "canonical": canonical_json(first), "chain_hash": h1},
        {"name": "다음 행(앞 행 해시를 이음)", "prev_hash": h1, "payload": second,
         "canonical": canonical_json(second), "chain_hash": chain_hash(h1, second)},
        {"name": "키 정렬, 한글, null, 배열 순서 유지", "prev_hash": None, "payload": korean,
         "canonical": canonical_json(korean), "content_hash": content_hash(korean)},
    ]


def metrics_errors(body: dict) -> list[str]:
    """스키마로 쓸 수 없는 규칙. 비율은 건수에서 나오고, 구간은 서로 이어져야 한다. 스키마를 통과한 본문만 받는다."""
    http = body["http"]
    if http is None:
        return []

    def span(w: dict) -> tuple[datetime, datetime]:
        return datetime.fromisoformat(w["start"]), datetime.fromisoformat(w["end"])

    errors = []
    for w in (http["incident"], http["before"], http["previous_day"], *http["series"]):
        if w["requests"] and w["server_errors"] > w["requests"]:
            errors.append(f"{w['start']}: server_errors 가 requests 보다 크다")
        elif w["requests"] and w["error_rate"] != round(w["server_errors"] / w["requests"], 4):
            errors.append(f"{w['start']}: error_rate 가 server_errors / requests 와 다르다")
    start, end = span(http["incident"])
    day = timedelta(days=1)
    if not start < end <= start + day:
        errors.append("incident 는 0보다 길고 24시간을 넘지 않는다")
    if span(http["before"]) != (start - timedelta(hours=1), start):
        errors.append("before 는 incident 바로 앞 1시간이다")
    if span(http["previous_day"]) != (start - day, end - day):
        errors.append("previous_day 는 incident 의 24시간 전이다")
    step, at = timedelta(seconds=http["step_sec"]), start - timedelta(hours=1)
    for w in http["series"]:
        if span(w) != (at, min(at + step, end)):
            errors.append(f"series {w['start']}: step_sec 간격으로 이어지지 않는다")
            break
        at += step
    else:
        if at < end:
            errors.append("series 가 incident 끝까지 이어지지 않는다")
    return errors


def check_metrics() -> list[str]:
    validator = Draft202012Validator(_load(METRICS_SCHEMA))
    failed = []
    for kind in ("valid", "invalid"):
        for p in sorted((METRICS / kind).glob("*.json")):
            body = _load(p)
            broken = best_match(validator.iter_errors(body))
            errors = [f"{broken.json_path}: {broken.message}"] if broken else metrics_errors(body)
            ok = bool(errors) == (kind == "invalid")
            print(f"{'ok  ' if ok else 'FAIL'} metrics {kind}/{p.name}" + (f": {errors[0][:120]}" if errors else ""))
            failed += [] if ok else [p.name]
    return failed


def check_folders(root: Path) -> list[str]:
    failed = []
    registry = Resource.from_contents(_load(SCHEMA)) @ Registry()
    for folder in sorted(p for p in root.iterdir() if p.is_dir()):
        validator = Draft202012Validator(_load(ROOT / f"contracts/schemas/{folder.name}.schema.json"), registry=registry)
        for kind in ("valid", "invalid"):
            for p in sorted((folder / kind).glob("*.json")):
                broken = best_match(validator.iter_errors(_load(p)))
                ok = (broken is not None) == (kind == "invalid")
                print(f"{'ok  ' if ok else 'FAIL'} {root.name:<7} {folder.name}/{kind}/{p.name}" + (f": {broken.json_path}: {broken.message[:100]}" if broken else ""))
                failed += [] if ok else [p.name]
    return failed


def main() -> int:
    if "--vectors" in sys.argv:
        VECTORS.write_text(json.dumps(build_vectors(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        PSEUDONYMS.write_text(json.dumps(build_pseudonyms(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {VECTORS.relative_to(ROOT)}, {PSEUDONYMS.relative_to(ROOT)}")
        return 0

    validator = Draft202012Validator(_load(SCHEMA))
    failed = []
    for p in sorted((EVENTS / "valid").glob("*.json")):
        errors = [e.message for e in validator.iter_errors(_load(p))]
        print(f"{'ok  ' if not errors else 'FAIL'} valid   {p.name}" + (f": {errors[0]}" if errors else ""))
        failed += [p.name] if errors else []
    shapes = {p.name: key_paths(_load(p)) for p in sorted((EVENTS / "valid").glob("*.json"))}
    same = len({tuple(v) for v in shapes.values()}) == 1
    count = len(next(iter(shapes.values()))) if shapes else 0
    print(f"{'ok  ' if same else 'FAIL'} shape   통과 예시 {len(shapes)}개의 키 경로가 모두 같다({count}개)")
    failed += [] if same else ["shape"]
    for p in sorted((EVENTS / "invalid").glob("*.json")):
        rejected = any(True for _ in validator.iter_errors(_load(p)))
        print(f"{'ok  ' if rejected else 'FAIL'} invalid {p.name}" + ("" if rejected else ": 스키마를 통과했다"))
        failed += [] if rejected else [p.name]
    for v in _load(VECTORS):
        ok = canonical_json(v["payload"]) == v["canonical"]
        if "chain_hash" in v:
            ok = ok and chain_hash(v["prev_hash"], v["payload"]) == v["chain_hash"]
        if "content_hash" in v:
            ok = ok and content_hash(v["payload"]) == v["content_hash"]
        print(f"{'ok  ' if ok else 'FAIL'} vector  {v['name']}")
        failed += [] if ok else [v["name"]]
    for v in _load(PSEUDONYMS):
        ok = pseudonym_ref(v["key"], v["tenant_id"], v["kind"], v["raw"]) == v["ref"]
        print(f"{'ok  ' if ok else 'FAIL'} pseudo  {v['name']}")
        failed += [] if ok else [v["name"]]
    failed += check_metrics()
    failed += check_folders(TRACES)
    failed += check_folders(READS)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
