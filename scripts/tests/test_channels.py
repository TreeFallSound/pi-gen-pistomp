import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import channels  # noqa: E402

ORDERED = [
    "1.9.22-8",
    "1.9.22-8+snap202612141532",
    "1.9.22-8+snap202612150100",
    "1.9.22-9~pre1",
    "1.9.22-9~pre1+snap202612141532",
    "1.9.22-9~pre2",
    "1.9.22-9",
    "1.9.22-10",
    "1:0.1-1",
]


def rel(tag, prerelease=False, assets=(), published="2026-12-01T00:00:00Z"):
    return {
        "tag_name": tag,
        "prerelease": prerelease,
        "draft": False,
        "published_at": published,
        "assets": [{"name": a, "url": f"api://{a}", "browser_download_url": f"https://dl/{a}"} for a in assets],
    }


class VercmpTest(unittest.TestCase):
    def test_channel_ordering(self):
        for lo, hi in zip(ORDERED, ORDERED[1:]):
            self.assertEqual(channels.vercmp(lo, hi), -1, (lo, hi))
            self.assertEqual(channels.vercmp(hi, lo), 1, (hi, lo))

    def test_dpkg_cases(self):
        self.assertEqual(channels.vercmp("1.0", "1.0-0"), 0)
        self.assertEqual(channels.vercmp("1.0~", "1.0"), -1)
        self.assertEqual(channels.vercmp("0.1.0-pistomp3", "0.1.0-pistomp10"), -1)
        self.assertEqual(channels.vercmp("1.01", "1.1"), 0)
        self.assertEqual(channels.vercmp("1.0a", "1.0+"), -1)


class LayerTest(unittest.TestCase):
    def pkgs(self, build, runtime=None):
        runtime = runtime or {}
        names = set(build) | set(runtime) | {d for ds in [*build.values(), *runtime.values()] for d in ds}
        return {n: channels.Package(n, "1.0-1", {n}, set(build.get(n, ())), [], None, None, set(runtime.get(n, ()))) for n in names}

    def layers(self, pkgs):
        channels.assign_layers(pkgs)
        return {n: p.layer for n, p in pkgs.items()}

    def test_a_build_waits_for_what_its_build_dependency_installs(self):
        # pi-stomp builds against jack2, and jack2 Depends on splash, which builds against lg.
        pkgs = self.pkgs({"pi-stomp": {"jack2"}, "splash": {"lg"}}, {"jack2": {"splash"}})
        self.assertEqual(self.layers(pkgs), {"pi-stomp": 2, "jack2": 0, "splash": 1, "lg": 0})

    def test_runtime_dependencies_alone_do_not_order_builds(self):
        pkgs = self.pkgs({"splash": {"lg"}}, {"pi-stomp": {"splash"}, "jack2": {"splash"}})
        self.assertEqual(self.layers(pkgs), {"pi-stomp": 0, "jack2": 0, "splash": 1, "lg": 0})

    def test_runtime_cycles_are_followed_once(self):
        pkgs = self.pkgs({"app": {"a"}}, {"a": {"b"}, "b": {"a"}})
        self.assertEqual(self.layers(pkgs)["app"], 1)

    def test_a_build_that_installs_itself_is_not_a_cycle(self):
        pkgs = self.pkgs({"app": {"lib"}}, {"lib": {"app"}})
        self.assertEqual(self.layers(pkgs), {"app": 1, "lib": 0})

    def test_a_real_cycle_is_refused(self):
        pkgs = self.pkgs({"a": {"b"}, "b": {"c"}}, {"c": {"a"}})
        with self.assertRaises(SystemExit):
            channels.assign_layers(pkgs)


