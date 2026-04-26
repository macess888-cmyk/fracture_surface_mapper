import hashlib
from pathlib import Path

REPORT = Path("artifacts/batch_report.json")
SIDEcar = Path("artifacts/batch_report.json.sha256")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if not REPORT.exists():
        raise SystemExit("FAIL: batch report missing")

    if not SIDEcar.exists():
        raise SystemExit("FAIL: batch sha256 sidecar missing")

    actual = sha256_file(REPORT)
    expected = SIDEcar.read_text(encoding="utf-8").strip()

    if actual != expected:
        print("FAIL: batch hash mismatch")
        print("EXPECTED:", expected)
        print("ACTUAL:  ", actual)
        raise SystemExit(1)

    print("PASS: batch report hash verified")
    print("SHA256:", actual)


if __name__ == "__main__":
    main()