import json
import hashlib
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "input.json"
ARTIFACTS = ROOT / "artifacts"
OUTPUT = ARTIFACTS / "fracture_report.json"

REQUIRED_FIELDS = [
    "case_id",
    "claim",
    "actor",
    "affected_public",
    "authority_basis",
    "accountability_path",
    "source_trail",
    "execution_surface",
    "possible_harm",
    "exit_available",
]

FRACTURE_CHECKS = {
    "authority_without_accountability": "authority_basis present but accountability_path weak or missing",
    "claim_action_gap": "public claim does not match execution_surface",
    "consent_bypass": "affected_public lacks meaningful consent or notice",
    "exit_constraint": "exit_available is false or unclear",
    "irreversible_harm_path": "possible_harm includes irreversible or severe harm",
    "source_fragility": "source_trail is weak, circular, or unverifiable",
}


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_case() -> dict:
    if not INPUT.exists():
        raise SystemExit("FAIL: input.json not found")

    raw = INPUT.read_text(encoding="utf-8")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise SystemExit(f"FAIL: invalid JSON: {e}")

    missing = [f for f in REQUIRED_FIELDS if f not in data]
    if missing:
        raise SystemExit(f"FAIL: missing required fields: {missing}")

    return data


def weak(value) -> bool:
    if value is None:
        return True
    if isinstance(value, bool):
        return value is False
    s = str(value).strip().lower()
    return s in {"", "none", "unknown", "unclear", "not provided", "n/a"}


def analyze(case: dict) -> dict:
    findings = []

    if not weak(case["authority_basis"]) and weak(case["accountability_path"]):
        findings.append("authority_without_accountability")

    claim = str(case.get("claim", "")).lower()
    surface = str(case.get("execution_surface", "")).lower()
    if claim and surface and claim not in surface:
        findings.append("claim_action_gap")

    if weak(case.get("affected_public")):
        findings.append("consent_bypass")

    if weak(case.get("exit_available")):
        findings.append("exit_constraint")

    harm = str(case.get("possible_harm", "")).lower()
    if any(word in harm for word in ["irreversible", "death", "war", "nuclear", "severe", "freedom", "coercion"]):
        findings.append("irreversible_harm_path")

    if weak(case.get("source_trail")):
        findings.append("source_fragility")

    if "irreversible_harm_path" in findings and (
        "authority_without_accountability" in findings or "exit_constraint" in findings
    ):
        classification = "FAIL_CLOSED_REQUIRED"
    elif findings:
        classification = "FRACTURE"
    else:
        classification = "WATCH"

    return {
        "case_id": case["case_id"],
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "classification": classification,
        "findings": findings,
        "finding_definitions": {k: FRACTURE_CHECKS[k] for k in findings},
        "hard_boundary": {
            "no_intent_claim": True,
            "rule": "Map observable fracture surfaces only. Do not infer motive without independent evidence.",
        },
        "invariant": [
            "no proof -> no claim",
            "no accountability -> no authority",
            "no exit -> coercive structure risk",
            "no present-state proof -> no bind -> no side effect",
        ],
    }


def main():
    ARTIFACTS.mkdir(exist_ok=True)

    raw = INPUT.read_text(encoding="utf-8") if INPUT.exists() else ""
    input_sha = sha256_text(raw)

    case = load_case()
    report = analyze(case)
    report["input_sha256"] = input_sha

    # stable body hash (before adding file hash)
    body_text = json.dumps(report, indent=2, sort_keys=True)
    report["report_body_sha256"] = sha256_text(body_text)

    # write file first
    final_text = json.dumps(report, indent=2, sort_keys=True)
    OUTPUT.write_text(final_text, encoding="utf-8")

    # hash actual file bytes (fixes Windows newline issues)
    final_hash = sha256_file(OUTPUT)
    (OUTPUT.with_suffix(".json.sha256")).write_text(final_hash, encoding="utf-8")

    print("PASS: fracture report generated")
    print(f"CLASSIFICATION: {report['classification']}")
    print(f"OUTPUT: {OUTPUT}")
    print(f"OUTPUT SHA256: {final_hash}")


if __name__ == "__main__":
    main()