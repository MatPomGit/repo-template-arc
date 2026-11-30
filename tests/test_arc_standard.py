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
            (root / "config/arc-standard-legacy.json").write_text(json.dumps({"standard_version": "1.1.0", "missing": {}}))
            (root / "program.json").write_text('{"schema_version": 3}')
            (root / "manuscripts/MSC-TEST-P01").mkdir(parents=True)
            errors, _ = validator.audit(root)
            self.assertTrue(any("MSC-TEST-P01/paper.json" in e for e in errors))
            self.assertTrue(any("MSC-TEST-P01/references.bib" in e for e in errors))
            self.assertTrue(any("MSC-TEST-P01/ROADMAP.md" in e for e in errors))

    def test_roadmap_and_existing_local_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roadmap = root / "ROADMAP.md"
            self.assertFalse(validator.valid_roadmap(roadmap))
            roadmap.write_text("   ", encoding="utf-8")
            self.assertFalse(validator.valid_roadmap(roadmap))
            roadmap.write_text("# Execution plan\\nT01: review", encoding="utf-8")
            self.assertTrue(validator.valid_roadmap(roadmap))
            roadmap.write_text("Plan: [existing](study.md)", encoding="utf-8")
            self.assertFalse(validator.valid_roadmap(roadmap))
            (root / "study.md").write_text("# Existing execution plan", encoding="utf-8")
            self.assertTrue(validator.valid_roadmap(roadmap))
            for link in ("../outside.md", "/tmp/outside.md", "ROADMAP.md", "https://example.org/plan.md"):
                roadmap.write_text(f"Plan: [invalid]({link})", encoding="utf-8")
                self.assertFalse(validator.valid_roadmap(roadmap))
            roadmap.write_text("Plan: [existing](study.md)", encoding="utf-8")
            (root / "study.md").write_text("Plan: [cycle](ROADMAP.md)", encoding="utf-8")
            self.assertFalse(validator.valid_roadmap(roadmap))
            (root / "study.md").unlink()
            (root / "real.md").write_text("# Plan", encoding="utf-8")
            (root / "study.md").symlink_to(root / "real.md")
            self.assertFalse(validator.valid_roadmap(roadmap))

    def test_roadmap_legacy_exception_and_strict(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "config").mkdir()
            for filename in ("arc-standard.json", "documentation-policy.json", "pages-policy.json"):
                (root / "config" / filename).write_bytes((ROOT / "config" / filename).read_bytes())
            standard = json.loads((root / "config/arc-standard.json").read_text())
            rel = "manuscripts/MSC-TEST-P01"
            (root / "config/arc-standard-legacy.json").write_text(json.dumps({
                "standard_version": standard["version"], "missing": {rel: ["ROADMAP.md"]}
            }))
            (root / "program.json").write_text('{"schema_version": 3}')
            folder = root / rel
            folder.mkdir(parents=True)
            for name in standard["package_files"] + standard["v3_files"]:
                if name != "ROADMAP.md":
                    (folder / name).write_text("fixture")
            self.assertEqual(([], [f"{rel}/ROADMAP.md"]), validator.audit(root))
            errors, _ = validator.audit(root, strict=True)
            self.assertTrue(any(f"{rel}/ROADMAP.md" in e for e in errors))
            (folder / "ROADMAP.md").write_text("# Plan")
            self.assertEqual(([], []), validator.audit(root, strict=True))


if __name__ == "__main__":
    unittest.main()
