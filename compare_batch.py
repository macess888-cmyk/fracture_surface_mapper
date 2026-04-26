import json
from pathlib import Path

ARTIFACTS = Path("artifacts")
CURRENT = ARTIFACTS / "batch_report.json"
BASELINE = ARTIFACTS / "batch_baseline.json"

def main():
    if not CURRENT.exists():
        raise SystemExit("FAIL: current batch report missing")

    current = json.loads(CURRENT.read_text(encoding="utf-8"))

    if not BASELINE.exists():
        BASELINE.write_text(json.dumps(current, indent=2), encoding="utf-8")
        print("BASELINE CREATED")
        return

    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))

    diffs = []

    for c, b in zip(current["results"], baseline["results"]):
        if c["classification"] != b["classification"]:
            diffs.append({
                "case_id": c["case_id"],
                "baseline": b["classification"],
                "current": c["classification"]
            })

    if diffs:
        print("DRIFT DETECTED")
        for d in diffs:
            print(d)
        raise SystemExit(1)

    print("PASS: no drift")

if __name__ == "__main__":
    main()