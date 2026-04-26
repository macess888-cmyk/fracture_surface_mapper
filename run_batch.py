import json
import shutil
import subprocess
import sys
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CASES = ROOT / "cases"
INPUT = ROOT / "input.json"
ARTIFACTS = ROOT / "artifacts"
BATCH_REPORT = ARTIFACTS / "batch_report.json"
BATCH_SHA = ARTIFACTS / "batch_report.json.sha256"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    case_files = sorted(CASES.glob("*.json"))

    if not case_files:
        raise SystemExit("FAIL: no case files found in cases\\")

    results = []

    for case_file in case_files:
        shutil.copyfile(case_file, INPUT)

        run = subprocess.run(
            [sys.executable, "fracture_mapper/mapper.py"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )

        verify = subprocess.run(
            [sys.executable, "verify_report.py"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )

        if run.returncode != 0 or verify.returncode != 0:
            results.append({
                "case_file": str(case_file),
                "status": "FAIL",
                "mapper_stdout": run.stdout,
                "mapper_stderr": run.stderr,
                "verify_stdout": verify.stdout,
                "verify_stderr": verify.stderr,
            })
            continue

        report = json.loads((ARTIFACTS / "fracture_report.json").read_text(encoding="utf-8"))

        results.append({
            "case_file": str(case_file),
            "case_id": report["case_id"],
            "status": "PASS",
            "classification": report["classification"],
            "findings": report["findings"],
            "report_sha256": (ARTIFACTS / "fracture_report.json.sha256").read_text(encoding="utf-8").strip(),
        })

    summary = {
        "batch_status": "PASS" if all(r["status"] == "PASS" for r in results) else "FAIL",
        "case_count": len(results),
        "results": results,
    }

    ARTIFACTS.mkdir(exist_ok=True)
    BATCH_REPORT.write_text(json.dumps(summary, indent=2, sort_keys=True), encoding="utf-8")
    BATCH_SHA.write_text(sha256_file(BATCH_REPORT), encoding="utf-8")

    print("BATCH:", summary["batch_status"])
    print("CASES:", summary["case_count"])
    print("OUTPUT:", BATCH_REPORT)
    print("SHA256:", sha256_file(BATCH_REPORT))

    if summary["batch_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()