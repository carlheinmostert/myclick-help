from __future__ import annotations

import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "validate_app_evidence.py"
SPEC = importlib.util.spec_from_file_location("validate_app_evidence", MODULE_PATH)
app_evidence = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(app_evidence)


class AppEvidenceTests(unittest.TestCase):
    def test_current_projection_and_acknowledgements_validate(self):
        counts = app_evidence.validate()
        # validate() raises on any real problem (drift, missing/unknown acknowledgement,
        # leaked internal path) — each covered by a dedicated test below. The counts are a
        # smoke check, not a fixed contract: assert positive rather than an exact number, so
        # a legitimate fact/contract change on integ does not red-light the projection PR.
        self.assertGreater(counts["contracts"], 0)
        self.assertGreater(counts["facts"], 0)

    def test_changed_hash_creates_drift(self):
        projection, facts = app_evidence.validate_projection()
        acknowledgements = json.loads(app_evidence.ACKNOWLEDGEMENTS.read_text(encoding="utf-8"))
        changed = copy.deepcopy(acknowledgements)
        key = sorted(facts)[0]
        changed["facts"][key]["reviewed_hash"] = "0" * 64
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "acknowledgements.json"
            path.write_text(json.dumps(changed), encoding="utf-8")
            with patch.object(app_evidence, "ACKNOWLEDGEMENTS", path):
                with self.assertRaises(app_evidence.EvidenceError):
                    app_evidence.validate_acknowledgements(facts)

    def test_missing_fact_acknowledgement_fails(self):
        _projection, facts = app_evidence.validate_projection()
        acknowledgements = json.loads(app_evidence.ACKNOWLEDGEMENTS.read_text(encoding="utf-8"))
        del acknowledgements["facts"][sorted(facts)[0]]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "acknowledgements.json"
            path.write_text(json.dumps(acknowledgements), encoding="utf-8")
            with patch.object(app_evidence, "ACKNOWLEDGEMENTS", path):
                with self.assertRaises(app_evidence.EvidenceError):
                    app_evidence.validate_acknowledgements(facts)

    def test_unknown_atom_mapping_fails(self):
        _projection, facts = app_evidence.validate_projection()
        acknowledgements = json.loads(app_evidence.ACKNOWLEDGEMENTS.read_text(encoding="utf-8"))
        key = sorted(facts)[0]
        acknowledgements["facts"][key]["atoms"] = ["not-an-allowed-atom"]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "acknowledgements.json"
            path.write_text(json.dumps(acknowledgements), encoding="utf-8")
            with patch.object(app_evidence, "ACKNOWLEDGEMENTS", path):
                with self.assertRaises(app_evidence.EvidenceError):
                    app_evidence.validate_acknowledgements(facts)

    def test_projection_has_no_internal_paths(self):
        text = app_evidence.EVIDENCE.read_text(encoding="utf-8")
        for marker in app_evidence.FORBIDDEN_MARKERS:
            self.assertNotIn(marker, text)

    def test_projection_never_enters_public_pack_source(self):
        build_script = (app_evidence.ROOT / "scripts/build_pack.py").read_text(encoding="utf-8")
        self.assertNotIn("app-contracts.json", build_script)
        self.assertNotIn("acknowledgements.json", build_script)


if __name__ == "__main__":
    unittest.main()
