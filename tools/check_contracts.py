"""SPEC 계약 자체 검사. CI(.github/workflows/contracts.yml)와 로컬에서 같은 명령으로 돈다.

    python tools/check_contracts.py              # 검사
    python tools/check_contracts.py --vectors    # 정규화 테스트 벡터를 다시 만든다 (규칙을 바꿨을 때만)

공통 이벤트 형식(contracts/common-event-format.md):
- fixtures/events/valid/*.json 은 스키마를 통과해야 한다
- fixtures/events/invalid/*.json 은 스키마에 걸려야 한다
- fixtures/events/canonical-vectors.json 의 정규화 문자열과 해시가 아래 기준 구현과 같아야 한다
- 통과 예시들은 키 경로가 모두 같아야 한다(고정 형태). 다르면 스키마가 형태를 놓친 것이다

canonical_json, chain_hash 는 기준 구현이다. SERVICE, OPS 는 같은 결과를 내는지 이 벡터로 테스트한다.
"""
import hashlib
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "contracts/schemas/common-event-1.0.schema.json"
EVENTS = ROOT / "fixtures/events"
VECTORS = EVENTS / "canonical-vectors.json"


def canonical_json(payload: dict) -> str:
    """해시 대상 문자열. 키 정렬, 공백 없는 구분자, 한글은 그대로(UTF-8)."""
    return json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def chain_hash(prev_hash: str | None, payload: dict) -> str:
    """감사 로그 해시 체인. 첫 행은 prev_hash 가 없어 빈 문자열을 쓴다."""
    return hashlib.sha256(f"{prev_hash or ''}|{canonical_json(payload)}".encode()).hexdigest()


def content_hash(payload: dict) -> str:
    """체인이 아닌 단일 문서 해시(report_hash 등)."""
    return hashlib.sha256(canonical_json(payload).encode()).hexdigest()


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


def main() -> int:
    if "--vectors" in sys.argv:
        VECTORS.write_text(json.dumps(build_vectors(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {VECTORS.relative_to(ROOT)}")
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
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
