import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from article_metadata import assemble, document, dumps, load_article, parse, paper_record, study_record
from migrate_article import apply, prepare


class ArticleMetadataTests(unittest.TestCase):
    def fixture(self, root):
        folder = Path(root) / "MSC-TEST-P01"
        folder.mkdir()
        paper = {"id": folder.name, "title": "Badanie", "schema_version": 3,
                 "study_plan": "manuscripts/MSC-TEST-P01/study.md",
                 "publication_stage": "concept", "doi": None, "dependencies": {"tools": []},
                 "stage_evidence": None}
        study = {"paper_id": folder.name, "hypotheses": [], "research_question": None,
                 "evidence": {"protocol_frozen": False}}
        import json
        (folder / "paper.json").write_text(json.dumps(paper))
        (folder / "study.yaml").write_text("# Pochodzenie\n" + json.dumps(study))
        docs = {"README.md": "# Opis\n", "study.md": "Plan\n",
                "ROADMAP.md": "| T01 | BLOCKED |\n", "TODO.md": "- zadanie\n",
                "RESULTS_PLAN.md": "Wynik nieznany.\n",
                "journal-targets.md": "Weryfikacja\n", "CHANGELOG.md": "Historia\n"}
        for name, body in docs.items():
            (folder / name).write_text(body)
        (folder / "protocol.md").write_text("Frozen protocol")
        return folder, paper, study, docs

    def test_roundtrip_and_removal(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder, paper, study, docs = self.fixture(tmp)
            data, paths = prepare(folder)
            self.assertFalse((folder / "article.yaml").exists())
            paper["study_plan"] = "manuscripts/MSC-TEST-P01/article.yaml"
            self.assertEqual(paper, paper_record(parse(dumps(data))))
            self.assertEqual(study, study_record(parse(dumps(data))))
            for name, body in docs.items():
                self.assertEqual(body, document(data, name))
            self.assertEqual("# Pochodzenie", data["study"]["provenance"])
            apply(folder, data, paths, True)
            self.assertEqual(data, load_article(folder))
            self.assertEqual({"article.yaml", "protocol.md"}, {p.name for p in folder.iterdir()})

    def test_staged_cleanup_refuses_changed_legacy(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder, _, _, _ = self.fixture(tmp)
            data, paths = prepare(folder)
            apply(folder, data, paths, False)
            self.assertEqual(data, prepare(folder, compare_existing=True)[0])
            (folder / "TODO.md").write_text("Different plan")
            with self.assertRaisesRegex(ValueError, "differ"):
                prepare(folder, compare_existing=True)
            self.assertTrue((folder / "TODO.md").exists())

    def test_duplicate_keys_aliases_and_wrong_id(self):
        for text in ("a: 1\na: 2", "a: &x [1]\nb: *x", "a: ["):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse(text)
        with tempfile.TemporaryDirectory() as tmp:
            folder, _, _, _ = self.fixture(tmp)
            data, _ = prepare(folder)
            data["study"]["formal"]["paper_id"] = "MSC-OTHER-P01"
            (folder / "article.yaml").write_text(dumps(data))
            with self.assertRaisesRegex(ValueError, "ID mismatch"):
                load_article(folder)

    def test_symlink_and_missing_input_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder, _, _, _ = self.fixture(tmp)
            (folder / "ROADMAP.md").unlink()
            (folder / "ROADMAP.md").symlink_to(folder / "protocol.md")
            with self.assertRaises(ValueError):
                prepare(folder)
            self.assertFalse((folder / "article.yaml").exists())

    def test_v3_registry_projection_checked_before_migration(self):
        import json
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "manuscripts").mkdir()
            (root / "config").mkdir()
            folder, paper, _, _ = self.fixture(root / "manuscripts")
            (root / "program.json").write_text('{"schema_version":3}')
            row = {key: value for key, value in paper.items()
                   if key not in {"schema_version", "dependencies"}}
            row["title"] = "Divergent index"
            index = root / "config/papers-v2.json"
            index.write_text(json.dumps({"schema_version": 2, "papers": [row]}))
            script = Path(__file__).resolve().parents[1] / "scripts/migrate_article.py"
            result = subprocess.run([sys.executable, str(script), "--root", str(root),
                                     "--apply", "--remove-legacy"], capture_output=True, text=True)
            self.assertNotEqual(0, result.returncode)
            self.assertFalse((folder / "article.yaml").exists())
            self.assertTrue((folder / "paper.json").exists())
            row["title"] = paper["title"]
            index.write_text(json.dumps({"schema_version": 2, "papers": [row]}))
            result = subprocess.run([sys.executable, str(script), "--root", str(root),
                                     "--apply", "--remove-legacy"], capture_output=True, text=True)
            self.assertEqual(0, result.returncode, result.stderr)
            actual = json.loads(index.read_text())["papers"][0]
            self.assertEqual("manuscripts/MSC-TEST-P01/article.yaml", actual["study_plan"])
            self.assertEqual(2, json.loads(index.read_text())["schema_version"])
