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

OPTIONAL_FIELDS = [
    "present_state_proof",
    "dependency_state",
    "role_reversal_test",
    "cross_scale_effect",
    "entry_condition",
    "exit_condition",
]

FRACTURE_CHECKS = {
    "authority_without_accountability": "authority_basis present but accountability_path weak or missing",
    "claim_action_gap": "public claim does not match execution_surface",
    "consent_bypass": "affected_public lacks meaningful consent or notice",
    "exit_constraint": "exit_available is false or unclear",
    "irreversible_harm_path": "possible_harm includes irreversible or severe harm",
    "source_fragility": "source_trail is weak, circular, or unverifiable",
    "present_state_proof_missing": "execution proceeds without independently provable present-state conditions",
    "dependency_state_unclear": "dependency condition is not current, explicit, or verifiable",
    "role_asymmetry": "rule does not appear to hold under role reversal",
    "cross_scale_mismatch": "local action creates broader system effect without matching accountability",
    "entry_exit_discontinuity": "entry condition and exit condition are not both explicit",
}


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def weak(value) -> bool:
    if value is None:
        return True
    if isinstance(value, bool):
        return value is False
    s = str(value).strip().lower()
    return s in {"", "none", "unknown", "unclear", "not provided", "n/a"}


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

    if weak(case.get("present_state_proof")):
        findings.append("present_state_proof_missing")

    if weak(case.get("dependency_state")):
        findings.append("dependency_state_unclear")

    if weak(case.get("role_reversal_test")):
        findings.append("role_asymmetry")

    if weak(case.get("cross_scale_effect")):
        findings.append("cross_scale_mismatch")

    if weak(case.get("entry_condition")) or weak(case.get("exit_condition")):
        findings.append("entry_exit_discontinuity")

    if "present_state_proof_missing" in findings and "irreversible_harm_path" in findings:
        classification = "FAIL_CLOSED_REQUIRED"
    elif "irreversible_harm_path" in findings and (
        "authority_without_accountability" in findings or "exit_constraint" in findings
    ):
        classification = "FAIL_CLOSED_REQUIRED"
    elif findings:
        classification = "FRACTURE"
    else:
        classification = "WATCH"

    lenses = {
        "dynamic": "Does the classification change over time without new evidence?",
        "asymmetric": "Does authority exceed accountability?",
        "symmetric": "Would the same rule hold if roles were reversed?",
        "supersymmetric": "Does the constraint hold across state, private, media, and institutional actors?",
        "alpha_omega": "Are entry and exit conditions both explicit?",
        "cross_scale": "Does local action create system-wide effect without matching accountability?",
    }

    return {
        "case_id": case["case_id"],
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "classification": classification,
        "findings": findings,
        "finding_definitions": {k: FRACTURE_CHECKS[k] for k in findings},
        "observer_lenses": lenses,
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

    body_text = json.dumps(report, indent=2, sort_keys=True)
    report["report_body_sha256"] = sha256_text(body_text)

    final_text = json.dumps(report, indent=2, sort_keys=True)
    OUTPUT.write_text(final_text, encoding="utf-8")

    final_hash = sha256_file(OUTPUT)
    (OUTPUT.with_suffix(".json.sha256")).write_text(final_hash, encoding="utf-8")

    print("PASS: fracture report generated")
    print(f"CLASSIFICATION: {report['classification']}")
    print(f"OUTPUT: {OUTPUT}")
    print(f"OUTPUT SHA256: {final_hash}")


if __name__ == "__main__":
    main()