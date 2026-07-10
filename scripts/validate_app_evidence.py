#!/usr/bin/env python3
"""Validate projected app facts and reviewed Help acknowledgements."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence" / "app-contracts.json"
ACKNOWLEDGEMENTS = ROOT / "evidence" / "acknowledgements.json"
ATOMS = ROOT / "atoms"
HASH_RE = re.compile(r"^[0-9a-f]{64}$")
ROOT_KEYS = {"schema_version", "generator", "contracts"}
CONTRACT_KEYS = {
    "id", "title", "wave", "build", "purpose", "mental_model",
    "why_it_works_this_way", "facts", "honest_limits", "failures", "help",
}
FACT_KEYS = {"id", "statement", "load_bearing", "roles", "screens", "hash"}
HELP_KEYS = {"atoms", "concepts", "icons"}
FORBIDDEN_MARKERS = (
    "ios/", "web/", ".swift", ".py", "code_behavior_evidence",
    '"evidence"', '"planned"', '"tests"', '"observed_ref"',
)


class EvidenceError(RuntimeError):
    pass


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise EvidenceError(f"{path.relative_to(ROOT)}: {exc}") from exc


def exact_keys(value: dict[str, Any], expected: set[str], context: str) -> None:
    actual = set(value)
    if actual != expected:
        raise EvidenceError(f"{context}: keys differ; missing={sorted(expected - actual)}, extra={sorted(actual - expected)}")


def validate_projection() -> tuple[dict[str, Any], dict[str, tuple[str, list[str]]]]:
    projection = read_json(EVIDENCE)
    if not isinstance(projection, dict):
        raise EvidenceError("evidence/app-contracts.json: root must be an object")
    exact_keys(projection, ROOT_KEYS, "projection")
    if projection["schema_version"] != 1 or projection["generator"] != "myclick-help-contracts/v1":
        raise EvidenceError("projection: unsupported schema or generator")
    serialized = json.dumps(projection, sort_keys=True)
    for marker in FORBIDDEN_MARKERS:
        if marker in serialized:
            raise EvidenceError(f"projection leaked forbidden internal marker {marker!r}")
    contracts = projection["contracts"]
    if not isinstance(contracts, list) or not contracts:
        raise EvidenceError("projection: contracts must be a non-empty array")
    facts: dict[str, tuple[str, list[str]]] = {}
    contract_ids: set[str] = set()
    for contract in contracts:
        if not isinstance(contract, dict):
            raise EvidenceError("projection contract must be an object")
        exact_keys(contract, CONTRACT_KEYS, f"contract {contract.get('id')}")
        contract_id = contract["id"]
        if contract_id in contract_ids:
            raise EvidenceError(f"duplicate contract id {contract_id}")
        contract_ids.add(contract_id)
        if contract["wave"] not in range(1, 6):
            raise EvidenceError(f"{contract_id}: invalid wave")
        help_map = contract["help"]
        if not isinstance(help_map, dict):
            raise EvidenceError(f"{contract_id}: help must be an object")
        exact_keys(help_map, HELP_KEYS, f"{contract_id}.help")
        atoms = help_map["atoms"]
        if not isinstance(atoms, list) or not atoms:
            raise EvidenceError(f"{contract_id}: at least one Help atom mapping is required")
        for atom in atoms:
            if not (ATOMS / f"{atom}.md").is_file():
                raise EvidenceError(f"{contract_id}: unknown Help atom {atom}")
        for fact in contract["facts"]:
            if not isinstance(fact, dict):
                raise EvidenceError(f"{contract_id}: fact must be an object")
            exact_keys(fact, FACT_KEYS, f"{contract_id}.{fact.get('id')}")
            key = f"{contract_id}.{fact['id']}"
            if key in facts:
                raise EvidenceError(f"duplicate fact key {key}")
            if not HASH_RE.fullmatch(fact["hash"]):
                raise EvidenceError(f"{key}: invalid fact hash")
            facts[key] = (fact["hash"], list(atoms))
    return projection, facts


def validate_acknowledgements(facts: dict[str, tuple[str, list[str]]]) -> None:
    payload = read_json(ACKNOWLEDGEMENTS)
    if not isinstance(payload, dict) or set(payload) != {"schema_version", "facts"}:
        raise EvidenceError("acknowledgements: expected schema_version and facts only")
    if payload["schema_version"] != 1 or not isinstance(payload["facts"], dict):
        raise EvidenceError("acknowledgements: unsupported schema or invalid facts mapping")
    acknowledged = payload["facts"]
    missing = sorted(set(facts) - set(acknowledged))
    stale = sorted(set(acknowledged) - set(facts))
    if missing or stale:
        raise EvidenceError(f"acknowledgement inventory drift; missing={missing}, stale={stale}")
    for key, (expected_hash, allowed_atoms) in facts.items():
        item = acknowledged[key]
        if not isinstance(item, dict) or set(item) != {"reviewed_hash", "atoms"}:
            raise EvidenceError(f"{key}: acknowledgement must contain reviewed_hash and atoms")
        if item["reviewed_hash"] != expected_hash:
            raise EvidenceError(f"{key}: app fact changed; review behavior claim and update acknowledgement")
        atoms = item["atoms"]
        if not isinstance(atoms, list) or not atoms:
            raise EvidenceError(f"{key}: acknowledgement requires at least one atom")
        unknown = sorted(set(atoms) - set(allowed_atoms))
        if unknown:
            raise EvidenceError(f"{key}: acknowledgement maps atoms outside contract allowlist: {unknown}")
        for atom in atoms:
            if not (ATOMS / f"{atom}.md").is_file():
                raise EvidenceError(f"{key}: acknowledged atom does not exist: {atom}")


def validate() -> dict[str, int]:
    projection, facts = validate_projection()
    validate_acknowledgements(facts)
    return {"contracts": len(projection["contracts"]), "facts": len(facts)}


def main() -> int:
    try:
        counts = validate()
        print(f"OK: app evidence {counts['contracts']} contracts, {counts['facts']} acknowledged facts")
        return 0
    except EvidenceError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
