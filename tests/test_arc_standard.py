"""Common ARC contract checks; run within the existing offline CI suite."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("arc_standard", ROOT / "scripts/validate_arc_standard.py")
assert SPEC and SPEC.loader
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)


class CommonStandardTests(unittest.TestCase):
    def test_repository_has_no_new_structural_gaps(self):
        errors, _ = validator.audit(ROOT)
        self.assertEqual([], errors)

    def test_new_package_cannot_inherit_legacy_exceptions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "config").mkdir()
            for filename in ("arc-standard.json", "documentation-policy.json", "pages-policy.json"):
                (root / "config" / filename).write_bytes((ROOT / "config" / filename).read_bytes())
            (root / "config/arc-standard-legacy.json").write_text(json.dumps({"standard_version": "1.0.0", "missing": {}}))
            (root / "program.json").write_text('{"schema_version": 3}')
            (root / "manuscripts/MSC-TEST-P01").mkdir(parents=True)
            errors, _ = validator.audit(root)
            self.assertTrue(any("MSC-TEST-P01/paper.json" in e for e in errors))
            self.assertTrue(any("MSC-TEST-P01/references.bib" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