class PlanSelectTest(unittest.TestCase):
    def setUp(self):
        self.inputs = {}
        channels.fetch_inputs = lambda release, pkg, token: self.inputs.get((release or {}).get("tag_name"), {}).get(pkg)

    def pkg(self, name, version, h):
        p = channels.Package(name, version, {name}, set(), [], None, None)
        p.hash, p.record = h, {"upstream": None}
        return p

    def releases(self, rels, unstable_assets=()):
        u = rel("unstable", True, unstable_assets) if unstable_assets else None
        return channels.Releases({r["tag_name"]: r for r in rels}, u)

    def test_plan(self):
        pkgs = {p.name: p for p in [
            self.pkg("a", "1.0-1", "h-a"),        # released, inputs match -> skip
            self.pkg("b", "1.0-2", "h-b"),        # unreleased version -> release
            self.pkg("c", "2.0-1~pre1", "h-c"),   # released, inputs moved -> snapshot
            self.pkg("d", "1.0-1", "h-d"),        # existing snapshot still current -> keep
            self.pkg("e", "1.0-1", "h-e"),        # legacy release, no inputs.json -> snapshot
        ]}
        rels = self.releases(
            [rel("debpkg/a/1.0-1"), rel("debpkg/c/2.0-1_pre1", True), rel("debpkg/d/1.0-1"), rel("debpkg/e/1.0-1")],
            ["a.inputs.json", "d.inputs.json", "gone.inputs.json"],
        )
        self.inputs = {
            "debpkg/a/1.0-1": {"a": {"hash": "h-a"}},
            "debpkg/c/2.0-1_pre1": {"c": {"hash": "old"}},
            "debpkg/d/1.0-1": {"d": {"hash": "old"}},
            "unstable": {"a": {"hash": "old", "base_version": "1.0-1"}, "d": {"hash": "h-d", "base_version": "1.0-1"}},
        }
        out = channels.plan(pkgs, rels, "202612141532", None)
        got = {b["pkg"]: (b["kind"], b["version"], b["channel"]) for b in out["builds"]}
        self.assertEqual(got, {
            "b": ("release", "1.0-2", "stable"),
            "c": ("snapshot", "2.0-1~pre1+snap202612141532", "unstable"),
            "e": ("snapshot", "1.0-1+snap202612141532", "unstable"),
        })
        self.assertEqual(out["keep"], ["d"])
        self.assertEqual(out["drop"], ["a", "gone"])

    def test_adopted_release_drops_its_snapshot(self):
        p = self.pkg("e", "1.0-1", "h-e")
        rels = self.releases([rel("debpkg/e/1.0-1")], ["e.inputs.json"])
        with tempfile.TemporaryDirectory() as d:
            [(tag, path)] = channels.adopt({"e": p}, rels, ["e"], Path(d))
            self.assertEqual(tag, "debpkg/e/1.0-1")
            record = json.loads(path.read_text())
        self.assertEqual((record["kind"], record["version"], record["hash"]), ("release", "1.0-1", "h-e"))

        self.inputs = {"debpkg/e/1.0-1": {"e": record}, "unstable": {"e": {"hash": "h-e", "base_version": "1.0-1"}}}
        out = channels.plan({"e": p}, rels, "202612151800", None)
        self.assertEqual((out["builds"], out["drop"]), ([], ["e"]))

    def test_adopt_refuses_a_missing_or_recorded_release(self):
        p = self.pkg("e", "1.0-2", "h-e")
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(SystemExit):
                channels.adopt({"e": p}, self.releases([rel("debpkg/e/1.0-1")]), ["e"], Path(d))
            recorded = self.releases([rel("debpkg/e/1.0-2", assets=["e.inputs.json"])])
            with self.assertRaises(SystemExit):
                channels.adopt({"e": p}, recorded, ["e"], Path(d))

    def test_select_prunes_dead_prereleases(self):
        rels = self.releases(
            [
                rel("debpkg/p/3.4.0-0", assets=["p_3.4.0-0_arm64.deb"]),
                rel("debpkg/p/3.2.1-0_pre10", True, ["p_3.2.1-0.pre10_arm64.deb"]),
                rel("debpkg/j/1.9.22-8", assets=["j_1.9.22-8_arm64.deb"]),
                rel("debpkg/j/1.9.22-9_pre1", True, ["j_1.9.22-9.pre1_arm64.deb"]),
            ],
            ["j.inputs.json", "j_1.9.22-9.pre1.snap1_arm64.deb", "p.inputs.json", "p_3.4.0-0.snap1_arm64.deb"],
        )
        self.inputs = {"unstable": {
            "j": {"version": "1.9.22-9~pre1+snap1"},
            "p": {"version": "3.2.1-0+snap1"},
        }}
        out = channels.select(rels, None)
        suites = {s: [(i["pkg"], i["version"]) for i in items] for s, items in out["suites"].items()}
        self.assertEqual(suites["trixie"], [("j", "1.9.22-8"), ("p", "3.4.0-0")])
        self.assertEqual(suites["trixie-testing"], [("j", "1.9.22-9~pre1")])
        self.assertEqual(suites["trixie-unstable"], [("j", "1.9.22-9~pre1+snap1")])
        self.assertEqual(len(out["pruned"]), 2)

    def test_report(self):
        rels = self.releases([
            rel("debpkg/j/1.9.22-8"),
            rel("debpkg/j/1.9.22-9_pre1", True, published="2026-12-01T00:00:00Z"),
            rel("debpkg/p/3.4.0-0"),
            rel("debpkg/p/3.2.1-0_pre10", True),
        ])
        body = channels.report(rels, datetime(2026, 12, 15, tzinfo=timezone.utc))
        self.assertIn("| `j` | `1.9.22-9~pre1` | `1.9.22-8` | 14 d |", body)
        self.assertNotIn("`p`", body)


if __name__ == "__main__":
    unittest.main()
