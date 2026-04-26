import hashlib
import json
from pathlib import Path

CASES = Path("cases")
LOCK = Path("artifacts/cases.lock.json")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    case_files = sorted(CASES.glob("*.json"))

    if not case_files:
        raise SystemExit("FAIL: no case files found")

    lock_data = {}

    for f in case_files:
        lock_data[f.name] = sha256_file(f)

    if not LOCK.exists():
        LOCK.write_text(json.dumps(lock_data, indent=2), encoding="utf-8")
        print("LOCK CREATED")
        return

    existing = json.loads(LOCK.read_text(encoding="utf-8"))

    drift = []

    for name, h in lock_data.items():
        if name not in existing:
            drift.append({"type": "NEW", "file": name})
        elif existing[name] != h:
            drift.append({"type": "MODIFIED", "file": name})

    for name in existing:
        if name not in lock_data:
            drift.append({"type": "REMOVED", "file": name})

    if drift:
        print("CASE DRIFT DETECTED")
        for d in drift:
            print(d)
        raise SystemExit(1)

    print("PASS: cases locked (no drift)")


if __name__ == "__main__":
    main()