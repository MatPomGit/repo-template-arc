import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from article_metadata import assemble, document, dumps, load_article, parse, paper_record, study_record
from migrate_article import apply, legacy_targets, prepare


class ArticleMetadataTests(unittest.TestCase):
    def fixture(self, root, ident="MSC-TEST-P01"):
        folder = Path(root) / "manuscripts" / ident
        folder.mkdir(parents=True)
        paper = {"id": folder.name, "title": "Badanie", "schema_version": 3,
                 "study_plan": f"manuscripts/{ident}/study.md",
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

    def test_completion_percent_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder, paper, _, _ = self.fixture(tmp)
            data, _ = prepare(folder)
            self.assertIsNone(data["metadata"]["completion_percent"])
            expected = paper_record(data)
            for value in (None, 0, 35, 100):
                data["metadata"]["completion_percent"] = value
                self.assertEqual(expected, paper_record(data))
                (folder / "article.yaml").write_text(dumps(data), encoding="utf-8")
                self.assertEqual(data, load_article(folder))
            for value in (-1, 101, True, 15.0, "35"):
                data["metadata"]["completion_percent"] = value
                (folder / "article.yaml").write_text(dumps(data), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "completion_percent"):
                    load_article(folder)
            data["metadata"].pop("completion_percent")
            (folder / "article.yaml").write_text(dumps(data), encoding="utf-8")
            self.assertEqual(data, load_article(folder))

    def test_completion_percent_survives_legacy_cleanup(self):
        for value in (None, 35):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as tmp:
                folder, _, _, _ = self.fixture(tmp)
                data, paths = prepare(folder)
                if value is None:
                    data["metadata"].pop("completion_percent")
                else:
                    data["metadata"]["completion_percent"] = value
                apply(folder, data, paths, False)
                self.assertEqual(data, prepare(folder, compare_existing=True)[0])
                apply(folder, data, paths, True)
                self.assertEqual(data, load_article(folder))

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

    def test_rebind_only_local_active_paths_and_markdown_links(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder, paper, _, _ = self.fixture(root)
            other, _, _, _ = self.fixture(root, "MSC-TEST-P02")
            local = "manuscripts/MSC-TEST-P01/study.md"
            shared = "manuscripts/MSC-TEST-P02/study.yaml"
            historical = "https://github.com/example/arc/blob/abc123/manuscripts/MSC-TEST-P01/study.md"
            paper["dependencies"] = {
                "tools": [{"ref": "T", "contract_path": local, "notes": historical}],
                "equipment": [{"ref": "E", "contract_path": shared}],
                "datasets": [{"ref": "D", "contract_path": "external/study.md"}],
            }
            paper["stage_evidence"] = {"reference": historical, "note": local}
            (folder / "paper.json").write_text(json.dumps(paper))
            old = ("[local](study.md#method) and [shared](../MSC-TEST-P02/study.yaml)\n"
                   f"[history]({historical}) and [external](../../external/study.md)\n"
                   "`[example](study.md)`\n```md\n[example](study.md)\n```\n"
                   "[ref]: <study.yaml>\n"
                   "Historical text: ROADMAP.md and study.md.\n")
            expected = old.replace("[local](study.md#method)", "[local](article.yaml)").replace(
                "[shared](../MSC-TEST-P02/study.yaml)", "[shared](../MSC-TEST-P02/article.yaml)"
            ).replace("[ref]: <study.yaml>", "[ref]: <article.yaml>")
            (folder / "README.md").write_text(old)
            redirects = legacy_targets(root, [folder, other])
            data, paths = prepare(folder, root=root, redirects=redirects)
            normalized = paper_record(data)
            self.assertEqual(normalized["dependencies"]["tools"][0]["contract_path"],
                             local.replace("study.md", "article.yaml"))
            self.assertEqual(normalized["dependencies"]["tools"][0]["notes"], historical)
            self.assertEqual(normalized["dependencies"]["equipment"][0]["contract_path"],
                             shared.replace("study.yaml", "article.yaml"))
            self.assertEqual(normalized["dependencies"]["datasets"][0]["contract_path"],
                             "external/study.md")
            self.assertEqual(normalized["stage_evidence"], paper["stage_evidence"])
            self.assertEqual(document(data, "README.md"), expected)
            apply(folder, data, paths, False)
            self.assertEqual(data, prepare(folder, compare_existing=True, root=root,
                                           redirects=redirects)[0])
            apply(folder, data, paths, True)
            self.assertEqual(data, load_article(folder))
            self.assertFalse((folder / "study.md").exists())

    def test_same_basename_unrelated_study_plan_is_not_rewritten(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            folder, paper, _, _ = self.fixture(tmp)
            paper["study_plan"] = "elsewhere/study.md"
            (folder / "paper.json").write_text(json.dumps(paper))
            self.assertEqual(paper["study_plan"], paper_record(prepare(folder)[0])["study_plan"])

    def test_v3_registry_projection_checked_before_migration(self):
        import json
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "manuscripts").mkdir()
            (root / "config").mkdir()
            folder, paper, _, _ = self.fixture(root)
            (root / "program.json").write_text('{"schema_version":3}')
            row = {key: value for key, value in paper.items()
                   if key not in {"schema_version", "dependencies"}}
            row["title"] = "Divergent index"
            index = root / "config/papers-v2.json"
            index.write_text(json.dumps({"schema_version": 2, "papers": [row]}))
            script = Path(__file__).resolve().parents[1] / "scripts/migrate_article.py"
            preview = subprocess.run([sys.executable, str(script), "--root", str(root)],
                                     capture_output=True, text=True)
            self.assertNotEqual(0, preview.returncode)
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

    def test_mixed_migration_refuses_dangling_canonical_references_before_writes(self):
        import json
        import subprocess
        for kind in ("dependency", "markdown", "registry"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                first, paper, _, _ = self.fixture(root)
                second, _, _, _ = self.fixture(root, "MSC-TEST-P02")
                data, paths = prepare(first)
                old_target = "manuscripts/MSC-TEST-P02/study.md"
                if kind == "dependency":
                    data["dependencies"]["tools"] = [{"ref": "T", "contract_path": old_target}]
                elif kind == "markdown":
                    data["overview"] = "[Method](../MSC-TEST-P02/study.md#method)\n"
                apply(first, data, paths, True)
                before = (first / "article.yaml").read_bytes()
                if kind == "registry":
                    (root / "config").mkdir()
                    (root / "program.json").write_text('{"schema_version":3}')
                    index = root / "config/papers-v2.json"
                    row = {"id": first.name, "study_plan": old_target}
                    index.write_text(json.dumps({"schema_version": 2, "papers": [row]}))
                    old_index = index.read_bytes()
                script = Path(__file__).resolve().parents[1] / "scripts/migrate_article.py"
                result = subprocess.run([sys.executable, str(script), "--root", str(root),
                                         "--apply", "--remove-legacy"], capture_output=True, text=True)
                self.assertNotEqual(0, result.returncode)
                self.assertIn(first.name + ": canonical metadata references legacy files", result.stderr)
                self.assertEqual(before, (first / "article.yaml").read_bytes())
                self.assertFalse((second / "article.yaml").exists())
                self.assertTrue((second / "study.md").is_file())
                if kind == "registry":
                    self.assertEqual(old_index, index.read_bytes())

    def test_mixed_migration_allows_already_canonical_references(self):
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first, _, _, _ = self.fixture(root)
            second, _, _, _ = self.fixture(root, "MSC-TEST-P02")
            data, paths = prepare(first)
            data["dependencies"]["tools"] = [{
                "ref": "T", "contract_path": "manuscripts/MSC-TEST-P02/article.yaml"}]
            data["overview"] = "[Method](../MSC-TEST-P02/article.yaml)\n"
            apply(first, data, paths, True)
            before = (first / "article.yaml").read_bytes()
            script = Path(__file__).resolve().parents[1] / "scripts/migrate_article.py"
            result = subprocess.run([sys.executable, str(script), "--root", str(root),
                                     "--apply", "--remove-legacy"], capture_output=True, text=True)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual(before, (first / "article.yaml").read_bytes())
            self.assertTrue((second / "article.yaml").is_file())
            self.assertFalse((second / "study.md").exists())
