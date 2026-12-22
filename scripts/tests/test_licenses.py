import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import licenses  # noqa: E402

REPO = Path(__file__).resolve().parents[2]


class Problems(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        (self.root / "licenses/texts").mkdir(parents=True)
        (self.root / "licenses/notices").mkdir()
        (self.root / "debpkgs/helm-pistomp").mkdir(parents=True)
        (self.root / "licenses/texts/GPL-2.0.txt").write_text("GPL")
        (self.root / "THIRD_PARTY_LICENSES.md").write_text(
            "| helm-pistomp | 1 |\n## Python Dependencies\n"
            "<!-- BEGIN GENERATED: python -->old<!-- END GENERATED: python -->\n"
            "<!-- BEGIN GENERATED: lv2 -->old<!-- END GENERATED: lv2 -->\ntail\n"
        )
        self.plugins = [
            {"bundle": "a.lv2", "uri": "urn:a", "name": "A_1", "version": "1.0"},
            {"bundle": "Helm.lv2", "uri": "urn:h", "name": "Helm", "version": "1.0"},
        ]
        self.source = {
            "source": "https://github.com/x/a", "author": "X", "license": "GPL-2.0-or-later",
            "basis": "header", "bundles": ["a.lv2"],
        }

    def write(self):
        data = {"packaged": {"Helm.lv2": "helm-pistomp"}, "sources": [self.source]}
        for name, value in (("lv2-plugins", self.plugins), ("lv2-sources", data), ("python", [])):
            (self.root / f"licenses/{name}.json").write_text(json.dumps(value))

    def problems(self):
        self.write()
        return licenses.problems(self.root)

    def test_consistent(self):
        self.assertEqual(self.problems(), [])

    def test_new_bundle_needs_an_entry(self):
        self.plugins.append({"bundle": "b.lv2", "uri": "urn:b", "name": "B", "version": ""})
        self.assertEqual(self.problems(), ["b.lv2: shipped but not in lv2-sources.json"])

    def test_removed_bundle_must_leave(self):
        self.source["bundles"].append("gone.lv2")
        self.assertEqual(self.problems(), ["gone.lv2: in lv2-sources.json but not shipped"])

    def test_bundle_listed_twice(self):
        self.source["bundles"].append("Helm.lv2")
        self.assertEqual(self.problems(), ["Helm.lv2: listed 2 times"])

    def test_license_needs_its_text(self):
        self.source["license"] = "GPL-2.0-only AND MIT"
        self.assertEqual(self.problems(), ["https://github.com/x/a: no licenses/texts/MIT.txt"])

    def test_unknown_license_needs_basis_none(self):
        self.source["license"] = "NOASSERTION"
        self.assertEqual(len(self.problems()), 1)

    def test_package_needs_a_row(self):
        (self.root / "debpkgs/helm").mkdir()
        self.assertEqual(self.problems(), ["helm: no row in the core components table"])

    def test_render_replaces_only_the_sections(self):
        self.write()
        text = licenses.render(self.root)
        self.assertNotIn("old", text)
        self.assertIn(r"- **GPL-2.0-or-later** (source headers): A\_1 1.0.", text)
        self.assertTrue(text.startswith("| helm-pistomp | 1 |") and text.endswith("tail\n"))


class Repository(unittest.TestCase):
    def test_document_is_current(self):
        self.assertEqual(licenses.problems(REPO), [])
        self.assertEqual(licenses.render(REPO), (REPO / "THIRD_PARTY_LICENSES.md").read_text())


if __name__ == "__main__":
    unittest.main()
